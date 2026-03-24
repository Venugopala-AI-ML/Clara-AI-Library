from agents_apis.common_dto import StatusMessageData
from agents_apis.code_executor_with_file.code_executor_dto import (
    FileCodeExecutorRequestDTO,
)
from agents_apis.code_executor_with_file.code_interpreter_plugin.code_executor_plugin import (
    execute_code,
)
from clara_ai.azure.blob_storage import SyncAzureContainerManager
from agents_apis.errors import AgentErrors
from agents_apis.communication.azure_service_bus_async import (
    send_message_to_service_bus,
)


class FileCodeExecutorService:

    def convert_code_to_string(self, source_file_bytes: bytes) -> str:
        # Convert the binary data to a string
        blob_text = source_file_bytes.decode("utf-8")

        # Construct the code string
        code_string = ""
        for line in blob_text.splitlines():
            stripped_line = line.rstrip(
                "\n"
            )  # Remove the newline character at the end
            escaped_line = stripped_line.replace(
                '"', '\\"'
            )  # Escape double quotes
            code_string += (
                escaped_line + "\\\n"
            )  # Add double backslashes for the newline

        code_string = code_string.rstrip("\\\n")
        print(code_string)
        code_string = code_string.replace("\\", "")
        # code_string = 'import pandas as pd\nprint("Hello KPMG")'
        return code_string

    async def process(
        self,
        request_obj: FileCodeExecutorRequestDTO,
        status_message: StatusMessageData,
        rest_id: str,
        logger,
        use_amqp_over_websockets: bool = False,
    ):
        send_status_update: bool = request_obj.send_status_update
        namespace = request_obj.service_bus_config.fully_qualified_namespace
        topic_name = request_obj.service_bus_config.topic_name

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

        # if the code is in a file, read it and convert to string
        code_as_string = self.convert_code_to_string(source_file_bytes)
        logger.info("Convert code to string.[END]")

        await execute_code(
            rest_id,
            logger,
            code_as_string,
            endpoint=request_obj.container_app_session_pool_endpoint,
            status_message=status_message,
            send_status_update=request_obj.send_status_update,
            use_amqp_over_websockets=use_amqp_over_websockets,
            namespace=request_obj.service_bus_config.fully_qualified_namespace,
            topic_name=request_obj.service_bus_config.topic_name,
            status_message_application_properties=request_obj.status_message_application_properties,
        )
