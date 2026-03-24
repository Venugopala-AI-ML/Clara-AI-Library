// updateRde.ts
import { secureFetch } from '@/utils/secureFetch';
import CoordinateData from '@/models/CoordinateData';
const API_URL = import.meta.env.VITE_API_URL || window._env_.VITE_API_URL;

interface ResponseDTO<T> {
  data: T | null;
  message: string | null;
  success: boolean;
}

const updateRde = async (
  documentId: number,
  projectId: string,
  runId: string,
  rdeID: number,
  updatedValue: string,
  coords: CoordinateData,
): Promise<any> => {
  if (!documentId || !projectId || !runId || !rdeID) {
    throw new Error('Missing required parameters to update RDE.');
  }

  const response = await secureFetch(
    `${API_URL}/projects/${projectId}/runs/${runId}/documents/${documentId}/elements/${rdeID}`,
    {
      method: 'PUT',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        value: updatedValue,
        coordinates: coords
          ? {
              x: coords.x,
              y: coords.y,
              height: coords.height,
              width: coords.width,
              page: coords.page,
            }
          : null,
      }),
    },
  );

  if (!response) {
    throw new Error('No response received from the server.');
  }

  const result: ResponseDTO<any> = await response.json();

  if (!result.success) {
    throw new Error(result.message || 'Server reported an error.');
  }

  if (!result.data) {
    throw new Error('No data received from the server.');
  }

  return result.data;
};

export default updateRde;
