import { useState, useEffect } from 'react';
import { Table } from '@mantine/core';
import styles from './RunsPanel.module.css';
import pdfIcon from '@/assets/pdf_icon.svg';
import docxIcon from '@/assets/docx_icon.svg';
import Document from '@/models/DocumentData';
import StatusIcon from '@/shared/StatusIcon/StatusIcon';
import DateFormatter from '@/shared/DataFormatter';
import FilterableHeaders from './FilterableHeaders';
import DeleteIcon from '@/shared/DeleteIcon/DeleteIcon';

interface ProjectFileTableProps {
  expandedRowData: Document[];
  expandedRowMeta: { projectId: string; runId: number } | null;
  handleFileClick: (docId: number) => void;
}

const ProjectFileTable = ({
  expandedRowData,
  expandedRowMeta,
  handleFileClick,
}: ProjectFileTableProps): JSX.Element => {
  const [fileRows, setFileRows] = useState(expandedRowData);

  useEffect(() => {
    setFileRows(expandedRowData);
  }, [expandedRowData]);

  const handleFileDelete = (docId: number) => {
    // Update the fileRows state after successful deletion
    const updatedFileRows = fileRows.filter(doc => doc.file_id !== docId);
    setFileRows(updatedFileRows);
  };

  const fileIcon = (doc: Document): JSX.Element => {
    if (doc.file_name.toLowerCase().includes('.pdf')) {
      return <img src={pdfIcon} className={styles.pdf_icon} alt="pdfIcon" />;
    } else {
      return <img src={docxIcon} className={styles.pdf_icon} alt="docxIcon" />;
    }
  };

  return (
    <Table.Tr>
      <Table.Td colSpan={6}>
        <Table>
          <Table.Thead
            className={styles.headerRow}
            styles={{
              thead: { backgroundColor: 'var(--mantine-color-CobaltBlue-0)' },
            }}>
            <Table.Tr style={{ backgroundColor: '#FBFBFB', padding: '0.5rem' }}>
              <FilterableHeaders
                data={fileRows}
                setData={setFileRows}
                sortableHeaders={[
                  { headerName: 'Document', sortType: 'string', sortKey: 'file_name' },
                  { headerName: 'File Size', sortType: 'number', sortKey: 'file_size' },
                  { headerName: 'Doc Type', sortType: 'string', sortKey: 'document_type.name' },
                  { headerName: 'Uploaded On', sortType: 'date', sortKey: 'uploaded_at' },
                  { headerName: 'Status', sortType: 'status', sortKey: 'processing_status' },
                ]}
              />
              <Table.Th className={styles.headerCell}>
                <div className={styles.headerText}>
                  <div style={{ alignSelf: 'center' }}>Delete</div>
                </div>
              </Table.Th>
            </Table.Tr>
          </Table.Thead>

          <Table.Tbody>
            {fileRows.map((doc: Document) => (
              <Table.Tr key={doc.file_id} className={styles.fileRow}>
                <Table.Td className={styles.fileName}>
                  <div className={`${styles.fileCell} ${styles.fileCellName}`}>
                    <span className="material-symbols-outlined" style={{ color: '#1E49E2' }}>
                      remove
                    </span>
                    {fileIcon(doc)}
                    <span onClick={() => handleFileClick(doc.file_id)}>{doc.file_name}</span>
                  </div>
                </Table.Td>
                <Table.Td className={styles.fileCell} style={{ textAlign: 'right' }}>
                  {`${Math.round(doc.file_size / 1000)} KB`}
                </Table.Td>
                <Table.Td className={styles.fileCell}>{doc.document_type.name}</Table.Td>
                <Table.Td className={styles.fileCell}>
                  <DateFormatter dateString={doc.uploaded_at} />
                </Table.Td>
                <Table.Td className={styles.fileCell} style={{ textAlign: 'center' }}>
                  <StatusIcon status={doc.processing_status} />
                </Table.Td>
                <Table.Td className={styles.fileCell} style={{ textAlign: 'center' }}>
                  <DeleteIcon
                    itemType={'File'}
                    itemId={doc.file_id}
                    projectId={expandedRowMeta?.projectId}
                    runId={expandedRowMeta?.runId || 0}
                    handleDeletedItem={() => handleFileDelete(doc.file_id)}
                  />
                </Table.Td>
              </Table.Tr>
            ))}
          </Table.Tbody>
        </Table>
      </Table.Td>
    </Table.Tr>
  );
};

export default ProjectFileTable;
