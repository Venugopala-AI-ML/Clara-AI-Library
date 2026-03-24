import asyncio
import inspect
import io
import logging
import os
import re
from collections.abc import Awaitable, Callable
from typing import Annotated, Any

from azure.storage.blob import BlobServiceClient
from httpx import AsyncClient, HTTPStatusError
from pydantic import ValidationError
from semantic_kernel.core_plugins.sessions_python_tool.sessions_remote_file_metadata import (
    SessionsRemoteFileMetadata,
)
from semantic_kernel.functions.kernel_function_decorator import kernel_function
from semantic_kernel.kernel_pydantic import HttpsUrl

from agents_apis.code_interpreter_multifiles.code_interpreter_plugin.code_interpreter_sessions_settings import (
    ACASessionsSettings,
    SessionsPythonSettings,
)
from agents_apis.common_dto import StatusMessageData
from agents_apis.communication.azure_service_bus_async import (
    send_message_to_service_bus,
)
from agents_apis.constants.constants import (
    HTTP_USER_AGENT,
    SESSIONS_API_VERSION,
    USER_AGENT,
    version_info,
)
from agents_apis.errors import AgentErrors
from agents_apis.utilities.custom_exceptions import (
    FunctionExecutionError,
    FunctionInitializationError,
)
from clara_ai.azure.blob_storage import SyncAzureContainerManager

logger = logging.getLogger(__name__)

SESSIONS_USER_AGENT = f"{HTTP_USER_AGENT}/{version_info} (Language=Python)"


