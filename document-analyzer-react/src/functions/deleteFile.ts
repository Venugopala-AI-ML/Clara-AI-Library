// deleteFile.ts
import { secureFetch } from '@/utils/secureFetch';
const API_URL = import.meta.env.VITE_API_URL || window._env_.VITE_API_URL;

interface ResponseDTO<T> {
  data: T | null;
  message: string | null;
  success: boolean;
}

const deleteFile = async (documentId: number, projectId: string, runId: number): Promise<any> => {
  if (!projectId) {
    throw new Error('Project ID is required');
  }
  if (!runId) {
    throw new Error('Run ID is required');
  }
  if (!documentId) {
    throw new Error('Document ID is required');
  }

  const response = await secureFetch(
    `${API_URL}/projects/${projectId}/runs/${runId}/documents/${documentId}`,
    {
      method: 'DELETE',
    },
  );

  if (!response) {
    throw new Error('No response received from the server.');
  }

  const result: ResponseDTO<any> = await response.json();

  if (!result.success) {
    throw new Error(result.message || 'Server reported an error.');
  }

  return result.data;
};

export default deleteFile;
