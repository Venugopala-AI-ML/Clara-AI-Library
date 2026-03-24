import Document from '@/models/DocumentData';
import { secureFetch } from '@/utils/secureFetch';

const API_URL = import.meta.env.VITE_API_URL || window._env_.VITE_API_URL;

interface ResponseDTO<T> {
  data: T | null;
  message: string | null;
  success: boolean;
}

const fetchDocuments = async (
  projectId: string | undefined,
  runId: string | undefined,
): Promise<Document[]> => {
  if (!projectId) {
    throw new Error('Project ID is required');
  }
  if (!runId) {
    throw new Error('Run ID is required');
  }

  const response = await secureFetch(`${API_URL}/projects/${projectId}/runs/${runId}/documents`, {
    method: 'GET',
  });

  if (!response) {
    throw new Error('No response received from the server.');
  }

  const result: ResponseDTO<Document[]> = await response.json();

  if (!result.success) {
    throw new Error(result.message || 'Server reported an error.');
  }

  if (!result.data) {
    throw new Error('No documents data received from the server.');
  }

  return result.data;
};

export default fetchDocuments;
