import { secureFetch } from '@/utils/secureFetch';

const API_URL = import.meta.env.VITE_API_URL || window._env_.VITE_API_URL;

const downloadOutput = async (
  project_id: string | undefined,
  run_id: string | undefined,
): Promise<Blob> => {
  const response = await secureFetch(
    `${API_URL}/projects/${project_id}/runs/${run_id}/downloadoutput`,
    {
      method: 'GET',
      headers: {
        Accept: 'application/x-zip-compressed',
      },
    },
  );

  if (!response) {
    throw new Error('No response received from the server.');
  }

  if (!response.ok) {
    throw new Error(`Error fetching document: ${response.statusText}`);
  }

  const outputBlob = await response.blob();
  return outputBlob;
};

export default downloadOutput;
