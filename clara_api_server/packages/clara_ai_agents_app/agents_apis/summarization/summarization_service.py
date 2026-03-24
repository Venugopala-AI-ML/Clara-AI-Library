import asyncio
import base64
import datetime
import json
import logging
import pickle
from dataclasses import asdict
from typing import Optional

from azure.ai.documentintelligence.models import (
    AnalyzeResult,
)

from agents_apis.common_dto import (
    AnalyzedChunk,
    AnalyzedResultChunk,
    StatusMessageData,
)
from agents_apis.communication.azure_service_bus_async import (
    send_message_to_service_bus,
)
from agents_apis.configs.env_config import OPENAI_API_VERSION
from agents_apis.constants.constants import (
    ASYNC_TASK_TIMEOUT,
    LLM_CALL_CHUNK_COUNT,
    LLM_CALL_CHUNK_PAGES,
)
from agents_apis.doc_ops.annotator.document_annotator import (
    DocumentAnnotator,
)
from agents_apis.doc_ops.extractor.content.data_extractor import (
    DataExtractor,
)
from agents_apis.doc_ops.formatter.output_formatter import (
    OutputFormatter,
)
from agents_apis.doc_ops.generator.analyzed_chunk_generator import (
    AnalyzedChunkGenerator,
)
from agents_apis.errors import AgentErrors
from agents_apis.summarization.summarization_dto import (
    DocumentSummarizationRequestDTO,
)
from agents_apis.utilities.custom_exceptions import (
    ChunkToHTMLConversionException,
    DIOutputException,
)
from agents_apis.utilities.utils import extract_content_and_get_output_filename, get_file_name_and_extension
from clara_ai.api_utils.custom_exceptions import (
    InvalidOperationException,
    ServiceBusSenderException,
)
from clara_ai.azure.blob_storage import SyncAzureContainerManager
from clara_ai.azure.document_intelligence import (
    convert_di_bounds_to_syncfusion_bounds,
    convert_di_result_to_html,
    convert_dict_to_di_result,
)
from clara_ai.datamodels.requests.dto import LlmUsageSvcBusMsgDTO
from clara_ai.openai.openai_utils import AzureOpenAiApi


