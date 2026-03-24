import RdeOption from '@/models/RdeSelectionData';
import { secureFetch } from '@/utils/secureFetch';
const API_URL = import.meta.env.VITE_API_URL || window._env_.VITE_API_URL;

interface ResponseDTO<T> {
  data: T | null;
  message: string | null;
  success: boolean;
}

const fetchRDEOptions = async (selectedDocumentTypeIds: number[]): Promise<RdeOption[]> => {
  // Convert the array of IDs to a comma-separated string
  const queryString = selectedDocumentTypeIds.join(',');

  const response = await secureFetch(`${API_URL}/doctypes/elements?ids=${queryString}`, {
    method: 'GET',
    headers: {
      'Content-Type': 'application/json',
    },
  });

  if (!response) {
    throw new Error('No response received from the server.');
  }

  const result: ResponseDTO<RdeOption[]> = await response.json();

  if (!result.success) {
    throw new Error(result.message || 'Error fetching RDE options.');
  }

  if (!result.data) {
    throw new Error('No RDE options received from the server.');
  }

  return result.data;
};

export default fetchRDEOptions;
