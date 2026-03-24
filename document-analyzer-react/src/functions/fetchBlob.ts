import { secureFetch } from '@/utils/secureFetch';

const API_URL = import.meta.env.VITE_API_URL || window._env_.VITE_API_URL;

const FetchBlob = async (
  projectId: number,
  runId: number,
  selectedDocumentId: number | null,
): Promise<Blob> => {
  if (!selectedDocumentId) {
    throw new Error('Document ID is required');
  }

  const response = await secureFetch(
    `${API_URL}/projects/${projectId}/runs/${runId}/documents/${selectedDocumentId}`,
    {
      method: 'GET',
      headers: {
        Accept: 'application/octet-stream',
      },
    },
  );

  if (!response) {
    throw new Error('No response received from the server.');
  }

  if (!response.ok) {
    throw new Error(`Error fetching document: ${response.statusText}`);
  }

  const pdfBlob = await response.blob();
  return pdfBlob;
};

export default FetchBlob;
