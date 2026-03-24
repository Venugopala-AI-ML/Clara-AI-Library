import CoordinateData from '@/models/CoordinateData';
import { secureFetch } from '@/utils/secureFetch';
import { ElementResponseDTO } from '@/models/RdeData.ts';

interface ResponseDTO<T> {
  data: T | null;
  message: string | null;
  success: boolean;
}

const API_URL = import.meta.env.VITE_API_URL || window._env_.VITE_API_URL;
const createRde = async (
  ProjectID: string,
  run_id: string,
  document_id: string,
  elements: {
    tableName?: string;
    is_table: boolean;
    row_number?: number;
    name: string;
    element_id?: number;
    value: string;
    coord: Omit<CoordinateData, 'id'>;
    id?: number;
  }[],
): Promise<ElementResponseDTO[]> => {
  const payload = JSON.stringify([
    {
      name: elements[0].name,
      value: elements[0].value,
      coordinates: elements[0].coord || null,
      id: elements[0]?.id || null,
      is_table: elements[0]?.is_table || null,
      table_name: elements[0]?.tableName || null,
      row_number: elements[0]?.row_number || null,
      element_id: elements[0]?.element_id || null,
    },
  ]);
  const response = await secureFetch(
    `${API_URL}/projects/${ProjectID}/runs/${run_id}/documents/${document_id}/elements`,
    {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: payload,
    },
  );

  if (!response) {
    throw new Error('No response received from secureFetch');
  }

  const result: ResponseDTO<ElementResponseDTO[]> = await response.json();

  if (!result.success) {
    throw new Error(result.message || 'Error fetching disclaimer text.');
  }

  if (!result.data) {
    throw new Error('No data received from the server.');
  }

  return result.data;
};

export default createRde;
