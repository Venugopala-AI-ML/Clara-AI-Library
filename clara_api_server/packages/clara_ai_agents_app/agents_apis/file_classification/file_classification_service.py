import base64
import json
import logging
import pickle
from dataclasses import asdict
from io import StringIO
from typing import Optional

from agents_apis.utilities.utils import extract_content_and_get_output_filename
from azure.ai.documentintelligence.aio import (
    DocumentIntelligenceClient as AsyncDocumentIntelligenceClient,
)
from azure.ai.documentintelligence.models import (
    AnalyzeResult,
)
from azure.core.credentials import AzureKeyCredential

from agents_apis.common_dto import AnalyzedResultChunk, StatusMessageData
from agents_apis.communication.azure_service_bus_async import (
    send_message_to_service_bus,
)
from agents_apis.configs.env_config import OPENAI_API_VERSION
from agents_apis.constants.constants import (
    FILE_CLASSIFICATION_NUM_PAGES,
    LLM_CALL_CHUNK_PAGES,
    classification_type,
)
from agents_apis.doc_ops.generator.analyzed_chunk_generator import (
    AnalyzedChunkGenerator,
)
from agents_apis.errors import AgentErrors
from agents_apis.file_classification.file_classification_dto import (
    FileClassificationRequestDTO,
)
from agents_apis.utilities.custom_exceptions import (
    ChunkToHTMLConversionException,
    DIOutputException,
)
from clara_ai.api_utils.custom_exceptions import (
    InvalidOperationException,
    ServiceBusSenderException,
)
from clara_ai.azure.blob_storage import SyncAzureContainerManager
from clara_ai.azure.document_intelligence import (
    convert_di_result_to_html,
    convert_dict_to_di_result,
)
from clara_ai.datamodels.requests.dto import LlmUsageSvcBusMsgDTO
from clara_ai.openai.openai_utils import AzureOpenAiApi


