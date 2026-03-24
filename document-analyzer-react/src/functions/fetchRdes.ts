import { ExtractedRdes } from '@/models/RdeData';
import { secureFetch } from '@/utils/secureFetch';

const API_URL = import.meta.env.VITE_API_URL || window._env_.VITE_API_URL;

interface ResponseDTO<T> {
  data: T | null;
  message: string | null;
  success: boolean;
}

const fetchRDEs = async (
  projectId: string | undefined,
  runId: string | undefined,
  documentId: number,
): Promise<ExtractedRdes> => {
  if (!projectId || !runId) {
    throw new Error('Project ID and Run ID are required');
  }

  const response = await secureFetch(
    `${API_URL}/projects/${projectId}/runs/${runId}/documents/${documentId}/elements`,
    {
      method: 'GET',
    },
  );

  if (!response) {
    throw new Error('No response received from the server.');
  }

  const result: ResponseDTO<ExtractedRdes> = await response.json();

  if (!result.success) {
    throw new Error(result.message || 'Server reported an error.');
  }

  if (!result.data) {
    throw new Error('No RDE data received from the server.');
  }

  return result.data;
};

export default fetchRDEs;
