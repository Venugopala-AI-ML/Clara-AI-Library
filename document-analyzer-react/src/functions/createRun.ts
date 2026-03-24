// createRun.ts
import { secureFetch } from '@/utils/secureFetch';
import RunData from '@/models/RunData';
import FileDocumentTypeData from '@/models/FileDocumentTypeMap';
import SelectedRdeMap from '@/models/SelectedRdeMap';

const API_URL = import.meta.env.VITE_API_URL || window._env_.VITE_API_URL;

interface ExtractionPayload {
  file: File;
  document_type_id: number;
}

interface ResponseDTO<T> {
  data: T | null;
  message: string | null;
  success: boolean;
}

const createRun = async (
  selectedRdeMap: SelectedRdeMap[],
  fileDocumentTypeMap: FileDocumentTypeData[],
  selectedProjectId: string,
  runName: string,
  runDesc: string | undefined,
): Promise<RunData> => {
  if (!fileDocumentTypeMap || fileDocumentTypeMap.length === 0) {
    throw new Error('No files available in file list.');
  }

  const fileData: ExtractionPayload[] = fileDocumentTypeMap.map(file => ({
    file: file.file,
    document_type_id: file.document_type_id || 0,
  }));

  /**
   * Change selected_custom_rdes property to custom_rdes which is what backend expects
   */
  const transformedRdeMap = selectedRdeMap.map(rdeMap => ({
    ...rdeMap,
    custom_rdes: rdeMap.selected_custom_rdes,
    selected_custom_rdes: undefined,
  }));

  // Create FormData object
  const formData = new FormData();
  const projectId = selectedProjectId.toString();
  formData.append('selected_rdes', JSON.stringify(transformedRdeMap));
  formData.append('run_name', runName);
  formData.append('run_desc', runDesc || '');

  // Append each ExtractionPayload to FormData
  fileData.forEach(payload => {
    formData.append('files', payload.file);
    formData.append('classification', payload.document_type_id.toString());
  });

  const response = await secureFetch(`${API_URL}/projects/${projectId}/runs`, {
    method: 'POST',
    body: formData,
  });

  if (!response) {
    throw new Error('No response received from the server.');
  }

  const result: ResponseDTO<RunData> = await response.json();

  if (!result.success) {
    throw new Error(result.message || 'Server reported an error.');
  }

  if (!result.data) {
    throw new Error('No data received from the server.');
  }

  return result.data;
};

export default createRun;