class FileClassificationService:

    async def classify_files_with_openai(
        self,
        logger: logging.Logger,
        file_text,
        prompt_message,
        open_ai_url,
        open_ai_key,
        open_ai_api_version,
        model,
        send_status_update,
        status_message: StatusMessageData,
        rest_id: str,
        namespace,
        topic_name,
        status_message_application_properties,
        use_amqp_over_websockets,
    ) -> str:
        """
        Classifies files using OpenAI's model based on the provided text and file category.

        Args:
            text (str): The text content to be classified.
            file_category (str): The category of the file.
            prompt_value (str): The prompt template to be used for classification.
            prompt_parameters (str): JSON string containing additional parameters for the prompt.

        Returns:
            str: The classification result from OpenAI's model.
        """
        file_type = None
        logger.info("Preparing prompt for OpenAI. [START]")
        try:
            # Prepare the prompt for OpenAI's model
            for prompt in prompt_message:
                if prompt.prompt_name == "FILE_CLASSIFICATION":
                    system_prompt = base64.b64decode(prompt.system_msg).decode(
                        "utf-8"
                    )
                    user_prompt = base64.b64decode(prompt.user_msg).decode(
                        "utf-8"
                    )
                    classification_prompt_params = prompt.prompt_parameters

            messages = [
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": user_prompt % (file_text, classification_type),
                },
            ]
            logger.info("Preparing prompt for OpenAI. [END]")
        except Exception as e:
            logger.error(
                f"Error while preparing prompt for OpenAI. | {type(e)}: {str(e)}",
                exc_info=True,
            )
            status_message.is_error = True
            status_message.error_message = (
                AgentErrors.PREPARING_PROMPT_FAILURE.name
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
            return file_type

        logger.info("Classifying file using OpenAI's model. [START]")
        try:
            open_ai_client = AzureOpenAiApi(
                open_ai_url, OPENAI_API_VERSION, open_ai_key
            )
            response_text = await open_ai_client.async_get_open_ai_response(
                model,
                messages,
                logger,
                **classification_prompt_params,
            )
            error_llm_responses = []
            ok_llm_responses: list[str] = []
            input_tokens = 0
            output_tokens = 0
            total_tokens = 0
            model_name: str = None
            llm_responses = response_text
            if isinstance(llm_responses, BaseException):
                error_llm_responses.append(llm_responses)
            else:
                ok_llm_responses.append(llm_responses.content)
                input_tokens += llm_responses.usage.input_tokens
                output_tokens += llm_responses.usage.output_tokens
                total_tokens += llm_responses.usage.total_tokens
                if not model_name:
                    model_name = llm_responses.usage.model_name
            if not ok_llm_responses:
                errors = " | ".join(str(er) for er in error_llm_responses)
                raise InvalidOperationException(
                    f"All LLM calls failed | {errors}"
                )
            status_message.monitoring = [
                LlmUsageSvcBusMsgDTO(
                    "azure_open_ai_completion",
                    model_name,
                    model,
                    input_tokens,
                    output_tokens,
                    total_tokens,
                ).__dict__
            ]
            logger.info("Classifying file using OpenAI's model. [END]")

            file_type = "other"
            if response_text.content.lower() == "true":
                file_type = classification_type
            logger.info(f"File type classified as: {file_type}")
            return file_type
        except Exception as e:
            logger.error(
                f"Error while classifying file using OpenAI. | {type(e)}: {str(e)}",
                exc_info=True,
            )
            status_message.is_error = True
            status_message.error_message = (
                AgentErrors.FAILED_FILE_CLASSIFICATION_USING_OPENAI.name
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

            return file_type

    async def classify_file(
        self,
        logger: logging.Logger,
        send_status_update,
        status_message: StatusMessageData,
        rest_id: str,
        namespace,
        topic_name,
        prompt_message,
        open_ai_url,
        open_ai_key,
        model,
        analyzed_result: AnalyzeResult,
        status_message_application_properties: Optional[dict] = None,
        use_amqp_over_websockets: bool = False,
    ):
        logger.info("Extracting text content from analyzed chunks.[START]")
        status_message.on_step = 3
        try:
            # Get the text content of the file
            file_text_io = StringIO()
            for paragraph in analyzed_result.paragraphs:
                file_text_io.write(paragraph["content"])
                file_text_io.write(" ")

                if (
                    isinstance(
                        paragraph["boundingRegions"][0]["pageNumber"], int
                    )
                    and int(paragraph["boundingRegions"][0]["pageNumber"])
                    <= FILE_CLASSIFICATION_NUM_PAGES
                ):
                    continue
                else:
                    break

            file_text = file_text_io.getvalue()
            file_text = file_text.strip()
            file_text_io.close()
            logger.info("Extracting text content from analyzed chunks.[END]")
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
                f"Error while extracting text from pages and tables. | {type(e)}: {str(e)}",
                exc_info=True,
            )
            status_message.is_error = True
            status_message.error_message = (
                AgentErrors.CHUNK_EXTRACTION_FAILED.name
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

        logger.info("Processing file classification using OpenAI.[START]")
        status_message.on_step = 4
        try:
            file_type = await self.classify_files_with_openai(
                logger,
                file_text,
                prompt_message,
                open_ai_url,
                open_ai_key,
                OPENAI_API_VERSION,
                model,
                send_status_update,
                status_message,
                rest_id,
                namespace,
                topic_name,
                status_message_application_properties,
                use_amqp_over_websockets,
            )
            if file_type is None:
                logger.error(
                    f"Error while classifying file using OpenAI. ",
                    exc_info=True,
                )
                return

            logger.info("Processing file classification using OpenAI.[END]")
            if send_status_update:
                status_message.is_completed = True
                status_message.output_type = "TEXT"
                status_message.output = file_type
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
                f"Error while classifying file. | {type(e)}: {str(e)}",
                exc_info=True,
            )
            status_message.is_error = True
            status_message.error_message = (
                AgentErrors.FAILED_FILE_CLASSIFICATION_USING_OPENAI.name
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

    async def process(
        self,
        request_obj: FileClassificationRequestDTO,
        status_message: StatusMessageData,
        auth_token: str,
        rest_id: str,
        logger,
        use_amqp_over_websockets: bool = False,
    ):
        send_status_update: bool = request_obj.send_status_update
        namespace = request_obj.service_bus_config.fully_qualified_namespace
        topic_name = request_obj.service_bus_config.topic_name

        logger.info("Reading source file from azure blob storage.[START]")
        status_message.on_step = 1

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
        # Generate analyzed chunks
        status_message.on_step = 2
        try:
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
                    return
                except ChunkToHTMLConversionException as e:
                    logger.error(
                        f"{AgentErrors.DI_HTML_CONVERSION_ERROR.value} | {type(e)}: {str(e)}",
                        exc_info=True,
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
        await self.classify_file(
            logger,
            send_status_update,
            status_message,
            rest_id,
            namespace,
            topic_name,
            request_obj.prompt_config,
            request_obj.llm_config.endpoint,
            request_obj.llm_config.api_key,
            request_obj.llm_config.model,
            analyzed_result,
            request_obj.status_message_application_properties,
            use_amqp_over_websockets,
        )