class code_interpreter_plugin:
    """A plugin for running Python code in an Azure Container Apps dynamic sessions code interpreter."""

    rest_id: str
    pool_management_endpoint: HttpsUrl
    settings: SessionsPythonSettings
    auth_callback: Callable[..., Any | Awaitable[Any]]
    http_client: AsyncClient
    account_url: str
    account_key: str
    input_container: str
    output_container: str
    status_message: StatusMessageData | None = None
    status_message_application_properties: dict[str, str] | None = None
    use_amqp_over_websockets: bool = False

    def __init__(
        self,
        rest_id: str,
        request_id: str | None = None,
        auth_callback: Callable[..., Any | Awaitable[Any]] | None = None,
        pool_management_endpoint: str | None = None,
        settings: SessionsPythonSettings | None = None,
        http_client: AsyncClient | None = None,
        env_file_path: str | None = None,
        token_endpoint: str | None = None,
        account_url: str | None = None,
        account_key: str | None = None,
        input_container: str | None = None,
        output_container: str | None = None,
        status_message: StatusMessageData | None = None,
        send_status_update: bool = False,
        namespace: str | None = None,
        topic_name: str | None = None,
        status_message_application_properties: dict[str, str] | None = None,
        use_amqp_over_websockets: bool = False,
        **kwargs,
    ):
        """Initializes a new instance of the SessionsPythonTool class."""
        try:
            aca_settings = ACASessionsSettings.create(
                env_file_path=env_file_path,
                pool_management_endpoint=pool_management_endpoint,
                token_endpoint=token_endpoint,
            )
        except ValidationError as e:
            logger.error(
                f"Failed to load the ACASessionsSettings with message: {e!s}"
            )
            raise FunctionInitializationError(
                f"Failed to load the ACASessionsSettings with message: {e!s}"
            ) from e

        if not settings:
            settings = SessionsPythonSettings()

        if not http_client:
            http_client = AsyncClient(timeout=None, verify=False)

        if auth_callback is None:
            auth_callback = self._default_auth_callback(aca_settings)
        self.request_id = request_id
        self.status_message = status_message
        self.pool_management_endpoint = pool_management_endpoint
        self.settings = settings
        self.auth_callback = auth_callback
        self.http_client = http_client
        self.account_url = account_url
        self.account_key = account_key
        self.input_container = input_container
        self.output_container = output_container
        self.send_status_update = send_status_update
        self.namespace = namespace
        self.topic_name = topic_name
        self.status_message_application_properties = (
            status_message_application_properties
        )
        self.use_amqp_over_websockets = use_amqp_over_websockets
        self.rest_id = rest_id
        self._auth_string = None
        self.output_files = []
        self.input_files = []

    # region Helper Methods
    def _default_auth_callback(
        self, aca_settings: ACASessionsSettings
    ) -> Callable[..., Any | Awaitable[Any]]:
        """Generates a default authentication callback using the ACA settings."""
        token = aca_settings.get_sessions_auth_token()

        if token is None:
            logger.error(
                "Failed to retrieve the client auth token using method- get_sessions_auth_token"
            )
            raise FunctionInitializationError(
                "Failed to retrieve the client auth token."
            )

        def auth_callback() -> str:
            """Retrieve the client auth token."""
            logger.info(
                "Retrieved the client auth token using method- get_sessions_auth_token"
            )
            return token

        return auth_callback

    async def _ensure_auth_token(self) -> str:
        """Ensure the auth token is valid and handle both sync and async callbacks."""
        try:
            if inspect.iscoroutinefunction(self.auth_callback):
                self._auth_string = await self.auth_callback()
            else:
                self._auth_string = self.auth_callback()
        except Exception as e:
            logger.error(
                f"Failed to validate the client auth token with message: {e!s}"
            )
            raise FunctionExecutionError(
                f"Failed to validate the client auth token with message: {e!s}"
            ) from e

        return self._auth_string

    def _sanitize_input(self, code: str) -> str:
        """Sanitize input to the python REPL.
        Remove whitespace, backtick & python (if llm mistakes python console as terminal).
        Args:
            code (str): The query to sanitize
        Returns:
            str: The sanitized query
        """
        # Removes `, whitespace & python from start
        code = re.sub(r"^(\s|`)*(?i:python)?\s*", "", code)
        # Removes whitespace & ` from end
        return re.sub(r"(\s|`)*$", "", code)

    def _build_url_with_version(self, base_url, endpoint, params):
        """Builds a URL with the provided base URL, endpoint, and query parameters."""
        params["api-version"] = SESSIONS_API_VERSION
        query_string = "&".join(
            [f"{key}={value}" for key, value in params.items()]
        )
        if not base_url.endswith("/"):
            base_url += "/"
        if endpoint.endswith("/"):
            endpoint = endpoint[:-1]
        return f"{base_url}{endpoint}?{query_string}"

    # endregion

    # region Kernel Functions
    @kernel_function(
        name="upload_file",
        description="Uploads a file for the current Session ID",
    )
    async def upload_file(
        self,
        *,
        local_file_path: Annotated[
            str, "The path to the local file in the blob storage"
        ],
        remote_file_path: Annotated[
            str | None,
            "The remote path to the file in the session. Defaults to /mnt/data",
        ] = None,
    ) -> Annotated[
        SessionsRemoteFileMetadata, "The metadata of the uploaded file"
    ]:
        # input filename
        if not local_file_path:
            logger.error("No input file provided for upload.")
            raise FunctionExecutionError(
                "Please provide an input file to upload. Make Sure the file exists in the blob storage."
            )

        try:
            stage = "SETUP_CONFIG_FOR_FILE_UPLOAD"
            logger.info(
                f"Stage: {stage}, Configuration for file upload {local_file_path}. [START]"
            )
            file_path = os.path.basename(local_file_path)
            self.input_files.append(local_file_path)
            auth_token = await self._ensure_auth_token()
            self.http_client.headers.update(
                {
                    "Authorization": f"Bearer {auth_token}",
                    USER_AGENT: SESSIONS_USER_AGENT,
                }
            )
            url = self._build_url_with_version(
                base_url=str(self.pool_management_endpoint),
                endpoint="files/upload",
                params={"identifier": self.settings.session_id},
            )
            logger.info(f"Upload-File url: {url}")
            logger.info(
                f"Stage: {stage},  Configuration for file upload {local_file_path}.[END]"
            )

            stage = "GET_FILE_FROM_BLOB_STORAGE"
            logger.info(
                f"Stage: {stage}, Get file {local_file_path} from blob storage to upload in session pool.[START]"
            )
            blob_service_client = BlobServiceClient(
                account_url=self.account_url,
                credential=self.account_key,
            )
            blob_client = blob_service_client.get_blob_client(
                container=self.input_container, blob=local_file_path
            )
            stream = io.BytesIO()
            download_stream = blob_client.download_blob()
            download_stream.readinto(stream)
            stream.seek(0)
            logger.info(
                f"Stage: {stage}, Get file {local_file_path} from blob storage to upload in session pool.[END]"
            )

            stage = "UPLOAD_FILE_TO_SESSION_POOL"
            logger.info(
                f"Stage: {stage}, Uploading file {file_path} to the session pool.[START]"
            )
            files = {"file": (file_path, stream)}

            await asyncio.sleep(5)
            response = await self.http_client.post(url=url, files=files)
            await asyncio.sleep(5)

            logger.info(f"File upload response: {response}")
            response.raise_for_status()
            response_json = response.json()
            upload_file_output = SessionsRemoteFileMetadata.from_dict(
                response_json["value"][0]["properties"]
            )
            logger.info(
                f"Stage: {stage}, Uploading file {local_file_path} to the session pool.[END]. File metadata: {upload_file_output!s}"
            )

            self.status_message.on_step = 1.1
            if self.send_status_update:
                self.status_message.is_error = False
                self.status_message.is_completed = False
                self.status_message.output_type = "TEXT"
                self.status_message.output = (
                    f"File-'{local_file_path}' uploaded to session pool."
                )
                send_message_to_service_bus(
                    self.rest_id,
                    self.topic_name,
                    self.status_message,
                    self.namespace,
                    self.status_message_application_properties,
                    self.use_amqp_over_websockets,
                )
                logger.info(
                    msg=f"Upload File Status message updated: {self.status_message}"
                )

            # code to list files
            async def list_files_in_session():
                stage = "SETUP_CONFIG_FOR_LIST_FILES"
                logger.info(
                    f"Stage: {stage}, Setting up configuration for listing files.[START]"
                )
                auth_token = await self._ensure_auth_token()
                self.http_client.headers.update(
                    {
                        "Authorization": f"Bearer {auth_token}",
                        USER_AGENT: SESSIONS_USER_AGENT,
                    }
                )
                url = self._build_url_with_version(
                    base_url=str(self.pool_management_endpoint),
                    endpoint="files",
                    params={"identifier": self.settings.session_id},
                )
                logger.info(f"List-File url: {url}")
                logger.info(
                    f"Stage: {stage}, Setting up configuration for listing files.[END]"
                )

                stage = "LIST_FILES_IN_SESSION_POOL"
                logger.info(
                    f"Stage: {stage}, Listing files in the session pool.[START]"
                )
                response = await self.http_client.get(
                    url=url,
                )
                response.raise_for_status()
                response_json = response.json()
                logger.info(
                    f"Stage: {stage}, Listing files in the session pool.[END]"
                )
                logger.info(
                    f"Files listed successfully. Number of files: {len(response_json['value'])}, Files: {response_json}"
                )
                filenames = [
                    file["properties"]["filename"]
                    for file in response_json["value"]
                ]
                logger.info(f"Files uploaded to Session pool: {filenames}")
                return filenames

            filenames = await list_files_in_session()

            for file in self.input_files:
                if file in filenames:
                    continue
                else:
                    # upload files
                    stage = "SETUP_CONFIG_FOR_FILE_UPLOAD"
                    logger.info(
                        f"Stage: {stage}, Configuration for file upload {file}. [START]"
                    )
                    file_path = os.path.basename(file)
                    self.input_files.append(file)
                    auth_token = await self._ensure_auth_token()
                    self.http_client.headers.update(
                        {
                            "Authorization": f"Bearer {auth_token}",
                            USER_AGENT: SESSIONS_USER_AGENT,
                        }
                    )
                    url = self._build_url_with_version(
                        base_url=str(self.pool_management_endpoint),
                        endpoint="files/upload",
                        params={"identifier": self.settings.session_id},
                    )
                    logger.info(f"Upload-File url: {url}")
                    logger.info(
                        f"Stage: {stage},  Configuration for file upload {file}.[END]"
                    )

                    stage = "GET_FILE_FROM_BLOB_STORAGE"
                    logger.info(
                        f"Stage: {stage}, Get file {file} from blob storage to upload in session pool.[START]"
                    )
                    blob_service_client = BlobServiceClient(
                        account_url=self.account_url,
                        credential=self.account_key,
                    )
                    blob_client = blob_service_client.get_blob_client(
                        container=self.input_container, blob=file
                    )
                    stream = io.BytesIO()
                    download_stream = blob_client.download_blob()
                    download_stream.readinto(stream)
                    stream.seek(0)
                    logger.info(
                        f"Stage: {stage}, Get file {file} from blob storage to upload in session pool.[END]"
                    )

                    stage = "UPLOAD_FILE_TO_SESSION_POOL"
                    logger.info(
                        f"Stage: {stage}, Uploading file {file_path} to the session pool.[START]"
                    )
                    files = {"file": (file_path, stream)}

                    await asyncio.sleep(5)
                    response = await self.http_client.post(
                        url=url, files=files
                    )
                    await asyncio.sleep(5)

                    logger.info(f"File upload response: {response}")
                    response.raise_for_status()
                    response_json = response.json()
                    upload_file_output = SessionsRemoteFileMetadata.from_dict(
                        response_json["value"][0]["properties"]
                    )
                    logger.info(
                        f"Stage: {stage}, Uploading file {file} to the session pool.[END]. File metadata: {upload_file_output!s}"
                    )
                    filenames.append(file)

            return SessionsRemoteFileMetadata.from_dict(
                response_json["value"][0]["properties"]
            )
        except Exception as e:
            logger.error(
                f"An unexpected error occurred at stage {stage}: {str(e)}"
            )
            self.status_message.on_step = 1.1
            self.status_message.is_completed = False
            self.status_message.is_error = True
            if stage == "SETUP_CONFIG_FOR_FILE_UPLOAD":
                self.status_message.error_message = (
                    AgentErrors.UPLOAD_FILE_CONFIG_ERROR.name
                )
            elif stage == "GET_FILE_FROM_BLOB_STORAGE":
                self.status_message.error_message = (
                    AgentErrors.AZ_BLOB_READ_ERROR.name
                )
            elif stage == "UPLOAD_FILE_TO_SESSION_POOL":
                self.status_message.error_message = (
                    AgentErrors.SESSION_POOL_FILE_UPLOAD_ERROR.name
                )
            logger.info(
                msg=f"Upload File Status message updated: {self.status_message}"
            )
            raise FunctionExecutionError(
                f"An unexpected error occurred at stage: {stage}, error: {str(e)}"
            ) from e

    @kernel_function(
        description="""Executes the provided Python code.
                     Start and end the code snippet with double quotes to define it as a string.
                     Insert \\n within the string wherever a new line should appear.
                     Add spaces directly after \\n sequences to replicate indentation.
                     Use \" to include double quotes within the code without ending the string.
                     Keep everything in a single line; the \\n sequences will represent line breaks
                     when the string is processed or displayed.
                     """,
        name="execute_code",
    )
    async def execute_code(
        self, code: Annotated[str, "The valid Python code to execute"]
    ) -> str:
        """Executes the provided Python code.
        Args:
            code (str): The valid Python code to execute
        Returns:
            str: The result of the Python code execution in the form of Result, Stdout, and Stderr
        Raises:
            FunctionExecutionError: If the provided code is empty.
        """
        if not code:
            logger.error("The provided code is empty.")
            raise FunctionExecutionError("The provided code is empty")

        try:
            stage = "SETUP_CONFIG_FOR_CODE_EXECUTION"
            logger.info(
                f"Stage: {stage}, Setting up configuration for code execution.[START]"
            )
            if self.settings.sanitize_input:
                logger.info("Sanitizing the input code.")
                code = self._sanitize_input(code)
            auth_token = await self._ensure_auth_token()
            logger.info(f"Executing Python code: {code}")
            self.http_client.headers.update(
                {
                    "Authorization": f"Bearer {auth_token}",
                    "Content-Type": "application/json",
                    USER_AGENT: SESSIONS_USER_AGENT,
                }
            )
            self.settings.python_code = code
            request_body = {
                "properties": self.settings.model_dump(
                    exclude_none=True,
                    exclude={"sanitize_input"},
                    by_alias=True,
                ),
            }
            url = self._build_url_with_version(
                base_url=str(self.pool_management_endpoint),
                endpoint="code/execute/",
                params={"identifier": self.settings.session_id},
            )
            logger.info(f"Execute-Code url: {url}")
            logger.info(
                f"Stage: {stage}, Setting up configuration for code execution.[END]"
            )

            stage = "EXECUTE_PYTHON_CODE"
            logger.info(
                f"Stage: {stage}, Executing Python code in the session pool.[START]"
            )
            response = await self.http_client.post(
                url=url,
                json=request_body,
            )
            response.raise_for_status()
            result = response.json()["properties"]
            if result["status"] == "Success":
                logger.info("Python code executed successfully.")
                try:
                    # save the python code to blob storage
                    upload_code = False
                    blob_storage = SyncAzureContainerManager(
                        account_url=self.account_url,
                        account_key=self.account_key,
                    )
                    code_filename = self.request_id + "_python_code.json"
                    blob_path = f"{self.request_id}/output/{code_filename}"
                    blob_storage.upload_blob(
                        self.output_container, blob_path, code
                    )
                    upload_code = True
                    logger.info(
                        f"Resulting python code '{blob_path}' saved to blob storage."
                    )
                except Exception as e:
                    logger.error(
                        f"Failed to save the python code to blob storage: {str(e)}"
                    )

                self.status_message.on_step = 1.2
                if self.send_status_update:
                    self.status_message.is_error = False
                    self.status_message.is_completed = False
                    self.status_message.output_type = "TEXT"
                    self.status_message.output = (
                        blob_path
                        if upload_code == True
                        else "Python code executed successfully. But failed to save the generated code to blob storage."
                    )
                    send_message_to_service_bus(
                        self.rest_id,
                        self.topic_name,
                        self.status_message,
                        self.namespace,
                        self.status_message_application_properties,
                        self.use_amqp_over_websockets,
                    )
                    logger.info(
                        msg=f"Execute Code Status message updated: {self.status_message}"
                    )
                logger.info(
                    f"Stage: {stage}, Executing Python code in the session pool.[END]"
                )

            logger.info(
                f"Python code execution: \nstatus: {result['status']}, \nresult: {result['result']}, \nstdout: {result['stdout']}, \nstderr: {result['stderr']}"
            )

            return (
                f"Status:\n{result['status']}\n"
                f"Result:\n{result['result']}\n"
                f"Stdout:\n{result['stdout']}\n"
                f"Stderr:\n{result['stderr']}"
            )
        except Exception as e:
            logger.error(
                f"An unexpected error occurred at stage {stage}: {str(e), result['stderr'] if 'result' in locals() else ''}"
            )
            self.status_message.on_step = 1.2
            self.status_message.is_completed = False
            self.status_message.is_error = True
            if stage == "SETUP_CONFIG_FOR_CODE_EXECUTION":
                self.status_message.error_message = (
                    AgentErrors.EXECUTE_CODE_CONFIG_ERROR.name
                )
            elif stage == "EXECUTE_PYTHON_CODE":
                self.status_message.error_message = (
                    AgentErrors.EXECUTE_CODE_ERROR.name
                )
            logger.info(
                msg=f"Execute Code Status message updated: {self.status_message}"
            )
            raise FunctionExecutionError(
                f"Code execution failed in {stage} and error: {str(e), result['stderr'] if 'result' in locals() else ''}"
            ) from e

    @kernel_function(
        name="list_files",
        description="Lists all files in the provided Session ID",
    )
    async def list_files(self) -> list[SessionsRemoteFileMetadata]:
        """List the files in the session pool.
        Returns:
            list[SessionsRemoteFileMetadata]: The metadata for the files in the session pool
        """
        try:
            stage = "SETUP_CONFIG_FOR_LIST_FILES"
            logger.info(
                f"Stage: {stage}, Setting up configuration for listing files.[START]"
            )
            auth_token = await self._ensure_auth_token()
            self.http_client.headers.update(
                {
                    "Authorization": f"Bearer {auth_token}",
                    USER_AGENT: SESSIONS_USER_AGENT,
                }
            )
            url = self._build_url_with_version(
                base_url=str(self.pool_management_endpoint),
                endpoint="files",
                params={"identifier": self.settings.session_id},
            )
            logger.info(f"List-File url: {url}")
            logger.info(
                f"Stage: {stage}, Setting up configuration for listing files.[END]"
            )

            stage = "LIST_FILES_IN_SESSION_POOL"
            logger.info(
                f"Stage: {stage}, Listing files in the session pool.[START]"
            )
            response = await self.http_client.get(
                url=url,
            )
            response.raise_for_status()
            response_json = response.json()
            logger.info(
                f"Stage: {stage}, Listing files in the session pool.[END]"
            )
            logger.info(
                f"Files listed successfully. Number of files: {len(response_json['value'])}"
            )
            return [
                SessionsRemoteFileMetadata.from_dict(entry["properties"])
                for entry in response_json["value"]
            ]
        except Exception as e:
            logger.error(
                f"An unexpected error occurred at stage {stage}: {str(e)}"
            )
            raise FunctionExecutionError(
                f"List files failed with an error: {str(e)}"
            ) from e

    @kernel_function(
        name="download_file",
        description="Downloads a file from the provided Session ID",
    )
    async def download_file(
        self,
        *,
        remote_file_name: Annotated[
            str, "The name of the file to download, relative to /mnt/data"
        ],
        local_file_path: Annotated[
            str | None, "The local file path to save the file to blob storage"
        ] = None,
    ) -> "str":
        """Download a file from the session pool.
        Args:
            remote_file_name: The name of the file to download, relative to `/mnt/data`.
            local_file_path: The path to save the downloaded file to.
        Returns:
            Output file name: The name of the downloaded file.
        """
        try:
            stage = "SETUP_CONFIG_FOR_FILE_DOWNLOAD"
            logger.info(
                f"Stage: {stage}, Setting up configuration for file download.[START]"
            )
            auth_token = await self._ensure_auth_token()
            self.http_client.headers.update(
                {
                    "Authorization": f"Bearer {auth_token}",
                    USER_AGENT: SESSIONS_USER_AGENT,
                }
            )
            url = self._build_url_with_version(
                base_url=str(self.pool_management_endpoint),
                endpoint=f"files/content/{remote_file_name}",
                params={"identifier": self.settings.session_id},
            )
            logger.info(f"Download-File url: {url}")
            logger.info(
                f"Stage: {stage}, Setting up configuration for file download.[END]"
            )

            stage = "DOWNLOAD_FILE_FROM_SESSION_POOL"
            logger.info(
                f"Stage: {stage}, Downloading file {remote_file_name} from the session pool.[START]"
            )
            response = await self.http_client.get(
                url=url,
            )
            response.raise_for_status()
            logger.info(
                f"Stage: {stage}, Downloading file {remote_file_name} from the session pool.[END]"
            )

            if local_file_path is None:
                local_file_path = remote_file_name
            output_filename = f"{os.path.basename(local_file_path)}"
            blob_path = f"{self.request_id}/output/{output_filename}"

            self.output_files.append(blob_path)

            stage = "SAVE_FILE_TO_BLOB_STORAGE"
            logger.info(
                f"Stage: {stage}, Saving file {blob_path} to blob storage.[START]"
            )
            blob_storage = SyncAzureContainerManager(
                account_url=self.account_url,
                account_key=self.account_key,
            )

            if response.status_code == 200:
                blob_storage.upload_blob(
                    self.output_container, blob_path, response.content
                )
                logger.info(
                    f"Stage: {stage}, Saving file {blob_path} to blob storage.[END]"
                )

                if self.send_status_update:
                    self.status_message.on_step = 1.3
                    self.status_message.is_error = False
                    self.status_message.is_completed = False
                    self.status_message.output_type = "FILE"
                    self.status_message.output = ", ".join(self.output_files)
                    send_message_to_service_bus(
                        self.rest_id,
                        self.topic_name,
                        self.status_message,
                        self.namespace,
                        self.status_message_application_properties,
                        self.use_amqp_over_websockets,
                    )
                    logger.info(
                        msg=f"Download File Status message updated: {self.status_message}"
                    )
            return output_filename

        except Exception as e:
            logger.error(
                f"An unexpected error occurred at stage {stage}: {str(e)}"
            )
            self.status_message.on_step = 1.3
            self.status_message.is_completed = False
            self.status_message.is_error = True
            if stage == "SETUP_CONFIG_FOR_FILE_DOWNLOAD":
                self.status_message.error_message = (
                    AgentErrors.SESSION_POOL_FILE_DOWNLOAD_CONFIG_ERROR.name
                )
            elif stage == "DOWNLOAD_FILE_FROM_SESSION_POOL":
                self.status_message.error_message = (
                    AgentErrors.SESSION_POOL_FILE_DOWNLOAD_ERROR.name
                )
            elif stage == "SAVE_FILE_TO_BLOB_STORAGE":
                self.status_message.error_message = (
                    AgentErrors.AZ_BLOB_UPLOAD_ERROR.name
                )
            logger.info(
                msg=f"Download File Status message updated: {self.status_message}"
            )
            raise FunctionExecutionError(
                f"Download file failed with an error: {str(e)}"
            ) from e
        # endregion
