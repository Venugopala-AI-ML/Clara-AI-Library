export interface rde {
  element_id: number;
  element_name: string;
  element_description: string;
}
export default interface RdeOption {
  document_type: number;
  rde_choices: rde[];
}
