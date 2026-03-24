import { Table } from '@mantine/core';
import styles from './DocumentManager.module.css';
import { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import StatusLookup from '@/utils/StatusLookup';
import StatusIcon from '@/shared/StatusIcon/StatusIcon';
import VerifiedIcon from '@/shared/VerifiedIcon/VerifiedIcon';
import { useSelectionContext } from '../VerificationStation/SelectionContext';
import { useDocumentDataContext } from '../VerificationStation/DocumentDataContext';
import DocumentTypeData from '@/models/DocumentTypeData';
import FilterableHeaders from '../ProjectPage/FilterableHeaders';
import DeleteIcon from '@/shared/DeleteIcon/DeleteIcon';

interface DocumentManagerProps {
  documentProgress: number;
  documentVerification: boolean;
}

const DocumentManager: React.FC<DocumentManagerProps> = () => {
  const {
    activeDocumentName,
    setSelectedDocumentId,
    setActiveDocumentName,
    setSelectedDocType,
    setSelectedDocumentProcessingStatus,
    setSelectedDocumentVerification,
    setIsAllDocsVerified,
    isVerifying,
  } = useSelectionContext();
  const { documents, setDocuments } = useDocumentDataContext();
  const [selectedRow, setSelectedRow] = useState<string>(activeDocumentName || '');
  const { ProjectID, runID } = useParams();

  useEffect(() => {
    setSelectedRow(activeDocumentName || '');
  }, [activeDocumentName]);

  useEffect(() => {
    if (!documents) return;
    const allDocsVerified = documents.every(doc => doc.verification_status === 1);
    setIsAllDocsVerified(allDocsVerified);
  }, [documents]);

  const changeActiveDocument = (
    filename: string,
    docType: DocumentTypeData,
    processing_status: number,
    verification: boolean,
  ) => {
    setActiveDocumentName(filename);
    setSelectedDocType(docType);
    setSelectedDocumentProcessingStatus(processing_status);
    setSelectedDocumentVerification(verification);
  };
  const handleRowClick = (
    filename: string,
    documentId: number,
    docType: DocumentTypeData,
    processing_status: number,
    verified: boolean,
  ) => {
    changeActiveDocument(filename, docType, processing_status, verified);
    setSelectedRow(filename);
    setSelectedDocumentId(documentId);
  };

  const handleFileDelete = async (docId: number) => {
    // Update the fileRows state after successful deletion
    const updatedFileRows = documents.filter(doc => doc.file_id !== docId);
    setDocuments(updatedFileRows);
  };

  const rows = documents?.map(doc => {
    const { file_id, file_name, processing_status, verification_status, document_type } = doc;
    return (
      <Table.Tr
        key={file_id}
        onClick={() => {
          if (StatusLookup(processing_status) !== 'Completed') {
            return;
          }
          handleRowClick(
            file_name,
            file_id,
            document_type,
            processing_status,
            verification_status === 1,
          );
        }}
        className={`${styles.row_hover} ${
          StatusLookup(processing_status) !== 'Completed' ? styles.row_disabled : ''
        } ${selectedRow === file_name ? styles.selected : ''} ${isVerifying === true ? styles.row_disabled : ''}`}>
        <Table.Td
          className={`${
            StatusLookup(processing_status) !== 'Completed' ? styles.item_disabled : ''
          } `}>
          {file_name}
        </Table.Td>
        <Table.Td
          className={`${
            StatusLookup(processing_status) !== 'Completed' ? styles.item_disabled : ''
          } `}>
          <StatusIcon status={processing_status} />
        </Table.Td>
        <Table.Td
          className={`${
            StatusLookup(processing_status) !== 'Completed' ? styles.item_disabled : ''
          } `}>
          <VerifiedIcon status={verification_status} isProcessIncomplete={processing_status != 4} />
        </Table.Td>
        <Table.Td>
          <div className={styles.action}>
            <DeleteIcon
              itemType={'File'}
              itemId={doc.file_id}
              projectId={ProjectID}
              runId={runID ? parseInt(runID) : 0}
              handleDeletedItem={handleFileDelete}
            />
          </div>
        </Table.Td>
      </Table.Tr>
    );
  });

  return (
    <div className={styles.container}>
      <Table>
        <Table.Thead>
          <Table.Tr>
            <FilterableHeaders
              data={documents}
              setData={setDocuments}
              sortableHeaders={[
                { headerName: 'File Name', sortType: 'string', sortKey: 'file_name' },
                { headerName: 'Processed', sortType: 'status', sortKey: 'processing_status' },
                {
                  headerName: 'Verified',
                  sortType: 'status',
                  sortKey: 'verification_status',
                  customHeader: (
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.25rem' }}>
                      <span className="material-symbols-outlined">verified</span>
                      Verified
                    </div>
                  ),
                },
              ]}
            />
            <Table.Th>Actions</Table.Th>
          </Table.Tr>
        </Table.Thead>
        <Table.Tbody>{rows}</Table.Tbody>
      </Table>
    </div>
  );
};

export default DocumentManager;
