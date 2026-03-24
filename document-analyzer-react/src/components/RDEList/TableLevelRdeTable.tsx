import React, { useEffect, useMemo, useRef, useState } from 'react';
import { AgGridReact } from 'ag-grid-react';
import { ModuleRegistry, TooltipModule } from 'ag-grid-community';
ModuleRegistry.registerModules([TooltipModule]);
import { Accordion } from '@/shared/Accordion/Accordion';
import '@ag-grid-community/styles/ag-grid.css';
import '@ag-grid-community/styles/ag-theme-quartz.css';
import { ElementData, TableElement, ColumnData } from '@/models/RdeData';
import { useSelectionContext } from '../VerificationStation/SelectionContext';
import { useHighLightModeContext } from '../VerificationStation/HighLightModeContext';
import { useDocumentDataContext } from '../VerificationStation/DocumentDataContext';
import useDocumentVerification from '@/hooks/useDocumentVerification';
import styles from './TableRdeTable.module.css';
import useRdeUpdate from '@/hooks/useRdeUpdate';
import {
  AccordionCollapseMinusIcon,
  AccordionCollapsePlusIcon,
} from '@/shared/AccordionCollapseIcon';
import useDebounce from '@/hooks/useDebounce';
import CustomAGCellEditor from '@/shared/CustomAGCellEditor';

interface TableLevelTableProps {
  table: TableElement;
}

