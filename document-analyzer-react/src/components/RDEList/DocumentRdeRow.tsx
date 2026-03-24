import React, { useState, forwardRef, useEffect } from 'react';
import { Table, Loader, Tooltip } from '@mantine/core';
import { ElementData } from '@/models/RdeData';
import { useHighLightModeContext } from '../VerificationStation/HighLightModeContext';
import { useSelectionContext } from '../VerificationStation/SelectionContext';
import useRdeUpdate from '@/hooks/useRdeUpdate';
import { useDocumentDataContext } from '../VerificationStation/DocumentDataContext';
import useDocumentVerification from '@/hooks/useDocumentVerification';
import styles from './RDEList.module.css';
import useDebounce from '@/hooks/useDebounce';
import CoordinateData from '@/models/CoordinateData';

interface DocumentRdeRowProps {
  rdeKey: string;
  rdeValue: ElementData;
  isCurrentRowSelected: boolean;
}

export const DocumentRdeRow = forwardRef<HTMLTableRowElement, DocumentRdeRowProps>(
  ({ rdeKey, rdeValue, isCurrentRowSelected }, ref) => {
    const { handleUpdateRde } = useRdeUpdate();
    const [currentValue, setCurrentValue] = useState(rdeValue.value);
    const [loading, setIsLoading] = useState<boolean>(false);
    const [isRdeValueEmpty, setIsRdeValueEmpty] = useState<boolean>(false);
    const { pdfViewerRef, setIsNewRdeGettingSnipped } = useHighLightModeContext();
    const { setSelectedRde, setSelectedSource, selectedRde } = useSelectionContext();
    const { documentRdes, setDocumentRdes } = useDocumentDataContext();
    const { handleDocumentUnverify } = useDocumentVerification();
    const debouncedSaveRde = useDebounce(
      (rdeId: number, rdeEditValue: string, rdeCoord: CoordinateData) => {
        saveRde(rdeId, rdeEditValue, rdeCoord);
      },
      2000,
    );
    const saveRde = async (rdeId: number, rdeEditValue: string, rdeCoord: CoordinateData) => {
      if (!rdeCoord || !selectedRde) return;

      setIsLoading(true); // Start loading spinner

      // Capture the current state to roll back in case of failure
      const previousDocumentRdes = JSON.parse(
        JSON.stringify(documentRdes), // Deep clone to avoid mutation
      );

      try {
        await handleUpdateRde(rdeId, rdeEditValue, rdeCoord);

        handleDocumentUnverify();
        setDocumentRdes(prev =>
          Object.fromEntries(
            Object.entries(prev).map(([key, value]) => {
              const updatedValue = value.id === rdeId ? { ...value, value: rdeEditValue } : value;
              return [key, updatedValue];
            }),
          ),
        );
        setSelectedRde(prev => {
          if (!prev) return null;

          return {
            ...prev,
            value: {
              ...prev.value,
              value: rdeEditValue,
            },
            key: prev.key,
          };
        });
      } catch (error) {
        console.error('Error updating RDE:', error);
        setDocumentRdes(previousDocumentRdes);

        setCurrentValue(selectedRde?.value.value);
      } finally {
        setIsLoading(false);
      }
    };

    useEffect(() => {
      if (!rdeValue.coords) {
        setIsRdeValueEmpty(true);
      }
      if (rdeValue.value !== currentValue) {
        setCurrentValue(rdeValue.value);
      }
      if (rdeValue.coords) {
        setIsRdeValueEmpty(false);
      }
    }, [rdeValue.value]);

    /**
     * Handles Rde Selection from Rde Table
     */
    const handleRowClick = () => {
      if (isCurrentRowSelected) return;
      if (rdeValue.value === '' && !rdeValue.coords) {
        setIsRdeValueEmpty(true);
      }
      setSelectedRde({ key: rdeKey, value: rdeValue });
      setSelectedSource('table');
      if (!pdfViewerRef.current) {
        throw new Error('No Pdf Viewer Found');
      }
      setIsNewRdeGettingSnipped(false);
      pdfViewerRef?.current?.textSelection.clearTextSelection();
      pdfViewerRef?.current?.annotation.clearSelection();
      pdfViewerRef?.current?.annotation.setAnnotationMode('Highlight');
    };

    const handleCellValueChange = (e: React.ChangeEvent<HTMLInputElement>) => {
      const value = e.target.value;
      setCurrentValue(value);

      if (rdeValue.coords && selectedRde) {
        debouncedSaveRde(rdeValue.id, value, rdeValue.coords);
      }
    };

    return (
      <Table.Tr onClick={handleRowClick} ref={ref}>
        <Table.Td style={{ cursor: 'pointer', padding: '1rem' }}>{rdeKey}</Table.Td>
        <Table.Td
          style={{
            border: isCurrentRowSelected ? '1px solid #9747FF' : '',
            backgroundColor: isCurrentRowSelected ? '#00FFEE1A' : '',
          }}>
          {isCurrentRowSelected ? (
            <div style={{ width: '100%', display: 'flex' }}>
              {currentValue ? (
                // Render the input without Tooltip if currentValue is truthy
                <input
                  type="text"
                  value={currentValue || ''}
                  autoFocus
                  readOnly={isRdeValueEmpty}
                  onChange={handleCellValueChange}
                  className={styles.rde_input}
                  style={{ width: '100%' }}
                />
              ) : (
                <Tooltip label="Please highlight a value using the document viewer">
                  <input
                    type="text"
                    value={currentValue || ''}
                    autoFocus
                    readOnly={isRdeValueEmpty}
                    onChange={handleCellValueChange}
                    className={styles.rde_input}
                    style={{ width: '100%' }}
                  />
                </Tooltip>
              )}
              {loading && <Loader size="sm" style={{ marginRight: '0.5rem' }} />}
            </div>
          ) : (
            currentValue
          )}
        </Table.Td>
      </Table.Tr>
    );
  },
);

// Add displayName for better debugging
DocumentRdeRow.displayName = 'DocumentRdeRow';
