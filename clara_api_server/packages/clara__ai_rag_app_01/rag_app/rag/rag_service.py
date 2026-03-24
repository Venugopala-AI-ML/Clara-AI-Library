from rag_app.rag.functions.ingest_document import ingest_document


class RagService:
    """ Encapsulate remote static function for docuemnt-related operations. 
    
    RagService is a class designed to encapsulate remote static functions for 
    various operations related to document ingestion, content extraction, 
    chunk retrieval, and deletion. This class is not meant to be instantiated.
    Static Methods:
        ingest_document(payload: IngestionRequestDTO, logger: LoggerType) -> None:
            Handles the ingestion of a document asynchronously. Logs any 
            exceptions that occur during the process.
        content_extraction(payload: ExtractionRequestDTO, logger: LoggerType) -> None:
            Performs content extraction from a given payload asynchronously. 
            Logs any exceptions that occur during the process.
        retrieve_chunks(payload: RetrievalRequestDTO) -> List[AzureSearchIndexDocument]:
            Retrieves chunks of data based on the provided payload asynchronously. 
            Logs any exceptions that occur during the process.
        delete_chunks(payload: DeleteDocumentDTO) -> int:
            Deletes indexed documents based on the provided payload asynchronously. 
            Logs any exceptions that occur during the process.
        runs_breakpoint() -> None:
            A utility method that pauses execution for debugging purposes. 
            Logs any exceptions that occur during the process.
        raises_exception() -> None:
            A utility method that raises a NotImplementedError for testing 
            exception handling. Logs any exceptions that occur during the process.
    """
    def __init__(self):
        raise NotImplementedError(
            "This class is meant to contain remote static function"
        )
    

    @staticmethod
    @rag.remote(max_retries=0, num_cpus=0.01)
    def ingest_document(payload: IngestionRequestDTO, logger:LoggerTyoe) -> None:
        core = ingest_document(payload=payload, logger = logger)
        print(core)
        




