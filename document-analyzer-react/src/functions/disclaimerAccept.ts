import { secureFetch } from '@/utils/secureFetch';
const API_URL = import.meta.env.VITE_API_URL || window._env_.VITE_API_URL;

interface ResponseDTO<T> {
  data: T | null;
  message: string | null;
  success: boolean;
}

interface DisclaimerAcceptanceDTO {
  disclaimer_version: number;
}

const acceptDisclaimer = async (disclaimer_version: number): Promise<string> => {
  if (!disclaimer_version) {
    throw new Error('Disclaimer version is required');
  }

  // Construct DTO object
  const payload: DisclaimerAcceptanceDTO = {
    disclaimer_version,
  };

  const response = await secureFetch(`${API_URL}/disclaimer/accept`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(payload), // Use DTO in the request body
  });

  if (!response) {
    throw new Error('No response received from the server.');
  }

  const result: ResponseDTO<any> = await response.json();

  if (!result.success) {
    throw new Error(result.message || 'Server reported an error.');
  }

  return result.message || 'Success';
};

export default acceptDisclaimer;
