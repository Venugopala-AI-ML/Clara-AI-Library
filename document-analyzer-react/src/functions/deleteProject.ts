import { secureFetch } from '@/utils/secureFetch';

const API_URL = import.meta.env.VITE_API_URL || window._env_.VITE_API_URL;

interface ResponseDTO<T> {
  data: T | null;
  message: string | null;
  success: boolean;
}

const deleteProject = async (project_id: string): Promise<string | null> => {
  const response = await secureFetch(`${API_URL}/projects/${project_id}`, {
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

  return result.message;
};

export default deleteProject;