class DocumentSummarizerService:
    output_formatter = OutputFormatter()
    data_extractor = DataExtractor()
    document_annotator = DocumentAnnotator()

    async def process_summarization(
        self,
        logger: logging.Logger,
        send_status_update,
        status_message: StatusMessageData,
        rest_id: str,
        namespace,
        topic_name,
        status_message_application_properties,
        use_amqp_over_websockets,
        filepath,
        prompt_message,
        open_ai_url,
        open_ai_key,
        model,
        analyzed_chunks: list[str] = [],
        analyzed_result: AnalyzeResult = None,
    ):
        """
        Process the summarization of a document by sending html-chunks to OpenAI API.

        args:
            logger (logging.Logger): Logger instance for logging.
            filepath (str): Path to the file to be summarized.
            open_ai_url (str): OpenAI API URL.
            open_ai_key (str): OpenAI API key.
            open_ai_api_version (str): OpenAI API version.
            model (str): Model to be used for summarization.
            analyzed_chunks (list[str]): List of analyzed chunks to be summarized.

        returns:
            The summary of the document.(str)
            List of data coordinates.(list)
            The name of the output file.(str)
        """
        logger.info(
            f"Processing summarization request for file using OpenAI: {filepath} [START]"
        )
        summary_output = None
        responses = []
        json_str_coordinates = None

        try:
            # Prepare the prompt for OpenAI's model
            for prompt in prompt_message:
                if prompt.prompt_name == "SUMMARY":
                    summary_prompt = base64.b64decode(
                        prompt.system_msg
                    ).decode("utf-8")
                    user_prompt = base64.b64decode(prompt.user_msg).decode(
                        "utf-8"
                    )
                    summarization_prompt_params = prompt.prompt_parameters
                elif prompt.prompt_name == "SUMMARIZE_SUMMARY":
                    summarize_summary_prompt = base64.b64decode(
                        prompt.system_msg
                    ).decode("utf-8")
                    user_prompt = base64.b64decode(prompt.user_msg).decode(
                        "utf-8"
                    )
                    summarization_prompt_params = prompt.prompt_parameters

        except Exception as e:
            logger.error(
                f"Error while preparing prompt for OpenAI. file path: {filepath}, {type(e)}: {str(e)}"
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
            return summary_output, json_str_coordinates

        logger.info(f"Summarize file in chunks: {filepath} [START]")
        ### calling openai api for summarization
        try:
            open_ai_client = AzureOpenAiApi(
                open_ai_url, OPENAI_API_VERSION, open_ai_key
            )
            cors = [
                open_ai_client.async_get_open_ai_response(
                    model,
                    [
                        {"role": "system", "content": summary_prompt},
                        {"role": "user", "content": user_prompt + str(chunk)},
                    ],
                    logger,
                    **summarization_prompt_params,
                )
                for chunk in analyzed_chunks
            ]
            # Collecting the responses in batches of LLM_CALL_CHUNK_COUNT
            try:
                logger.info(
                    f"Calling llm in batches of {LLM_CALL_CHUNK_COUNT} chunks..."
                )
                for i in range(0, len(cors), LLM_CALL_CHUNK_COUNT):
                    responses.extend(
                        await asyncio.wait_for(
                            asyncio.gather(
                                *cors[i : i + LLM_CALL_CHUNK_COUNT],
                                return_exceptions=True,
                            ),
                            ASYNC_TASK_TIMEOUT,
                        )
                    )
                logger.info(f"Summarize file in chunks: {filepath} [END]")

                error_llm_responses = []
                ok_llm_responses: list[str] = []
                input_tokens = 0
                output_tokens = 0
                total_tokens = 0
                model_name: str = None
                for index, llm_responses in enumerate(responses):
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
                        errors = " | ".join(
                            str(er) for er in error_llm_responses
                        )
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
            except Exception as e:
                logger.error(
                    f"Error while calling llm in batches of {LLM_CALL_CHUNK_COUNT} chunks. file path: {filepath}, {type(e)}: {str(e)}"
                )
                status_message.is_error = True
                status_message.error_message = (
                    AgentErrors.CALLING_OPENAI_IN_BATCHES_FAILURE.name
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
                return summary_output, json_str_coordinates

            logger.info(
                f"Generating final summary of chunk's summary: {filepath} [START]"
            )
            try:
                system_message = {
                    "role": "system",
                    "content": summarize_summary_prompt,
                }
                messages = [
                    system_message,
                    {
                        "role": "user",
                        "content": " ".join([str(j) for j in responses]),
                    },
                ]
                final_summary = (
                    await open_ai_client.async_get_open_ai_response(
                        model,
                        messages,
                        logger,
                        **summarization_prompt_params,
                    )
                )
                logger.info(
                    f"Generating final summary of chunk's summary: {filepath} [END]"
                )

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
            except Exception as e:
                logger.error(
                    f"Error Generating final summary of chunk's summary for summarization. file path: {filepath}, {type(e)}: {str(e)}"  # | OpenAI response: {final_summary}"
                )
                status_message.is_error = True
                status_message.error_message = (
                    AgentErrors.OPEN_AI_CALL_ERROR.name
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
                return summary_output, json_str_coordinates

            # format the OPENAI json response
            try:

                def extract_json_content(text):
                    try:
                        output = self.data_extractor.extract_json_string(text)
                        generated_output = json.loads(output)
                    except Exception as e:
                        logger.error(
                            f"Error while generating json output. file path: {filepath}. {type(e)}: {str(e)}"
                        )
                        output = self.data_extractor.extract_json_string(
                            repr(str(text))
                        )
                        generated_output = json.loads(output)
                    return generated_output

                generated_output = extract_json_content(final_summary.content)
                summary_output = generated_output["summary"]
            except Exception as err:
                logger.error(
                    f"Error while processing json output from OpenAI for file. {filepath} | {type(err)}: {str(err)}",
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
                return summary_output, json_str_coordinates

            logger.info(
                f"Processing summarization request for file using OpenAI: {filepath} [END]"
            )
        except Exception as err:
            logger.error(
                f"Error while processing summarization request for file. {filepath} | {type(err)}: {str(err)}",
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
            return summary_output, json_str_coordinates

        ### get the reference coordinates for the summary output
        logger.info(
            f"Processing reference coordinates for the summary output [START]"
        )
        try:
            # get the reference coordinates
            reference_coordinates = [
                self.document_annotator._get_reference_coordinates(
                    ref.strip(), analyzed_result
                )
                for ref in generated_output["reference"].split(",")
                if ref
            ]
            # convert the coordinates to syncfusion format
            cordinates_list = [
                convert_di_bounds_to_syncfusion_bounds(one_detail)
                for one_detail in reference_coordinates
                if one_detail
            ]
            # convert the coordinates to json string
            json_str_coordinates = json.dumps(
                [asdict(coord) for coord in cordinates_list if coord]
            )
            logger.info(
                f"Processing reference coordinates for file. {filepath} [END]"
            )
        except Exception as err:
            logger.error(
                f"Error while processing reference coordinates for file. {filepath} | {type(err)}: {str(err)}",
                exc_info=True,
            )
            json_str_coordinates = None
            status_message.is_error = True
            status_message.error_message = (
                AgentErrors.GET_REFERENCE_COORDINATES_ERROR.name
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
            return summary_output, json_str_coordinates

        return summary_output, json_str_coordinates

    async def summarize_document(
        self,
        logger: logging.Logger,
        request_id: str,
        send_status_update: bool,
        status_message: StatusMessageData,
        rest_id: str,
        namespace: str,
        topic_name: str,
        filepath: str,
        prompt_message: list,
        open_ai_url: str,
        open_ai_key: str,
        account_name: str,
        account_key: str,
        container_name: str,
        model: str,
        analyzed_result: AnalyzeResult,
        analyzed_chunks: list[str] = [],
        status_message_application_properties: Optional[dict] = None,
        use_amqp_over_websockets: bool = False,
    ):
        """
        Summarize a document by extracting text.

        Args:
            filename (str): The name of the file.
            file_bytes (bytes): The content of the file in bytes.
            tenant_id (str): The tenant ID for authentication.
            client_id (str): The client ID for authentication.
            client_secret (str): The client secret for authentication.
            account_url (str): The URL of the blob storage account.
            account_key (str): The key for the blob storage account.
            container_name (str): The name of the container in blob storage.
            ignorable_terms (list[str] | None, optional): Terms to ignore during error analysis. Defaults to None.
            analyzed_chunks (list[AnalyzedChunk], optional): Pre-analyzed chunks of the document. Defaults to [].

        Returns:
            dict: A dictionary containing the status and the name of the output blob.
        """
        # summarize data using openai
        logger.info("Process Summarization of input file.[START]")
        filename_wo_ext, file_extension = get_file_name_and_extension(filepath)
        output_file_name = f"summary_output_{filename_wo_ext}_{datetime.datetime.now(datetime.UTC).strftime('%Y%m%d_%H%M%S')}.txt"

        status_message.on_step = 3
        try:
            summary_output, data_coordinates = (
                await self.process_summarization(
                    logger,
                    send_status_update,
                    status_message,
                    rest_id,
                    namespace,
                    topic_name,
                    status_message_application_properties,
                    use_amqp_over_websockets,
                    filepath,
                    prompt_message,
                    open_ai_url,
                    open_ai_key,
                    model,
                    analyzed_chunks,
                    analyzed_result,
                )
            )
            if summary_output is None:
                logger.error(
                    f"Error while processing summarization request for file. {filepath}"
                )
                return
            if data_coordinates is None:
                logger.error(
                    f"Error while processing reference coordinates for file. {filepath}"
                )
                return

            logger.info("Process Summarization of input file.[END]")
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
                f"Error while summarizing file. {filepath} | {type(err)}: {str(err)}",
                exc_info=True,
            )
            status_message.is_error = True
            status_message.error_message = (
                AgentErrors.FILE_SUMMARIZATION_FAILURE.name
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

        # upload the output to blob storage
        logger.info("Uploading summary output file to blob storage.[START]")
        status_message.on_step = 4
        try:
            blob_storage = SyncAzureContainerManager(
                account_url=account_name,
                account_key=account_key,
            )
        except Exception as err:
            logger.error(
                f"Error while Initializing Azure Blob Storage. | {type(err)}: {str(err)}",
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
            blob_path = f"{request_id}/output/{output_file_name}"
            blob_storage.upload_blob(container_name, blob_path, summary_output)
            logger.info("Uploading summary output file to blob storage.[END]")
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
                f"Error while uploading file to Azure Blob Storage.| filename: {output_file_name}, {type(e)}: {str(e)}",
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

    async def process(
        self,
        request_obj: DocumentSummarizationRequestDTO,
        status_message: StatusMessageData,
        auth_token: str,
        rest_id: str,
        logger,
        use_amqp_over_websockets: bool = False,
    ):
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
        analyzed_document_chunks: list[AnalyzedChunk] = []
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
                for analyzed_chunk in structured_doc_chunks:
                    analyzed_document_chunks.append(
                        [
                            html_pages
                            for html_pages in convert_di_result_to_html(
                                analyzed_chunk.analyze_result,
                                LLM_CALL_CHUNK_PAGES,
                            )
                        ]
                    )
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

        await self.summarize_document(
            logger,
            request_obj.id,
            send_status_update,
            status_message,
            rest_id,
            namespace,
            topic_name,
            original_file_name,
            request_obj.prompt_config,
            request_obj.llm_config.endpoint,
            request_obj.llm_config.api_key,
            request_obj.blob_config.endpoint,
            request_obj.blob_config.api_key,
            request_obj.blob_config.output_blob_container,
            request_obj.llm_config.model,
            analyzed_result,
            analyzed_document_chunks,
            request_obj.status_message_application_properties,
            use_amqp_over_websockets,
        )
