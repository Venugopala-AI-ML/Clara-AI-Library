import SelectedRdeMap from '@/models/SelectedRdeMap';
import { statusPriority } from './StatusLookup';
import { rde } from '@/models/RdeSelectionData';

export const stringComparator = (a: string, b: string): number => {
  const nameA = a.toLowerCase();
  const nameB = b.toLowerCase();
  if (nameA < nameB) {
    return -1;
  }
  if (nameA > nameB) {
    return 1;
  }
  return 0;
};

export const numberComparator = (a: number, b: number): number => a - b;

export const booleanComparator = (a: boolean, b: boolean): number => Number(a) - Number(b);

export const dateComparator = (a: string, b: string): number => {
  const aDate = new Date(a).getTime();
  const bDate = new Date(b).getTime();
  return aDate - bDate;
};

export const statusComparator = (a: number, b: number): number => {
  const aPriority = statusPriority[a];
  const bPriority = statusPriority[b];

  return aPriority - bPriority;
};

export const checkboxComparator = (
  a: rde,
  b: rde,
  selectedRdeMap: SelectedRdeMap[],
  currentDocTypeId: number,
): number => {
  const isCheckedA = selectedRdeMap
    .find(map => map.document_type === currentDocTypeId)
    ?.selected_rdes.includes(a.element_id);
  const isCheckedB = selectedRdeMap
    .find(map => map.document_type === currentDocTypeId)
    ?.selected_rdes.includes(b.element_id);

  if (isCheckedA && !isCheckedB) return -1;
  if (!isCheckedA && isCheckedB) return 1;
  return 0;
};
