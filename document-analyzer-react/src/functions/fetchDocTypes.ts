import DocumentTypeData from '@/models/DocumentTypeData';
import { secureFetch } from '@/utils/secureFetch';

const API_URL = import.meta.env.VITE_API_URL || window._env_.VITE_API_URL;

interface ResponseDTO<T> {
  data: T | null;
  message: string | null;
  success: boolean;
}

const fetchDocTypes = async (): Promise<DocumentTypeData[]> => {
  const response = await secureFetch(`${API_URL}/doctypes`, {
    method: 'GET',
  });

  if (!response) {
    throw new Error('No response received from the server.');
  }

  const result: ResponseDTO<DocumentTypeData[]> = await response.json();

  if (!result.success) {
    throw new Error(result.message || 'Error fetching document types.');
  }

  if (!result.data) {
    throw new Error('No document types received from the server.');
  }

  return result.data;
};

export default fetchDocTypes;
