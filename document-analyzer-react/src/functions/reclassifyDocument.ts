import RunData from '@/models/RunData';
import { secureFetch } from '@/utils/secureFetch';
const API_URL = import.meta.env.VITE_API_URL || window._env_.VITE_API_URL;

interface ResponseDTO<T> {
  data: T | null;
  message: string | null;
  success: boolean;
}

const reclassifyDocument = async (
  runId: string | undefined,
  documentId: number | null,
  projectId: string | undefined,
  newDocType: number | undefined,
): Promise<RunData[]> => {
  if (!projectId) {
    throw new Error('Project ID is required');
  }
  if (!runId) {
    throw new Error('Run ID is required');
  }
  if (!documentId) {
    throw new Error('Document ID is required');
  }
  if (!newDocType) {
    throw new Error('New document type is required');
  }

  const response = await secureFetch(
    `${API_URL}/projects/${projectId}/runs/${runId}/documents/${documentId}/reclass?new_classification=${newDocType}`,
    {
      method: 'PUT',
    },
  );

  if (!response) {
    throw new Error('No response received from the server.');
  }

  const result: ResponseDTO<RunData[]> = await response.json();

  if (!result.success) {
    throw new Error(result.message || 'Server reported an error.');
  }

  if (!result.data) {
    throw new Error('No data received from the server.');
  }

  return result.data;
};

export default reclassifyDocument;
