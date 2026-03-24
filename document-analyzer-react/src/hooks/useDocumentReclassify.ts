import { useDocumentDataContext } from '@/components/VerificationStation/DocumentDataContext';
import { useSelectionContext } from '@/components/VerificationStation/SelectionContext';
import reclassifyDocument from '@/functions/reclassifyDocument';
import { useParams } from 'react-router-dom';
import DocumentTypeData from '@/models/DocumentTypeData';
import { useNotification } from '@/components/Common/Notifications/NotificationProvider';

const useDocumentReclassify = (): any => {
  const { selectedDocumentId, setSelectedDocType, setSelectedDocumentProcessingStatus } =
    useSelectionContext();
  const { setDocuments, setDocumentRdes, setTables, setDocumentCoordinates } =
    useDocumentDataContext();
  const { ProjectID, runID } = useParams();

  const { addNotification } = useNotification();

  const handleDocumentReclassify = async (newDocType: DocumentTypeData) => {
    try {
      await reclassifyDocument(runID, selectedDocumentId, ProjectID, newDocType.id);

      // Update the documents state to reflect the new document type
      setDocuments(prevDocuments =>
        prevDocuments.map(doc =>
          doc.file_id === selectedDocumentId
            ? { ...doc, document_type: newDocType, processing_status: 1, verification_status: 0 }
            : doc,
        ),
      );

      setDocumentRdes({});
      setTables([]);
      setDocumentCoordinates([]);
      setSelectedDocType(newDocType);
      setSelectedDocumentProcessingStatus(1);

      addNotification({
        title: 'Success',
        message: 'Document reclassification queued.',
        type: 'success',
        sticky: false,
      });
    } catch (error: any) {
      console.error('Error reclassifying document:', error);
      const errorMessage = error.message || 'An error occurred while reclassifying the document.';
      addNotification({
        title: 'Error',
        message: errorMessage,
        type: 'danger',
        sticky: true,
      });
    }
  };
  return { handleDocumentReclassify };
};
export default useDocumentReclassify;
