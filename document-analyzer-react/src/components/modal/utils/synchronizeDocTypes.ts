import DocumentTypeData from '@/models/DocumentTypeData';
import FileDocumentTypeData from '@/models/FileDocumentTypeMap';
import SelectedRdeMap from '@/models/SelectedRdeMap';

/**
 * Synchronizes the selected RDE map and uploaded files map with the updated document types
 *
 * @param {DocumentTypeData[]} selectedDocTypes - The list of currently selected document types
 * @param {SelectedRdeMap[]} currentRdeMap - The current map of selected RDEs
 * @param {FileDocumentTypeData[]} currentFileDocumentTypeMap - The current map of file document types
 * @returns {{
 *   updatedRdeMap: SelectedRdeMap[];
 *   updatedFileDocumentTypeMap: FileDocumentTypeData[];
 * }}
 */
const synchronizeDataWithSelectedDocTypes = (
  selectedDocTypes: DocumentTypeData[],
  currentRdeMap: SelectedRdeMap[],
  currentFileDocumentTypeMap: FileDocumentTypeData[],
): {
  updatedRdeMap: SelectedRdeMap[];
  updatedFileDocumentTypeMap: FileDocumentTypeData[];
} => {
  const filteredRdeMap = currentRdeMap.filter(RdeMap =>
    selectedDocTypes.some(docType => docType.id === RdeMap.document_type),
  );

  const newEntries = selectedDocTypes
    .filter(docType => !filteredRdeMap.some(RdeMap => RdeMap.document_type === docType.id))
    .map(docType => ({
      document_type: docType.id,
      selected_rdes: [],
      selected_custom_rdes: [],
    }));

  const updatedRdeMap = [...filteredRdeMap, ...newEntries];

  const updatedFileDocumentTypeMap = currentFileDocumentTypeMap.filter(fileMap =>
    selectedDocTypes.some(docType => docType.id === fileMap.document_type_id),
  );

  return { updatedRdeMap, updatedFileDocumentTypeMap };
};

export default synchronizeDataWithSelectedDocTypes;
