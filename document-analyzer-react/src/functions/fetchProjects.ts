import { secureFetch } from '@/utils/secureFetch';
import ProjectData from '@/models/ProjectData';
import CustomTreeNode from '@/models/CustomTreeNode';

const API_URL = import.meta.env.VITE_API_URL || window._env_.VITE_API_URL;

interface ResponseDTO<T> {
  data: T | null;
  message: string | null;
  success: boolean;
}

const fetchProjects = async (): Promise<CustomTreeNode[]> => {
  const response = await secureFetch(`${API_URL}/projects`, {
    method: 'GET',
  });

  if (!response) {
    throw new Error('No response received from the server.');
  }

  const result: ResponseDTO<ProjectData[]> = await response.json();

  if (!result.success) {
    throw new Error(result.message || 'Server reported an error.');
  }

  if (!result.data) {
    throw new Error('No project data received from the server.');
  }

  const projectList: CustomTreeNode[] = result.data.map(project => ({
    id: project.id,
    value: project.name,
    label: project.name,
  }));

  return projectList;
};

export default fetchProjects;
