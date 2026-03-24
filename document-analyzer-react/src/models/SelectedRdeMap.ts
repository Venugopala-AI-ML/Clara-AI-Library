export default interface SelectedRdeMap {
  document_type: number;
  selected_rdes: number[];
  selected_custom_rdes: { name: string; desc: string }[];
}
