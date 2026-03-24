import RunData from '@/models/RunData';
import { secureFetch } from '@/utils/secureFetch';
const API_URL = import.meta.env.VITE_API_URL || window._env_.VITE_API_URL;

interface ResponseDTO<T> {
  data: T | null;
  message: string | null;
  success: boolean;
}

const fetchRuns = async (projectId: string | undefined): Promise<RunData[]> => {
  if (!projectId) {
    throw new Error('Project ID is required');
  }

  const response = await secureFetch(`${API_URL}/projects/${projectId}/runs`, {
    method: 'GET',
  });

  if (!response) {
    throw new Error('No response received from the server.');
  }

  const result: ResponseDTO<RunData[]> = await response.json();

  if (!result.success) {
    throw new Error(result.message || 'Server reported an error.');
  }

  if (!result.data) {
    throw new Error('No runs data received from the server.');
  }

  return result.data;
};

export default fetchRuns;
