import { secureFetch } from '@/utils/secureFetch';

const API_URL = import.meta.env.VITE_API_URL || window._env_.VITE_API_URL;

interface ResponseDTO<T> {
  data: T | null;
  message: string | null;
  success: boolean;
}

interface Project {
  id: number;
  name: string;
}

const createProject = async (projectName: string): Promise<number> => {
  const response = await secureFetch(`${API_URL}/projects`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ name: projectName }),
  });

  if (!response) {
    throw new Error('No response received from the server.');
  }

  const result: ResponseDTO<Project> = await response.json();

  if (!result.success) {
    // Server reported failure; throw an error with the server-provided message
    throw new Error(result.message || 'Server reported an error.');
  }

  if (!result.data || !result.data.id) {
    // Data is missing or invalid
    throw new Error('Invalid project data received from the server.');
  }

  const newProject: Project = result.data;
  const projectId = newProject.id;

  return projectId;
};

export default createProject;
