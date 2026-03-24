import DocumentTypeData from './DocumentTypeData';

export default interface Document {
  file_id: number;
  file_name: string;
  document_type_id: number;
  processing_status: number;
  verification_status: number;
  document_type: DocumentTypeData;
  uploaded_at: string;
  file_size: number;
}
