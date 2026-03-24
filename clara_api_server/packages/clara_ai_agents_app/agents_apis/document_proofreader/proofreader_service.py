import asyncio
import datetime
import json
import logging
import pickle
import time
from io import BytesIO
from typing import Optional

from azure.ai.documentintelligence.models import AnalyzeResult

from agents_apis.common_dto import (
    AnalyzedChunk,
    AnalyzedResultChunk,
    ContentExtractionDTO,
    DocIntelligenceConfig,
    StatusMessageData,
)
from agents_apis.communication.azure_service_bus_async import (
    get_messages_from_service_bus,
    send_message_to_service_bus,
)
from agents_apis.constants.constants import (
    FORMRECOGNIZER_MODEL,
    FSA_OUTPUT_CHARACTER_REPLACEMENTS,
    LLM_CALL_CHUNK_PAGES,
)
from agents_apis.doc_ops.analyze_errors import AnalyzeErrors
from agents_apis.doc_ops.annotator.document_annotator import (
    DocumentAnnotator,
)
from agents_apis.doc_ops.generator.analyzed_chunk_generator import (
    AnalyzedChunkGenerator,
)
from agents_apis.document_proofreader.proofreader_dto import (
    DocumentProofreaderRequestDTO,
)
from agents_apis.errors import AgentErrors
from agents_apis.utilities.custom_exceptions import (
    ChunkToHTMLConversionException,
    DIOutputException,
    InvalidOperationException,
    OpenAICallException,
    OpenAIResponseParsingException,
)
from clara_ai.azure.blob_storage import SyncAzureContainerManager
from clara_ai.azure.document_intelligence import (
    convert_di_result_to_html,
    convert_dict_to_di_result,
)
from agents_apis.utilities.utils import extract_content_and_get_output_filename, send_content_extraction_request


