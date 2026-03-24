// fetchDisclaimerText.ts
import { secureFetch } from '@/utils/secureFetch';
const API_URL = import.meta.env.VITE_API_URL || window._env_.VITE_API_URL;

interface ResponseDTO<T> {
  data: T | null;
  message: string | null;
  success: boolean;
}

interface FetchDisclaimerTextResponse {
  latest_version: number;
  disclaimer: string;
}

const fetchDisclaimerText = async (): Promise<FetchDisclaimerTextResponse> => {
  const response = await secureFetch(`${API_URL}/disclaimer`, {
    method: 'GET',
    headers: {
      'Content-Type': 'application/json',
    },
  });

  if (!response) {
    throw new Error('No response received from secureFetch');
  }

  const result: ResponseDTO<FetchDisclaimerTextResponse> = await response.json();

  if (!result.success) {
    throw new Error(result.message || 'Error fetching disclaimer text.');
  }

  if (!result.data) {
    throw new Error('No data received from the server.');
  }

  return result.data;
};

export default fetchDisclaimerText;