const TableLevelRdeTable: React.FC<TableLevelTableProps> = ({ table }) => {
  const gridRef = useRef<AgGridReact | null>(null);
  const [isGridReady, setIsGridReady] = useState(false);

  const { handleUpdateRde } = useRdeUpdate();
  const [rows, setRows] = useState<any[]>([]);
  const [currentSelectedCell, setCurrentSelectedCell] = useState(null);
  const { pdfViewerRef, setIsNewRdeGettingSnipped } = useHighLightModeContext();
  const {
    selectedRde,
    setSelectedRde,
    setSelectedSource,
    selectedTableCell,
    setSelectedTableCell,
  } = useSelectionContext();
  const { setTables } = useDocumentDataContext();
  const { handleDocumentUnverify } = useDocumentVerification();
  const debouncedSaveRde = useDebounce(
    async (args: any) => {
      const colField = args.colDef.field;
      const cellData: ElementData = args.data[colField];
      if (!cellData.coords) return;

      const oldValue = cellData.value;
      const newValue = args.value || oldValue || '';
      const setLoadingState = args.setLoading;

      try {
        setLoadingState(true);
        // Call the backend update function
        await handleUpdateRde(cellData.id, newValue, cellData.coords);

        // Handle document unverification if applicable
        handleDocumentUnverify();

        // Update the tables state
        setTables(prevTables =>
          prevTables.map(t => {
            if (t.name !== table.name) {
              return t;
            }

            const updatedRows = t.table.rows.map(r => {
              if (r[colField] && r[colField].id === cellData.id) {
                return {
                  ...r,
                  [colField]: {
                    ...r[colField],
                    value: newValue,
                  },
                };
              }
              return r;
            });

            return {
              ...t,
              table: {
                ...t.table,
                rows: updatedRows,
              },
            };
          }),
        );

        // Clear the selected RDE and update the PDF viewer if applicable
        setSelectedRde(prev => {
          if (!prev) return null;

          return {
            ...prev,
            value: {
              ...prev.value,
              value: newValue,
            },
            key: prev.key,
          };
        });
      } catch (error) {
        console.error('Error handling updated RDE in table-level RDE:', error);

        // Roll back to the old value if the save fails
        args.node.setDataValue(colField, oldValue);
      } finally {
        setLoadingState(false);
      }
    },
    2000, // Debounce delay in milliseconds
  );
  const columns = useMemo(
    () =>
      table.table?.cols.map((col: ColumnData) => ({
        headerName: col.name,
        field: col.name,
        element_id: col.id,
        editable: (params: any) => !!params.data[col.name]?.value,

        valueGetter: (params: any) => {
          const cellData = params.data[col.name];
          return cellData?.value; // Retrieve the cell value
        },

        valueSetter: (params: any) => {
          params.data[col.name].value = params.newValue; // Update the value locally

          debouncedSaveRde(params); // Trigger the debounced save
          return true;
        },
        tooltipValueGetter: (params: any) =>
          params.value == null || params.value === ''
            ? 'Please highlight a value using the document viewer'
            : null,
        cellStyle: (params: any) => {
          if (!selectedRde) return undefined;
          if (
            params.colDef.field === selectedRde.key &&
            params.data[selectedRde.key]?.id === selectedRde.value?.id
          ) {
            setCurrentSelectedCell(params.node);
            return { backgroundColor: '#00FFEE1A', border: '1px solid #9747FF' };
          }

          return { backgroundColor: 'transparent', border: 'none' };
        },

        cellEditor: (params: any) => {
          return <CustomAGCellEditor {...params} debouncedSaveRde={debouncedSaveRde} />;
        },
      })) || [],
    [table, selectedRde],
  );

  useEffect(() => {
    if (!pdfViewerRef) return;
    pdfViewerRef?.current?.textSelection.clearTextSelection();
    pdfViewerRef?.current?.annotation.clearSelection();
    pdfViewerRef?.current?.annotation.setAnnotationMode('Highlight');
  }, []);
  useEffect(() => {
    if (!table) return;

    const tableName = table.name;
    const loadedRows = table.table.rows.map((row: Record<string, ElementData>) => {
      const newRow: Record<string, ElementData & { table: string }> = {};
      Object.entries(row).forEach(([rdeName, rdeData]) => {
        newRow[rdeName] = { ...rdeData, table: tableName };
      });
      return newRow;
    });
    setRows(loadedRows);
  }, [table]);

  useEffect(() => {
    if (!isGridReady) return;
    if (selectedRde && selectedRde?.value?.id !== null) {
      if (!gridRef.current) return;
      if (gridRef.current) {
        (gridRef.current as any).refreshCells();
      }
    }
  }, [selectedRde?.value?.id]);

  useEffect(() => {
    if (!isGridReady) return;
    if (!currentSelectedCell || !selectedRde) return;
    if (!gridRef.current || typeof (gridRef.current as any).getRowNode !== 'function') return;
    const rowNode = (gridRef.current as any).getRowNode((currentSelectedCell as any).id);
    if (rowNode) {
      (gridRef.current as any).ensureNodeVisible(rowNode, 'middle');
      (gridRef.current as any).setFocusedCell(rowNode.rowIndex, selectedRde.key);
    }
  }, [currentSelectedCell]);

  useEffect(() => {
    setSelectedRde(null);
  }, []);

  const onGridReady = (params: any) => {
    gridRef.current = params.api;
    setIsGridReady(true);
  };

  /**
   * Equivalent to handleRowClick in DocumentRdeRow:
   * When user clicks a cell, set the "selected Rde" in context,
   * set the source to "table", and set up the PDF viewer in highlight mode.
   */
  const handleCellClick = (args: any) => {
    if (
      selectedTableCell?.rowIndex == args.rowIndex &&
      selectedTableCell?.colName == args.colDef.field
    )
      return;

    const colField = args.colDef.field;
    const elementId = args.colDef.element_id;
    const rowIndex = args.rowIndex;

    const cellData: ElementData = args.data[colField];

    setSelectedRde({ key: colField, value: cellData });
    setSelectedSource('table');

    setSelectedTableCell({
      tableName: table.name,
      rowIndex,
      colName: colField,
      colElementId: elementId,
    });

    if (!pdfViewerRef.current) {
      throw new Error('No Pdf Viewer Found');
    }
    setIsNewRdeGettingSnipped(false);
    pdfViewerRef.current.textSelection.clearTextSelection();
    pdfViewerRef.current.annotation.clearSelection();
    pdfViewerRef.current.annotation.setAnnotationMode('Highlight');
  };

  const addNewRow = () => {
    handleDocumentUnverify();
    setIsNewRdeGettingSnipped(true);
    setSelectedSource('table');
    pdfViewerRef?.current?.textSelection.clearTextSelection();
    pdfViewerRef?.current?.annotation.clearSelection();
    pdfViewerRef?.current?.annotation.setAnnotationMode('Highlight');
    setSelectedRde(null);
    const newBlankRow: Record<string, ElementData> = {};
    table.table.cols.forEach(col => {
      const colName = col.name;
      newBlankRow[colName] = {
        id: Date.now(),
        value: '',
        coords: undefined,
        annotationId: undefined,
      };
    });
    setRows(prevRows => {
      const updatedRows = [...prevRows, newBlankRow];
      return updatedRows;
    });
    setSelectedTableCell({
      tableName: table.name,
      rowIndex: rows.length,
      colName: table.table.cols[0].name ?? '',
      colElementId: table.table.cols[0].id ?? 0,
    });
  };

  return (
    <Accordion
      label={table.name}
      contentStyles={{ overflow: 'hidden' }}
      chevronExpanded={<AccordionCollapseMinusIcon />}
      chevronCollapsed={<AccordionCollapsePlusIcon />}
      chevronPosition={'left'}>
      <div className="ag-theme-quartz" style={{ width: '100%' }}>
        <AgGridReact
          ref={gridRef}
          onGridReady={onGridReady}
          rowData={rows}
          columnDefs={columns}
          domLayout="autoHeight"
          onCellClicked={handleCellClick}
          enableBrowserTooltips={false}
          tooltipShowDelay={500}
        />
        <div className={styles.add_new_rde} onClick={addNewRow}>
          <span
            className="material-symbols-outlined"
            style={{ color: '#1E49E2', marginRight: '0.5rem' }}>
            add
          </span>
          <p style={{ color: '#1E49E2' }}>Add New Row</p>
        </div>
      </div>
    </Accordion>
  );
};

export default TableLevelRdeTable;