class ProofReaderService:

    async def proofread_document(
        self,
        analyzed_result: AnalyzeResult,
        logger: logging.Logger,
        request_id: str,
        send_status_update: bool,
        status_message: StatusMessageData,
        rest_id: str,
        namespace: str,
        topic_name: str,
        source_file_bytes: bytes,
        filename: str,
        promt_message: list,
        open_ai_url: str,
        open_ai_key: str,
        account_name: str,
        account_key: str,
        container_name: str,
        model: str,
        ignorable_terms: list[str] | None = None,
        analyzed_chunks: list[str] = [],
        status_message_application_properties: Optional[dict] = None,
        use_amqp_over_websockets: bool = False,
    ):
        """
        Asynchronously proofreads a document by extracting text and tables, analyzing errors, and annotating the document.
        Args:
            send_status_update (bool): Flag to indicate whether to send status updates.
            status_message (StatusMessageData): The status message data to be sent.
            namespace (str): The namespace for the service bus.
            topic_name (str): The topic name for the service bus.
            source_file_bytes (bytes): The source file in bytes.
            filename (str): The name of the source file.
            open_ai_url (str): The URL for the OpenAI service.
            open_ai_key (str): The API key for the OpenAI service.
            open_ai_api_version (str): The API version for the OpenAI service.
            account_name (str): The storage account name.
            account_key (str): The storage account key.
            container_name (str): The name of the container in blob storage.
            ignorable_terms (list[str] | None, optional): List of terms to ignore during error analysis. Defaults to None.
            analyzed_chunks (list[AnalyzedChunk], optional): List of analyzed chunks. Defaults to an empty list.
        Returns:
            None
        """
        t1 = time.time()
        input_buffer = BytesIO(source_file_bytes)
        # Call coroutines in parallel to get language and fact errors
        logger.info("Fetching all errors.[START]")
        try:
            status_message.on_step = 3
            analyze_errors = AnalyzeErrors()
            try:
                errors = await analyze_errors._get_errors(
                        logger,
                        promt_message,
                        open_ai_url,
                        open_ai_key,
                        analyzed_chunks,
                        model,
                        status_message,
                        ignorable_terms,
                    )
            # Handle exceptions in error analysis
            except Exception as e:
                logger.error(
                    f"Error while fetching lang errors | {type(e)}: {str(e)}"
                )
                errors = None
                raise OpenAICallException(AgentErrors.OPEN_AI_CALL_ERROR.value)
        except OpenAICallException as e:
            logger.error(
                f"Error while fetching lang errors | {type(e)}: {str(e)}",
                exc_info=True,
            )
            status_message.is_error = True
            status_message.error_message = AgentErrors.OPEN_AI_CALL_ERROR.name
            if send_status_update:
                send_message_to_service_bus(
                    rest_id,
                    topic_name,
                    status_message,
                    namespace,
                    status_message_application_properties,
                    use_amqp_over_websockets,
                )
            return
        except OpenAIResponseParsingException as e:
            logger.error(
                f"Error while parsing OpenAI response | {type(e)}: {str(e)}",
                exc_info=True,
            )
            status_message.is_error = True
            status_message.error_message = (
                AgentErrors.OPEN_AI_JSON_PARSE_ERROR.name
            )
            if send_status_update:
                send_message_to_service_bus(
                    rest_id,
                    topic_name,
                    status_message,
                    namespace,
                    status_message_application_properties,
                    use_amqp_over_websockets,
                )
            return
        except Exception as err:
            logger.error(
                f"Error while consolidation lang and fact errors.{filename} | {type(err)}: {str(err)}",
                exc_info=True,
            )
            status_message.is_error = True
            status_message.error_message = (
                AgentErrors.FAILED_FETCHING_LANG_FACT_ERRORS.name
            )
            if send_status_update:
                send_message_to_service_bus(
                    rest_id,
                    topic_name,
                    status_message,
                    namespace,
                    status_message_application_properties,
                    use_amqp_over_websockets,
                )
            return

        try:
            # Consolidate language and fact errors
            logger.info("Fetching all errors.[END]")
            if send_status_update:
                send_message_to_service_bus(
                    rest_id,
                    topic_name,
                    status_message,
                    namespace,
                    status_message_application_properties,
                    use_amqp_over_websockets,
                )
        except Exception as err:
            logger.error(
                f"Error while consolidation lang and fact errors.{filename} | {type(err)}: {str(err)}",
                exc_info=True,
            )
            status_message.is_error = True
            status_message.error_message = (
                AgentErrors.ERROR_CONSOLIDATION_FAILED.name
            )
            if send_status_update:
                send_message_to_service_bus(
                    rest_id,
                    topic_name,
                    status_message,
                    namespace,
                    status_message_application_properties,
                    use_amqp_over_websockets,
                )
            return

        # Annotate the document with the consolidated errors
        t2 = time.time()
        status_message.on_step = 4
        try:
            doc_annotator = DocumentAnnotator()
            buffer = doc_annotator._annotate_pdf_document(
                input_buffer,
                errors,
                analyzed_result,
            )
            logger.info(
                f"Time taken to annotate the document: {time.time() - t2}s"
            )
            logger.info(f"Total time taken: {time.time() - t1}s")
            if send_status_update:
                send_message_to_service_bus(
                    rest_id,
                    topic_name,
                    status_message,
                    namespace,
                    status_message_application_properties,
                    use_amqp_over_websockets,
                )
        except Exception as e:
            logger.error(
                f"Error while annotating document. {type(e)}: {str(e)}",
                exc_info=True,
            )
            status_message.is_error = True
            status_message.error_message = (
                AgentErrors.DOCUMENT_ANNOTATION_FAILED.name
            )
            if send_status_update:
                send_message_to_service_bus(
                    rest_id,
                    topic_name,
                    status_message,
                    namespace,
                    status_message_application_properties,
                    use_amqp_over_websockets,
                )
            return
        # Generate the output file name and upload the annotated document to blob storage
        logger.info("Uploading annotated file to blob storage.[START]")
        status_message.on_step = 5
        try:
            output_name = f"{self._sanitize_output_file_name('_'.join(filename.split('.')[:-1]))}_annotated_{datetime.datetime.now(datetime.UTC).strftime('%Y%m%d_%H%M%S')}.pdf"

            blob_storage = SyncAzureContainerManager(
                account_url=account_name,
                account_key=account_key,
            )
        except Exception as err:
            logger.error(
                f"Error while Inalizing Azure Blob Storage. | {type(err)}: {str(err)}",
                exc_info=True,
            )
            status_message.is_error = True
            status_message.error_message = (
                AgentErrors.AZ_INVALID_BLOB_STORAGE_CREDENTIALS.name
            )
            if send_status_update:
                send_message_to_service_bus(
                    rest_id,
                    topic_name,
                    status_message,
                    namespace,
                    status_message_application_properties,
                    use_amqp_over_websockets,
                )
            return

        try:
            exists = blob_storage.container_exists(container_name)
        except Exception as e:
            # if not blob_storage.container_exists(container_name):
            logger.error(
                f"{AgentErrors.AZ_INVALID_OUTPUT_CONTAINER.value}",
                exc_info=True,
            )
            status_message.is_error = True
            status_message.error_message = (
                AgentErrors.AZ_INVALID_OUTPUT_CONTAINER.name
            )
            if send_status_update:
                send_message_to_service_bus(
                    rest_id,
                    topic_name,
                    status_message,
                    namespace,
                    status_message_application_properties,
                    use_amqp_over_websockets,
                )
            return

        try:
            blob_path = f"{request_id}/output/{output_name}"
            blob_storage.upload_blob(
                container_name, blob_path, buffer.getvalue()
            )
            logger.info("Uploading annotated file to blob storage.[END]")
            if send_status_update:
                status_message.is_completed = True
                status_message.output_type = "FILE"
                status_message.output = blob_path
                send_message_to_service_bus(
                    rest_id,
                    topic_name,
                    status_message,
                    namespace,
                    status_message_application_properties,
                    use_amqp_over_websockets,
                )
        except Exception as e:
            logger.error(
                f"Error while uploading file to Azure Blob Storage.| filename: {filename}, {type(e)}: {str(e)}",
                exc_info=True,
            )
            status_message.is_error = True
            status_message.error_message = (
                AgentErrors.AZ_BLOB_UPLOAD_ERROR.name
            )
            if send_status_update:
                send_message_to_service_bus(
                    rest_id,
                    topic_name,
                    status_message,
                    namespace,
                    status_message_application_properties,
                    use_amqp_over_websockets,
                )
            return

    def _sanitize_output_file_name(
        self, file_name_without_extension: str
    ) -> str:
        """
        Sanitizes the given file name by replacing characters based on predefined replacements.

        Args:
            file_name_without_extension (str): The file name without its extension to be sanitized.

        Returns:
            str: The sanitized file name with characters replaced according to FSA_OUTPUT_CHARACTER_REPLACEMENTS.
        """
        return file_name_without_extension.translate(
            str.maketrans(FSA_OUTPUT_CHARACTER_REPLACEMENTS)
        )

    async def process(
        self,
        auth_token: str,
        request_obj: DocumentProofreaderRequestDTO,
        status_message: StatusMessageData,
        rest_id,
        logger,
        use_amqp_over_websockets: bool,
    ):
        """
        Processes the document proofreader request.

        Args:
            request_obj (DocumentProofreaderRequestDTO): The request object containing all necessary configurations and data.

        Returns:
            None

        The method performs the following steps:
        1. Reads the source file from blob storage.
        2. Optionally sends a status update message to the service bus.
        3. Generates analyzed chunks from the source file.
        4. Optionally sends another status update message to the service bus.
        5. Proofreads the document using the provided configurations and updates the status accordingly.

        Attributes:
            send_status_update (bool): Flag indicating whether to send status updates.
            namespace (str): The fully qualified namespace for the service bus.
            topic_name (str): The topic name for the service bus.
            blob_storage (SyncAzureContainerManager): The blob storage instance for reading the source file.
            source_file_bytes (bytes): The bytes of the source file read from blob storage.
            status_message (StatusMessageData): The status message data for sending updates.
            original_file_name (str): The original file name of the source document.
            analyzed_chunk_generator (AnalyzedChunkGenerator): The generator for creating analyzed chunks.
            analyzed_document_chunks (list): The list of analyzed document chunks.
        """
        send_status_update: bool = request_obj.send_status_update
        namespace = request_obj.service_bus_config.fully_qualified_namespace
        topic_name = request_obj.service_bus_config.topic_name

        status_message.on_step = 1
        logger.info("Reading source file from azure blob storage.[START]")

        try:
            blob_storage = SyncAzureContainerManager(
                account_url=request_obj.blob_config.endpoint,
                account_key=request_obj.blob_config.api_key,
            )
            # Try to list containers to validate credentials
            if not blob_storage.list_containers():
                raise ValueError(
                    "Invalid Azure Blob Storage credentials or insufficient permissions."
                )
        except Exception as e:
            logger.error(
                f"Failed to validate Azure Blob Storage credentials. | {type(e)}: {str(e)}",
                exc_info=True,
            )
            status_message.is_error = True
            status_message.error_message = (
                AgentErrors.AZ_INVALID_BLOB_STORAGE_CREDENTIALS.name
            )
            send_message_to_service_bus(
                rest_id,
                topic_name,
                status_message,
                namespace,
                request_obj.status_message_application_properties,
                use_amqp_over_websockets,
            )
            return

        if not SyncAzureContainerManager.container_exists(
            blob_storage,
            container_name=request_obj.blob_config.source_blob_container,
        ):
            logger.error(
                f"{AgentErrors.AZ_INVALID_SOURCE_CONTAINER.value}",
                exc_info=True,
            )
            status_message.is_error = True
            status_message.error_message = (
                AgentErrors.AZ_INVALID_SOURCE_CONTAINER.name
            )
            send_message_to_service_bus(
                rest_id,
                topic_name,
                status_message,
                namespace,
                request_obj.status_message_application_properties,
                use_amqp_over_websockets,
            )
            return

        if not SyncAzureContainerManager.blob_exists(
            blob_storage,
            container_name=request_obj.blob_config.source_blob_container,
            blob_name=request_obj.blob_config.source_blob_path,
        ):
            logger.error(
                f"{AgentErrors.AZ_INVALID_SOURCE_BLOB}",
                exc_info=True,
            )
            status_message.is_error = True
            status_message.error_message = (
                AgentErrors.AZ_INVALID_SOURCE_BLOB.name
            )
            send_message_to_service_bus(
                rest_id,
                topic_name,
                status_message,
                namespace,
                request_obj.status_message_application_properties,
                use_amqp_over_websockets,
            )
            return

        rag_output_doc_intel_file = extract_content_and_get_output_filename(request_obj.blob_config, request_obj.document_intelligence_config, request_obj.service_bus_config, auth_token, True)
        if rag_output_doc_intel_file:
            logger.info(f"File generated at path: {rag_output_doc_intel_file}")
            request_obj.document_intelligence_config.endpoint = ""
            request_obj.document_intelligence_config.api_key = ""
            request_obj.document_intelligence_config.source_blob_container = request_obj.blob_config.output_blob_container
            request_obj.document_intelligence_config.source_blob_path = rag_output_doc_intel_file
        source_file_bytes = SyncAzureContainerManager.read_blob(
            blob_storage,
            container_name=request_obj.blob_config.source_blob_container,
            blob_name=request_obj.blob_config.source_blob_path,
        )
        if not source_file_bytes:
            logger.error(
                f"Error while reading file data from Azure Blob Storage.",
                exc_info=True,
            )
            status_message.is_error = True
            status_message.error_message = AgentErrors.AZ_BLOB_READ_ERROR.name
            send_message_to_service_bus(
                rest_id,
                topic_name,
                status_message,
                namespace,
                request_obj.status_message_application_properties,
                use_amqp_over_websockets,
            )
            return

        logger.info("Reading source file from azure blob storage.[END]")
        if send_status_update:
            send_message_to_service_bus(
                rest_id,
                topic_name,
                status_message,
                namespace,
                request_obj.status_message_application_properties,
                use_amqp_over_websockets,
            )

        logger.info("Generating analyzed chunks.[START]")
        status_message.on_step = 2
        try:
            analyzed_document_chunks: list[AnalyzedChunk] = []
            original_file_name = (
                request_obj.blob_config.source_blob_path.split("/")[-1]
            )
            di_endpoint = request_obj.document_intelligence_config.endpoint
            di_key = request_obj.document_intelligence_config.api_key
            di_output_container = (
                request_obj.document_intelligence_config.source_blob_container
            )
            di_output_blob = (
                request_obj.document_intelligence_config.source_blob_path
            )
            if di_endpoint == "" and di_key == "":
                di_output_file_bytes = blob_storage.read_blob(
                    di_output_container,
                    di_output_blob,
                )
                if di_output_blob.endswith(".pkl"):
                    file_data = pickle.loads(di_output_file_bytes)
                elif di_output_blob.endswith(".json"):
                    file_data = json.loads(di_output_file_bytes)
                else:
                    logger.error(
                        f"Output format for document intelligence file {di_output_blob} is not supported.| {type(e)}: {str(e)}",
                        exc_info=True,
                    )
                    status_message.is_error = True
                    status_message.error_message = (
                        AgentErrors.UNSUPPORTED_DI_OUTPUT_FILE_FORMAT.name
                    )
                    if send_status_update:
                        send_message_to_service_bus(
                            rest_id,
                            topic_name,
                            status_message,
                            namespace,
                            request_obj.status_message_application_properties,
                            use_amqp_over_websockets,
                        )
                    return
                if not (
                    isinstance(file_data, dict)
                    and "analyzedChunks" in file_data
                ):
                    raise InvalidOperationException("Invalid doc structure")
                try:
                    structured_doc_chunks = [
                        AnalyzedResultChunk(
                            page_offset=analyzed_chunk.get("pageOffset"),
                            analyze_result=convert_dict_to_di_result(
                                analyzed_chunk.get("analyzeResult")
                            ),
                        )
                        for analyzed_chunk in file_data.get(
                            "analyzedChunks", []
                        )
                    ]
                except Exception as e:
                    raise InvalidOperationException(
                        "Error parsing json result", e
                    )
                analyzed_result = structured_doc_chunks[0].analyze_result
                analyzed_document_chunks = [
                    html_pages
                    for html_pages in convert_di_result_to_html(
                        analyzed_result,
                        LLM_CALL_CHUNK_PAGES
                    )
                ]
            else:
                analyzed_chunk_generator = AnalyzedChunkGenerator()
                try:
                    (
                        original_file_name,
                        analyzed_document_chunks,
                        source_file_bytes,
                        analyzed_result,
                    ) = await analyzed_chunk_generator.generate_analyzed_chunks(
                        source_file_bytes,
                        original_file_name,
                        request_obj.document_intelligence_config.endpoint,
                        request_obj.document_intelligence_config.api_key,
                        request_obj.llm_config.endpoint,
                        request_obj.llm_config.api_key,
                    )
                except DIOutputException as e:
                    logger.error(
                        f"{AgentErrors.DI_EXECUTION_ERROR.value} | {type(e)}: {str(e)}",
                        exc_info=True,
                    )
                    status_message.is_error = True
                    status_message.error_message = (
                        AgentErrors.DI_EXECUTION_ERROR.name
                    )
                    if send_status_update:
                        send_message_to_service_bus(
                            rest_id,
                            topic_name,
                            status_message,
                            namespace,
                            request_obj.status_message_application_properties,
                            use_amqp_over_websockets,
                        )
                    return
                except ChunkToHTMLConversionException as e:
                    logger.error(
                        f"{AgentErrors.DI_HTML_CONVERSION_ERROR.value} | {type(e)}: {str(e)}",
                        exc_info=True,
                    )
                    status_message.is_error = True
                    status_message.error_message = (
                        AgentErrors.DI_HTML_CONVERSION_ERROR.name
                    )
                    if send_status_update:
                        send_message_to_service_bus(
                            rest_id,
                            topic_name,
                            status_message,
                            namespace,
                            request_obj.status_message_application_properties,
                            use_amqp_over_websockets,
                        )
                    return
            if len(analyzed_document_chunks) == 0:
                logger.error(
                    f"No content found or blank document {original_file_name}"
                )
                status_message.is_error = True
                status_message.error_message = (
                    AgentErrors.BLANK_SOURCE_FILE_ERROR.name
                )
                if send_status_update:
                    send_message_to_service_bus(
                        rest_id,
                        topic_name,
                        status_message,
                        namespace,
                        request_obj.status_message_application_properties,
                        use_amqp_over_websockets,
                    )
                return
            logger.info("Generating analyzed chunks.[END]")
            if send_status_update:
                send_message_to_service_bus(
                    rest_id,
                    topic_name,
                    status_message,
                    namespace,
                    request_obj.status_message_application_properties,
                    use_amqp_over_websockets,
                )
        except Exception as e:
            logger.error(
                f"Error while generating analyzed chunks. for the {original_file_name} | {type(e)}: {str(e)}",
                exc_info=True,
            )
            status_message.is_error = True
            status_message.error_message = (
                AgentErrors.ANALYZED_CHUNK_GENERATION_FAILED.name
            )
            if send_status_update:
                send_message_to_service_bus(
                    rest_id,
                    topic_name,
                    status_message,
                    namespace,
                    request_obj.status_message_application_properties,
                    use_amqp_over_websockets,
                )
            return
        await self.proofread_document(
            analyzed_result,
            logger,
            request_obj.id,
            send_status_update,
            status_message,
            rest_id,
            namespace,
            topic_name,
            source_file_bytes,
            original_file_name,
            request_obj.prompt_config,
            request_obj.llm_config.endpoint,
            request_obj.llm_config.api_key,
            request_obj.blob_config.endpoint,
            request_obj.blob_config.api_key,
            request_obj.blob_config.output_blob_container,
            request_obj.llm_config.model,
            request_obj.ignorable_terms,
            analyzed_document_chunks,
            request_obj.status_message_application_properties,
            use_amqp_over_websockets,
        )