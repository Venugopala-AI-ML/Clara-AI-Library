export default interface RunData {
  run_id: number;
  run_name: string;
  description: string;
  operation: string;
  processing_status: number;
  verification_status: number;
  is_output_generated: boolean;
  created_at: string;
}
