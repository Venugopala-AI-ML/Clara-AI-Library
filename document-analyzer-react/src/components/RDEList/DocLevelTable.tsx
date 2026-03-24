import { useEffect, useRef, useState } from 'react';
import { Table, TextInput } from '@mantine/core';
import styles from '@/components/RDEList/RDEList.module.css';
import { DocumentRdeRow } from './DocumentRdeRow';
import { useHighLightModeContext } from '../VerificationStation/HighLightModeContext';
import { useSelectionContext } from '../VerificationStation/SelectionContext';
import { useDocumentDataContext } from '../VerificationStation/DocumentDataContext';
import useDocumentVerification from '@/hooks/useDocumentVerification';

const DocLevelTable = (): JSX.Element => {
  const rowRefs = useRef<{ [key: string]: HTMLTableRowElement | null }>({});
  const [isFocused, setIsFocused] = useState<boolean>(false);
  const { handleDocumentUnverify } = useDocumentVerification();
  const {
    isNewRdeGettingSnipped,
    setIsNewRdeGettingSnipped,
    newDocRdeKey,
    setNewDocRdeKey,
    addingNewRow,
    setAddingNewRow,
  } = useHighLightModeContext();

  const { pdfViewerRef } = useHighLightModeContext();

  const { documentRdes } = useDocumentDataContext();

  const { selectedRde, setSelectedRde, setSelectedSource, selectedDocumentId } =
    useSelectionContext();

  useEffect(() => {
    if (selectedRde && selectedRde.value.id !== null) {
      const selectedRow = rowRefs.current[selectedRde.value.id];
      if (selectedRow) {
        selectedRow.scrollIntoView({ block: 'center' });
      }
    }
  }, [selectedRde?.value.id]);

  useEffect(() => {
    if (!isNewRdeGettingSnipped && !selectedRde) {
      pdfViewerRef?.current?.annotation.setAnnotationMode('None');
    }
  }, [isNewRdeGettingSnipped]);

  const documentRdeRows = Object.entries(documentRdes || {}).map(([key, value], index) => (
    <DocumentRdeRow
      key={`keyValue-${index}`}
      rdeKey={key}
      rdeValue={value}
      isCurrentRowSelected={selectedRde ? value.id === selectedRde.value.id : false}
      ref={el => {
        if (el && (value as any).id) {
          rowRefs.current[(value as any).id] = el;
        }
      }}
    />
  ));
  const handleAddNewRow = () => {
    setNewDocRdeKey('');
    setAddingNewRow(true);
    setSelectedRde(null);
    handleDocumentUnverify();
  };
  const cancelAddRow = () => {
    setAddingNewRow(false);
    setIsNewRdeGettingSnipped(false);
    pdfViewerRef?.current?.annotation.setAnnotationMode('None');
  };

  const handleNewRdeFocus = () => {
    setIsNewRdeGettingSnipped(true);
    setSelectedSource('table');
    pdfViewerRef?.current?.textSelection.clearTextSelection();
    pdfViewerRef?.current?.annotation.clearSelection();
    pdfViewerRef?.current?.annotation.setAnnotationMode('Highlight');
    setSelectedRde(null);
  };
  return (
    <div className={styles.container}>
      <Table borderColor="#C9D3F8">
        <Table.Thead>
          <Table.Tr>
            <Table.Th>Name</Table.Th>
            <Table.Th>Extracted Source Value</Table.Th>
          </Table.Tr>
        </Table.Thead>
        <Table.Tbody>
          {documentRdeRows}
          {addingNewRow && (
            <Table.Tr
              style={{
                cursor: 'pointer',
              }}>
              <Table.Td
                onFocus={() => setIsFocused(true)}
                onBlur={() => setIsFocused(false)}
                classNames={{ td: `${isFocused ? styles.tdFocused : ''}` }}>
                <TextInput
                  placeholder="Enter Rde Name"
                  onChange={e => setNewDocRdeKey(e.target.value)}
                  value={newDocRdeKey || ''} // Ensure value is always a string
                  classNames={{
                    input: `${styles.rdeInput}`,
                  }}
                />
              </Table.Td>
              <Table.Td
                onFocus={handleNewRdeFocus}
                style={{
                  border: isNewRdeGettingSnipped ? '1px solid #9747FF' : '',
                  backgroundColor: isNewRdeGettingSnipped ? '#00FFEE1A' : '',
                }}>
                <TextInput
                  placeholder="Please Snip a Value"
                  readOnly={!!selectedRde?.value}
                  value={selectedRde?.value.value || ''}
                  classNames={{
                    input: `${styles.rdeInput}`,
                  }}
                />
              </Table.Td>
              <Table.Td>
                <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center' }}>
                  <span
                    className="material-symbols-outlined"
                    style={{ color: '#B2B2B2', cursor: 'pointer' }}
                    onClick={cancelAddRow}>
                    delete
                  </span>
                </div>
              </Table.Td>
            </Table.Tr>
          )}
          {selectedDocumentId && Object.keys(documentRdes).length > 0 && (
            <Table.Tr onClick={handleAddNewRow}>
              <Table.Td colSpan={2}>
                <div
                  className={styles.add_new_rde}
                  style={{ display: 'flex', justifyContent: 'center' }}>
                  <span
                    className="material-symbols-outlined"
                    style={{ color: '#1E49E2', marginRight: '0.5rem' }}>
                    add
                  </span>
                  <p style={{ color: '#1E49E2' }}>Add New Row</p>
                </div>
              </Table.Td>
            </Table.Tr>
          )}
        </Table.Tbody>
      </Table>
    </div>
  );
};

export default DocLevelTable;
