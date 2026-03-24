import DocumentData from './DocumentData';
import DocumentTypeData from './DocumentTypeData';

export default interface FullRunData {
  run_id: number;
  run_name: string;
  description: string;
  operation: string;
  processing_status: number;
  verification_status: number;
  is_output_generated: boolean;
  selected_document_types: DocumentTypeData[];
  documents: DocumentData[];
  created_at: string;
}
