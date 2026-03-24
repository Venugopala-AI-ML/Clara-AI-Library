import { secureFetch } from '@/utils/secureFetch';

const API_URL = import.meta.env.VITE_API_URL || window._env_.VITE_API_URL;

interface ResponseDTO<T> {
  data: T | null;
  message: string | null;
  success: boolean;
}

const deleteRun = async (
  project_id: number,
  run_id: number,
): Promise<{ message: string; success: boolean }> => {
  const response = await secureFetch(`${API_URL}/projects/${project_id}/runs/${run_id}`, {
    method: 'DELETE',
    headers: {
      'Content-Type': 'application/json',
    },
  });

  if (!response) {
    throw new Error('No response received from the server.');
  }

  const result: ResponseDTO<null> = await response.json();

  if (!result.success) {
    // Server reported failure; throw an error with the server-provided message
    throw new Error(result.message || 'Server reported an error.');
  }

  return { message: result.message || 'No message', success: result.success };
};

export default deleteRun;
