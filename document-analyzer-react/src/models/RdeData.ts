import CoordinateData from './CoordinateData';

export interface ElementData {
  id: number;
  value?: string;
  coords?: CoordinateData;
  annotationId?: string;
}

export interface ColumnData {
  id: number;
  name: string;
}

export interface TableData {
  cols: ColumnData[];
  rows: Record<string, ElementData>[];
}

export interface TableElement {
  name: string;
  table: TableData;
}

export interface ExtractedRdes {
  document_name: string;
  document_type_name: string;
  doc_rdes: Record<string, ElementData>;
  table_rdes: TableElement[];
}

export interface ElementResponseDTO {
  name: string;
  value: string;
  coordinates: CoordinateData;
  id: number;
  is_table?: boolean;
  table_name?: string;
  row_number?: number;
}
