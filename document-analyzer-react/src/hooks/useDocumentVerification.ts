import { useDocumentDataContext } from '@/components/VerificationStation/DocumentDataContext';
import { useSelectionContext } from '@/components/VerificationStation/SelectionContext';
import updateVerification from '@/functions/updateVerification';
import { useNotification } from '@/components/Common/Notifications/NotificationProvider';
import { useParams } from 'react-router-dom';
import { useHighLightModeContext } from '@/components/VerificationStation/HighLightModeContext';

const useDocumentVerification = (): any => {
  const {
    selectedDocumentId,
    setIsAllDocsVerified,
    selectedDocumentVerification,
    isAllDocsVerified,
    setSelectedDocumentVerification,
    setIsVerifying,
  } = useSelectionContext();
  const { setDocuments } = useDocumentDataContext();
  const { pdfViewerRef } = useHighLightModeContext();
  const { ProjectID, runID } = useParams();
  const { addNotification } = useNotification();

  const handleDocumentUnverify = async () => {
    setIsVerifying(true);
    if (!selectedDocumentVerification) {
      setIsVerifying(false);
      return;
    }
    if (!selectedDocumentId) {
      addNotification({
        title: 'Error',
        message: 'Please select a document to verify',
        type: 'danger',
        sticky: true,
      });
      setIsVerifying(false);
      return;
    }
    try {
      const blob = await pdfViewerRef.current?.saveAsBlob();
      if (!blob) {
        setIsVerifying(false);
        throw new Error('Error No active Blob cannot unverify');
      }
      await updateVerification(selectedDocumentId, ProjectID, runID, false, blob);

      setSelectedDocumentVerification(false);
      if (isAllDocsVerified) {
        addNotification({
          title: 'Document extraction(s) modified',
          message: 'Please verify the changes and regenerate outputs',
          type: 'warning',
          sticky: true,
        });
        setIsAllDocsVerified(false);
      }

      // Update the documents state only if the API call is successful
      setDocuments(prev =>
        prev.map(doc =>
          doc.file_id === selectedDocumentId ? { ...doc, verification_status: 0 } : doc,
        ),
      );
      setIsVerifying(false);
    } catch (error: any) {
      setIsVerifying(false);
      console.error('Error updating verification:', error);
      const errorMessage = error.message || 'An error occurred while updating verification.';
      addNotification({
        title: 'Error',
        message: errorMessage,
        type: 'danger',
        sticky: true,
      });
    }
    setIsVerifying(false);
  };

  const handleDocumentVerify = async () => {
    setIsVerifying(true);
    if (!selectedDocumentId) {
      addNotification({
        title: 'Error',
        message: 'Please select a document to verify',
        type: 'danger',
        sticky: true,
      });
      setIsVerifying(false);
      return;
    }
    try {
      const blob = await pdfViewerRef.current?.saveAsBlob();
      if (!blob) {
        setIsVerifying(false);
        throw new Error('Error No active Blob cannot unverify');
      }
      await updateVerification(selectedDocumentId, ProjectID, runID, true, blob);
      setSelectedDocumentVerification(true);

      // Update the documents state only if the API call is successful
      setDocuments(prev =>
        prev.map(doc =>
          doc.file_id === selectedDocumentId ? { ...doc, verification_status: 1 } : doc,
        ),
      );
      setIsVerifying(false);
    } catch (error: any) {
      console.error('Error updating verification:', error);
      const errorMessage = error.message || 'An error occurred while updating verification.';
      addNotification({
        title: 'Error',
        message: errorMessage,
        type: 'danger',
        sticky: true,
      });
    }
    setIsVerifying(false);
  };

  return { handleDocumentUnverify, handleDocumentVerify };
};
export default useDocumentVerification;
