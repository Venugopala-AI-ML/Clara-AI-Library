import { secureFetch } from '@/utils/secureFetch';
import ConfigData from '@/models/ConfigData';

const API_URL = import.meta.env.VITE_API_URL || window._env_.VITE_API_URL;

interface ResponseDTO<T> {
  data: T | null;
  message: string | null;
  success: boolean;
}

const fetchConfig = async (): Promise<ConfigData> => {
  const response = await secureFetch(`${API_URL}/ui-config`, {
    method: 'GET',
    headers: {
      'Content-Type': 'application/json',
    },
  });

  if (!response) {
    throw new Error('No response received from the server.');
  }

  const result: ResponseDTO<ConfigData> = await response.json();

  if (!result.success) {
    throw new Error(result.message || 'Server reported an error.');
  }

  if (!result.data) {
    throw new Error('No config data received from the server.');
  }

  return result.data;
};

export default fetchConfig;
