import { useEffect, useRef, useState } from 'react';
import { Table } from '@mantine/core';
import { useRunModalContext } from './RunModalContext';
import styles from '@/components/modal/RunModal.module.css';
import DocumentTypeData from '@/models/DocumentTypeData';
import FilterableHeaders from '../ProjectPage/FilterableHeaders';
interface Props {
  currentSelection: DocumentTypeData | null;
}
const ModalUploadedFilesTable = ({ currentSelection }: Props): JSX.Element => {
  const { fileDocumentTypeMap, setFileDocumentTypeMap } = useRunModalContext();
  const [processingStatus] = useState('success');

  const tableContainerRef = useRef<HTMLDivElement | null>(null); // Ref for the wrapper div
  const [tableHeight, setTableHeight] = useState(585); // Default height
  const rowHeight = 30; // Adjust based on desired row height

  useEffect(() => {
    if (tableContainerRef.current) {
      setTableHeight(tableContainerRef.current.offsetHeight);
    }
  }, []);

  const rowsNeeded = Math.round(tableHeight / rowHeight);

  const placeholderRows = Array(rowsNeeded)
    .fill(null)
    .map((_, idx) => (
      <Table.Tr key={`placeholder-${idx}`}>
        <Table.Td
          style={{
            textAlign: 'center',
            height: `${rowHeight}px`,
            padding: '0 0.6rem', // Compensate for horizontal padding
          }}>
          &nbsp;
        </Table.Td>
        <Table.Td style={{ height: `${rowHeight}px`, padding: '0 0.6rem', border: 'none' }}>
          &nbsp;
        </Table.Td>
        <Table.Td style={{ height: `${rowHeight}px`, padding: '0 0.6rem', border: 'none' }}>
          &nbsp;
        </Table.Td>
      </Table.Tr>
    ));

  // Generate rows for each file uploaded in a document type
  const rows = fileDocumentTypeMap
    .filter(uploadedFile => uploadedFile.document_type === currentSelection?.name)
    .map(file => (
      <Table.Tr key={file.fileName}>
        <Table.Td
          colSpan={3}
          style={{
            whiteSpace: 'nowrap',
            overflow: 'hidden',
            textOverflow: 'ellipsis',
            maxWidth: '200px',
          }}>
          {file.fileName}
        </Table.Td>
        <Table.Td>
          <div style={{ gap: '1rem' }}>
            <div>
              {processingStatus === 'success' ? (
                <div className="processing_status success">
                  <span className="material-symbols-outlined green">task_alt</span>
                </div>
              ) : processingStatus === 'failed' ? (
                <span className="material-symbols-outlined red">cancel</span>
              ) : (
                <span className="material-symbols-outlined yellow">warning</span>
              )}
            </div>
          </div>
        </Table.Td>
        <Table.Td style={{ textAlign: 'center' }}>
          <span
            className="material-symbols-outlined"
            style={{ color: 'gray', cursor: 'pointer' }}
            onClick={() => {
              setFileDocumentTypeMap(prev =>
                prev.filter(
                  f =>
                    !(f.document_type_id === file.document_type_id && f.fileName === file.fileName),
                ),
              );
            }}>
            delete
          </span>
        </Table.Td>
      </Table.Tr>
    ));

  const rowsToDisplay = fileDocumentTypeMap.length > 0 ? rows : placeholderRows;
  const headers = (
    <Table.Tr>
      <FilterableHeaders
        data={fileDocumentTypeMap}
        setData={setFileDocumentTypeMap}
        sortableHeaders={[
          { headerName: 'File Name', sortType: 'string', sortKey: 'fileName', colSpan: 3 },
          { headerName: 'Upload Status', sortType: 'string', sortKey: 'fileName' },
        ]}
      />
      <Table.Th>{''}</Table.Th>
    </Table.Tr>
  );
  return (
    <div ref={tableContainerRef} className={styles.uploaded_files_table_container}>
      <Table
        classNames={{
          table: 'rde_select_table',
        }}
        style={{ width: '100%', tableLayout: 'fixed' }}
        borderColor="#C9D3F8">
        <Table.Thead style={{ position: 'sticky', top: 0, zIndex: 1, background: '#fff' }}>
          {headers}
        </Table.Thead>
        <Table.Tbody>{rowsToDisplay}</Table.Tbody>
      </Table>
    </div>
  );
};

export default ModalUploadedFilesTable;
