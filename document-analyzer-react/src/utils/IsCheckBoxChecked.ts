import { rde } from '@/models/RdeSelectionData';
import SelectedRdeMap from '@/models/SelectedRdeMap';

export const isCheckboxChecked = (
  rde: rde,
  currentDocTypeId: number,
  selectedRdeMap: SelectedRdeMap[],
): boolean => {
  const selectedEntry = selectedRdeMap.find(map => map.document_type === currentDocTypeId);
  if (!selectedEntry) return false;

  return selectedEntry.selected_rdes.includes(rde.element_id);
};
