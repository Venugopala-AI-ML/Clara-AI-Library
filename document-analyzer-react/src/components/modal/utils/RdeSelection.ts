import SelectedRdeMap from '@/models/SelectedRdeMap';

/**
 * Handles Rde selection for a given doctype and updates selectedRdeMap based on selection
 * Rde could be a number or a custom rde
 * @param {number | { name: string; desc: string }} rdeId the rde id or custom rde name and description that user selects or deselects
 * @param {boolean} checked Is Selected Row checked or unchecked
 * @param {SelectedRdeMap[]} currentRdeMap data structure that maps doctype to selected rdes
 * @param {number | undefined} currentDocTypeId currently selected doctype id
 * @returns {SelectedRdeMap[]} Updated Map Containing modifed rde selection
 */
const handleSelectRow = (
  rdeId: number | { name: string; desc: string },
  checked: boolean | undefined,
  currentRdeMap: SelectedRdeMap[],
  currentDocTypeId: number | undefined,
): SelectedRdeMap[] => {
  if (!currentDocTypeId) throw new Error('Invalid or undefined currentDocTypeId');
  if (typeof rdeId === 'number') {
    return currentRdeMap.map(RdeMap => {
      if (RdeMap.document_type === currentDocTypeId) {
        const updatedSelectedRdes = !checked
          ? [...RdeMap.selected_rdes, rdeId]
          : RdeMap.selected_rdes.filter(id => id !== rdeId);

        return {
          ...RdeMap,
          selected_rdes: updatedSelectedRdes,
        };
      }
      return RdeMap;
    });
  }

  if (typeof rdeId === 'object') {
    return currentRdeMap.map(RdeMap => {
      if (RdeMap.document_type === currentDocTypeId) {
        const selectedCustomRdes = RdeMap.selected_custom_rdes || [];
        const updatedSelectedCustomRdes = !checked
          ? [...selectedCustomRdes, rdeId]
          : selectedCustomRdes.filter(id => id.name !== rdeId.name);
        return {
          ...RdeMap,
          selected_custom_rdes: updatedSelectedCustomRdes,
        };
      }
      return RdeMap;
    });
  }

  throw new Error('Invalid rdeId type');
};

export default handleSelectRow;
