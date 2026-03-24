import os
from typing import Optional

from agents_apis.comment_extractor.comment_extractor_dto import (
    CommentExtractorRequestDTO,
)
from agents_apis.common_dto import (
    DocumentIntelligenceConfig,
    OpenAIConfig,
    StatusMessageData,
)
from agents_apis.communication.azure_service_bus_async import (
    send_message_to_service_bus,
)
from agents_apis.doc_ops.extractor.comment.comment_extractor import (
    CommentExtractor,
)
from agents_apis.errors import AgentErrors
from agents_apis.utilities.custom_exceptions import (
    BlankDocumentException,
    CommentExtractionException,
    ZipFileGenerationException,
)
from agents_apis.utilities.utils import extract_content_and_get_output_filename
from clara_ai.azure.blob_storage import SyncAzureContainerManager


class CommentExtractorService:
    async def extract_comments(
        self,
        request_obj,
        auth_token: str,
        request_id: str,
        send_status_update: bool,
        status_message: StatusMessageData,
        rest_id: str,
        logger,
        namespace: str,
        topic_name: str,
        storage_account_name,
        storage_account_key,
        input_container_name,
        output_container_name,
        file_name: str,
        doc_intelligence_endpoint: str,
        doc_intelligence_api_key: str,
        di_output_container: str,
        di_output_blob: str,
        open_ai_url: str,
        open_ai_key: str,
        status_message_application_properties: Optional[dict] = None,
        use_amqp_over_websockets: bool = False,
        fetch_data_snipper_coordinates: bool = False,
    ) -> str:
        """
        Extract comments from a PDF file stored in an Azure Blob Storage container.
        Args:
            send_status_update (bool): Flag to indicate if status updates should be sent.
            status_message (dict): Data to include in the status message.
            namespace (str): The namespace for the service bus.
            topic_name (str): The topic name for the service bus.
            storage_account_name (str): The name of the Azure storage account.
            storage_account_key (str): The key for the Azure storage account.
            input_container_name (str): The name of the input container in Azure Blob Storage.
            output_container_name (str): The name of the output container in Azure Blob Storage.
            file_name (str): The name of the file to process.
        Returns:
            str: The path to the output blob if successful, or an error message if an exception occurs.
        Raises:
            InvalidRequestException: If the request is invalid.
            Exception: For any other exceptions that occur during processing.
        """
        _, file_extension = os.path.splitext(file_name)
        file_extension = file_extension.lower()

        logger.info("Reading source file from azure blob storage.[START]")
        status_message.on_step = 1
        try:
            blob_storage = SyncAzureContainerManager(
                account_url=storage_account_name,
                account_key=storage_account_key,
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
                status_message_application_properties,
                use_amqp_over_websockets,
            )
            return

        if not SyncAzureContainerManager.container_exists(
            blob_storage,
            container_name=input_container_name,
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
                status_message_application_properties,
                use_amqp_over_websockets,
            )
            return

        if not SyncAzureContainerManager.blob_exists(
            blob_storage,
            container_name=input_container_name,
            blob_name=file_name,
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
                status_message_application_properties,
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
            container_name=input_container_name,
            blob_name=file_name,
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
                status_message_application_properties,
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
                status_message_application_properties,
                use_amqp_over_websockets,
            )

        comment_extractor = CommentExtractor()
        logger.info("Extracting comments from file.[START]")
        status_message.on_step = 2

        try:
            output_bytes, output_filename = (
                await comment_extractor.extract_comments(
                    logger,
                    source_file_bytes,
                    file_name,
                    doc_intelligence_endpoint,
                    doc_intelligence_api_key,
                    di_output_container,
                    di_output_blob,
                    blob_storage,
                    open_ai_url,
                    open_ai_key,
                    fetch_data_snipper_coordinates,
                )
            )
            logger.info("Extracting comments from file.[END]")
            if send_status_update:
                send_message_to_service_bus(
                    rest_id,
                    topic_name,
                    status_message,
                    namespace,
                    status_message_application_properties,
                    use_amqp_over_websockets,
                )
        except BlankDocumentException as err:
            logger.error(
                f"{AgentErrors.BLANK_SOURCE_FILE_ERROR.value} | {type(err)}: {str(err)}",
                exc_info=True,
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
                    status_message_application_properties,
                    use_amqp_over_websockets,
                )
            return
        except CommentExtractionException as err:
            logger.error(
                f"{AgentErrors.COMMENT_EXTRACTION_FAILURE.value} | {type(err)}: {str(err)}",
                exc_info=True,
            )
            status_message.is_error = True
            status_message.error_message = (
                AgentErrors.COMMENT_EXTRACTION_FAILURE.name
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
        except ZipFileGenerationException as err:
            logger.error(
                f"{AgentErrors.ZIP_FILE_GENERATION_FAILURE.value} | {type(err)}: {str(err)}",
                exc_info=True,
            )
            status_message.is_error = True
            status_message.error_message = (
                AgentErrors.ZIP_FILE_GENERATION_FAILURE.name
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
                f"{AgentErrors.COMMENT_EXTRACTION_OTHER_FAILURE.value} {file_name}. | {type(err)}: {str(err)}",
                exc_info=True,
            )
            status_message.is_error = True
            status_message.error_message = (
                AgentErrors.COMMENT_EXTRACTION_OTHER_FAILURE.name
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

        logger.info("Uploading output file to azure blob storage.[START]")
        status_message.on_step = 3
        if not blob_storage.container_exists(output_container_name):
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
            blob_path = f"{request_id}/output/{output_filename}"
            blob_storage.upload_blob(
                output_container_name, blob_path, output_bytes
            )
            logger.info("Uploading output file to azure blob storage.[END]")
            status_message.is_completed = True
            status_message.output_type = "FILE"
            status_message.output = blob_path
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
                f"Error while uploading file {blob_path} to Azure Blob Storage. | {type(err)}: {str(err)}",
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
        auth_token: str,
        request_obj: CommentExtractorRequestDTO,
        status_message: StatusMessageData,
        rest_id: str,
        logger,
        doc_intelligence_config: DocumentIntelligenceConfig,
        open_ai_config: OpenAIConfig,
        use_amqp_over_websockets: bool = False,
        fetch_data_snipper_coordinates: bool = False,
    ):
        """
        Processes the given request object to extract comments.

        Args:
            request_obj (CommentExtractorRequestDTO): The request object containing the necessary data for comment extraction.

        Returns:
            The result of the comment extraction process.

        """
        return await self.extract_comments(
            request_obj,
            auth_token,
            request_obj.id,
            request_obj.send_status_update,
            status_message,
            rest_id,
            logger,
            request_obj.service_bus_config.fully_qualified_namespace,
            request_obj.service_bus_config.topic_name,
            request_obj.blob_config.endpoint,
            request_obj.blob_config.api_key,
            request_obj.blob_config.source_blob_container,
            request_obj.blob_config.output_blob_container,
            request_obj.blob_config.source_blob_path,
            doc_intelligence_config.endpoint,
            doc_intelligence_config.api_key,
            doc_intelligence_config.source_blob_container,
            doc_intelligence_config.source_blob_path,
            open_ai_config.endpoint,
            open_ai_config.api_key,
            request_obj.status_message_application_properties,
            use_amqp_over_websockets,
            fetch_data_snipper_coordinates,
        )
