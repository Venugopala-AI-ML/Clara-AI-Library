import inspect
import logging
import re
from collections.abc import Awaitable, Callable
from typing import Any

from httpx import AsyncClient

from agents_apis.code_interpreter.code_interpreter_plugin.code_interpreter_sessions_settings import (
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
    scope,
    version_info,
)
from agents_apis.errors import AgentErrors
from agents_apis.utilities.custom_exceptions import (
    FunctionExecutionError,
    FunctionInitializationError,
)
from agents_apis.web_scraper.code_interpreter_plugin.token_validation import (
    auth_callback_factory,
)
from clara_ai.azure.blob_storage import SyncAzureContainerManager

logger = logging.getLogger(__name__)
SESSIONS_USER_AGENT = f"{HTTP_USER_AGENT}/{version_info} (Language=Python)"
http_client = AsyncClient(timeout=None, verify=False)
settings = SessionsPythonSettings()
auth_callback = auth_callback_factory(scope)


def _default_auth_callback(
    aca_settings: ACASessionsSettings,
) -> Callable[..., Any | Awaitable[Any]]:
    """Generates a default authentication callback using the ACA settings."""
    token = aca_settings.get_sessions_auth_token()

    if token is None:
        raise FunctionInitializationError(
            "Failed to retrieve the client auth token."
        )

    def auth_callback() -> str:
        """Retrieve the client auth token."""
        return token

    return auth_callback


async def _ensure_auth_token() -> str:
    """Ensure the auth token is valid and handle both sync and async callbacks."""
    try:
        if inspect.iscoroutinefunction(auth_callback):
            _auth_string = await auth_callback()
        else:
            _auth_string = auth_callback()
    except Exception as e:
        logger.error(
            f"Failed to retrieve the client auth token with message: {e!s}"
        )
        raise FunctionExecutionError(
            f"Failed to retrieve the client auth token with message: {e!s}"
        ) from e

    return _auth_string


def _sanitize_input(code: str) -> str:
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


def _build_url_with_version(base_url, endpoint, params):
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


async def download_output_from_session_pool(
    request_id,
    rest_id,
    endpoint,
    account_url,
    account_key,
    output_container,
    status_message: StatusMessageData,
    use_amqp_over_websockets,
    send_status_update,
    namespace,
    topic_name,
    status_message_application_properties,
):
    remote_file_name = "scraped_output.txt"
    try:
        stage = "SETUP_CONFIG_DOWNLOAD"
        logger.info(
            f"{stage}- set up configuration for session pool file download [START]"
        )
        auth_token = await _ensure_auth_token()
        http_client.headers.update(
            {
                "Authorization": f"Bearer {auth_token}",
                USER_AGENT: SESSIONS_USER_AGENT,
            }
        )
        url = _build_url_with_version(
            base_url=str(endpoint),
            endpoint=f"files/content/{remote_file_name}",
            params={"identifier": settings.session_id},
        )
        logger.info(
            f"{stage}- set up configuration for session pool file download [END]"
        )

        stage = "DOWNLOAD_FILE_REQUEST"
        logger.info(
            f"{stage} - Download request for session pool file download [START]"
        )
        response = await http_client.get(
            url=url,
        )
        response.raise_for_status()
        logger.info(
            f"{stage} - Download request for session pool file download [END]"
        )

        stage = "UPLOAD_OUTPUT_TO_BLOB_STORAGE"
        logger.info(f"{stage} - uploading output file to blob storage [START]")
        output_filename = "generated_scraped_output.txt"
        blob_path = f"{request_id}/output/{output_filename}"

        # save the file to local path
        # with open(output_filename, "wb") as file:
        #     file.write(response.content)

        blob_storage = SyncAzureContainerManager(
            account_url=account_url,
            account_key=account_key,
        )
        blob_storage.upload_blob(output_container, blob_path, response.content)
        logger.info(f"{stage} - uploading output file to blob storage [END]")
        logger.info(f"output saved to path: {output_filename}")

        status_message.on_step = 2
        if send_status_update:
            status_message.is_completed = True
            status_message.output_type = "FILE"
            status_message.output = f"{blob_path}"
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
            f"An unexpected error occurred at stage {stage}: {str(e)}"
        )
        status_message.on_step = 2
        status_message.is_error = True
        if stage == "SETUP_CONFIG_DOWNLOAD":
            status_message.error_message = (
                AgentErrors.SESSION_POOL_FILE_DOWNLOAD_CONFIG_ERROR.name
            )
        elif stage == "DOWNLOAD_FILE_REQUEST":
            status_message.error_message = (
                AgentErrors.SESSION_POOL_FILE_DOWNLOAD_ERROR.name
            )
        elif stage == "UPLOAD_OUTPUT_TO_BLOB_STORAGE":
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


