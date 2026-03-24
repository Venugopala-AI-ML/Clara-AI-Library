import asyncio
import logging

import ray
import ray.serve
from beartype.typing import List

from clara_ai_sdk_api_utils.clara_ai.api_utils.async_utils.async_manager import AsyncManager
from clara_ai_sdk_api_utils.clara_ai.api_utils.logging.app_logging import LoggerType
from clara_ai_sdk_api_utils.clara_ai.api_utils.logging.ray_log_handler import RayLogHandler
from clara_ai_sdk_datamodels.clara_ai.datamodels.document_types.base_document import (
    AzureSearchIndexDocument,
)
from rag_app.rag.functions.content_extraction import content_extraction
from rag_app.rag.functions.delete_document import delete_indexed_documents
from rag_app.rag.functions.ingest_document import ingest_document
from rag_app.rag.functions.retrieve_chunks import retrieve_chunks
from rag_app.rag.models.request_dto import (
    DeleteDocumentDTO,
    ExtractionRequestDTO,
    IngestionRequestDTO,
    RetrievalRequestDTO,
)


class RagService:
    """Encapsulate remote static functions for document-related operations.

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

    service_logger, service_log_handler = RayLogHandler.get_handled_logger(
            fallback_name="RagService",
            log_level=logging.INFO
        )
    
    def __init__(self):
        raise NotImplementedError(
            "This class is meant to contain remote static functions"
        )

    @staticmethod
    @ray.remote(max_retries=0, num_cpus=0.01)
    def ingest_document(payload: IngestionRequestDTO, logger: LoggerType) -> None:
        # service_logger, service_log_handler = RayLogHandler.get_handled_logger(
        #     fallback_name="RagService",
        #     log_level=logging.INFO
        # )
        cor = ingest_document(payload=payload, logger=logger)
        try:
            return AsyncManager.run_coroutine_until_complete(cor)
        except Exception as e:
            RagService.service_logger.exception(
                "The task ended with an exception/error.", exc_info=e
            )

    @staticmethod
    @ray.remote(max_retries=0, num_cpus=0.01)
    def content_extraction(
        payload: ExtractionRequestDTO, logger: LoggerType
    ) -> None:
        # service_logger, service_log_handler = RayLogHandler.get_handled_logger(
        #     fallback_name="RagService",
        #     log_level=logging.INFO
        # )
        cor = content_extraction(payload=payload, logger=logger)
        try:
            return AsyncManager.run_coroutine_until_complete(cor)
        except Exception as e:
            RagService.service_logger.exception(
                "The task ended with an exception/error.", exc_info=e
            )

    @staticmethod
    @ray.remote(max_retries=0, num_cpus=0.01)
    def retrieve_chunks(
        payload: RetrievalRequestDTO,
    ) -> List[AzureSearchIndexDocument]:
        # service_logger, service_log_handler = RayLogHandler.get_handled_logger(
        #     fallback_name="RagService",
        #     log_level=logging.INFO
        # )

        cor = retrieve_chunks(payload=payload)
        try:
            return AsyncManager.run_coroutine_until_complete(cor)
        except Exception as e:
            RagService.service_logger.exception(
                "The task ended with an exception/error.", exc_info=e
            )

    @staticmethod
    @ray.remote(max_retries=0, num_cpus=0.01)
    def delete_chunks(
        payload: DeleteDocumentDTO,
    ) -> int:
        # service_logger, service_log_handler = RayLogHandler.get_handled_logger(
        #     fallback_name="RagService",
        #     log_level=logging.INFO
        # )

        cor = delete_indexed_documents(payload=payload)
        try:
            return AsyncManager.run_coroutine_until_complete(cor)
        except Exception as e:
            RagService.service_logger.exception(
                "The task ended with an exception/error.", exc_info=e
            )

    @staticmethod
    @ray.remote(max_retries=0, num_cpus=0.01)
    def runs_breakpoint():
        # service_logger, service_log_handler = RayLogHandler.get_handled_logger(
        #     fallback_name="RagService",
        #     log_level=logging.INFO
        # )

        async def async_executor() -> None:
            print("Going to pause to wait for debugger")
            pass
            pass

        cor = async_executor()
        try:
            return AsyncManager.run_coroutine_until_complete(cor)
        except Exception as e:
            RagService.service_logger.exception(
                "The task ended with an exception/error.", exc_info=e
            )

    @staticmethod
    @ray.remote(max_retries=0, num_cpus=0.01)
    def raises_exception():
        # service_logger, service_log_handler = RayLogHandler.get_handled_logger(
        #     fallback_name="RagService",
        #     log_level=logging.INFO
        # )

        async def async_executor() -> None:
            print("Going to raise an error in "
            "the static service method context")
            raise NotImplementedError(
                "I am the nefarious bug, please catch me and fix me"
            )
        cor = async_executor()
        try:
            return AsyncManager.run_coroutine_until_complete(cor)
        except Exception as e:
            RagService.service_logger.exception(
                "The task ended with an exception/error.", exc_info=e
            )