async def execute_web_scraper_code(
    request_id,
    rest_id,
    logger,
    code,
    endpoint,
    account_url,
    account_key,
    output_container,
    status_message: StatusMessageData,
    send_status_update,
    use_amqp_over_websockets,
    namespace,
    topic_name,
    status_message_application_properties,
):
    logger.info("Web scraping code execution [START]")
    if not code:
        raise FunctionExecutionError("The provided code is empty")

    if settings.sanitize_input:
        code = _sanitize_input(code)
    # logger.info(f"Executing Python code: {code}")

    try:
        stage = "SETUP_CONFIG_FOR_EXECUTE_CODE"
        logger.info(f"{stage}- Set up config for code execution [START]")
        auth_token = await _ensure_auth_token()
        http_client.headers.update(
            {
                "Authorization": f"Bearer {auth_token}",
                "Content-Type": "application/json",
                USER_AGENT: SESSIONS_USER_AGENT,
            }
        )
        settings.python_code = code
        request_body = {
            "properties": settings.model_dump(
                exclude_none=True, exclude={"sanitize_input"}, by_alias=True
            ),
        }
        url = _build_url_with_version(
            base_url=str(endpoint),
            endpoint="code/execute/",
            params={"identifier": settings.session_id},
        )
        logger.info(f"{stage}- Set up config for code execution [END]")

        stage = "REQUEST_CODE_EXECUTION"
        logger.info(f"{stage} - Request Code Execution [START]")
        response = await http_client.post(url=url, json=request_body)
        response.raise_for_status()
        result = response.json()["properties"]

        logger.info(
            f"Python code execution: \nstatus: {result['status']}, \nresult: {result['result']}, \nstdout: {result['stdout']}, \nstderr: {result['stderr']}"
        )

        if result["status"] == "Failure":
            logger.info(
                f"Code execution failed with an error {result['stderr']}"
            )
            status_message.on_step = 1
            status_message.is_error = True

            result_stderr = result["stderr"]
            error_messages = [
                "Scraping disallowed by robots.txt",
                "Failed to retrieve content",
                "Unable to write response text",
            ]
            error_details = next(
                (
                    message
                    for message in error_messages
                    if message in result_stderr
                ),
                result_stderr,
            )
            status_message.error_message = error_details

            if send_status_update:
                send_message_to_service_bus(
                    rest_id,
                    topic_name,
                    status_message,
                    namespace,
                    status_message_application_properties,
                    use_amqp_over_websockets,
                )

        if result["status"] == "Success":
            logger.info("Web scraping code executed successfully.")

            status_message.on_step = 1
            if send_status_update:
                status_message.output_type = "TEXT"
                status_message.output = (
                    "Web scraping code executed successfully."
                )
                send_message_to_service_bus(
                    rest_id,
                    topic_name,
                    status_message,
                    namespace,
                    status_message_application_properties,
                    use_amqp_over_websockets,
                )

            logger.info(f"{stage} - Request Code Execution [END]")
            logger.info("Download output from session pool")

            await download_output_from_session_pool(
                request_id,
                rest_id,
                endpoint,
                account_url,
                account_key,
                output_container,
                status_message,
                use_amqp_over_websockets,
                send_status_update,
                namespace,
                topic_name,
                status_message_application_properties,
            )

    except Exception as e:
        logger.error(
            f"An unexpected error occurred at stage {stage}: {str(e)}"
        )
        status_message.on_step = 1
        status_message.is_error = True
        if stage == "SETUP_CONFIG_FOR_EXECUTE_CODE":
            status_message.error_message = (
                AgentErrors.EXECUTE_CODE_CONFIG_ERROR.name
            )
        elif stage == "REQUEST_CODE_EXECUTION":
            status_message.error_message = AgentErrors.EXECUTE_CODE_ERROR.name
        if send_status_update:
            send_message_to_service_bus(
                rest_id,
                topic_name,
                status_message,
                namespace,
                status_message_application_properties,
                use_amqp_over_websockets,
            )
        raise FunctionExecutionError(
            f"Code execution failed in {stage} and error: {str(e)}"
        ) from e
