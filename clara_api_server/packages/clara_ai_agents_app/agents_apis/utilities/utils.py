import datetime
import json
import logging
import os
import time

from agents_apis.common_dto import (
    BlobConfig,
    ContentExtractionDTO,
    DocIntelligenceConfig,
    DocumentIntelligenceConfig,
    ServiceBusConfig,
    BusTransportType,
)
from agents_apis.communication.azure_service_bus_async import (
    get_messages_from_service_bus,
)
from agents_apis.configs.env_config import (
    RAG_AGENTS_INTEGRATION_SUBSCRIPTION,
    RAG_AGENTS_INTEGRATION_TOPIC,
    RAG_CONTENT_EXTRACTION_URL,
)
import aiohttp
from dateutil import parser
from fastapi import HTTPException
from pypdf.generic._base import IndirectObject
import requests
from starlette import status
from starlette.responses import JSONResponse, Response

from agents_apis.constants.constants import (
    FILE_TYPE_PDF,
    FILE_UNSUPPORTED_ERROR,
    FORMRECOGNIZER_MODEL,
    OPENAI_MAX_WAIT_TIME,
)
from agents_apis.utilities.response_wrapper import ResponseDTO


def get_markdown_table(
    headers: list[str | int], values: list[list[str | int]]
) -> str:
    """
    Returns table in markdown format. E.g.:

    | Header 1 | Header 2 | Header 3 |
    |----------|----------|----------|
    | Row 1, Col 1 | Row 1, Col 2 | Row 1, Col 3 |
    | Row 2, Col 1 | Row 2, Col 2 | Row 2, Col 3 |
    | Row 3, Col 1 | Row 3, Col 2 | Row 3, Col 3 |

    :param headers: column headers
    :param values: column values in 2 D array format e.g.
    [["Row1, Col1", "Row1, Col2", "Row1, Col3"],
    ["Row2, Col1", "Row2, Col2", "Row2, Col3"],
    ["Row3, Col1", "Row3, Col2", "Row3, Col3"]]
    """
    # # Converting each value to str
    _headers = [str(h) for h in headers]
    _values = [[str(v) for v in r] for r in values]
    header_str = "| " + " | ".join(_headers) + " |\n"
    separater = "| " + " | ".join(["----------"] * len(headers)) + " |\n"
    body_str = "\n".join(["| " + " | ".join(r) + " |" for r in _values])

    return header_str + separater + body_str


def find_closest_time(unprocessableEntityError, logger: logging.Logger) -> int:
    """
    Finds the closest retry time from the error details of an unprocessable entity error.
    Args:
        unprocessableEntityError (Exception): The exception object containing the error details.
    Returns:
        int: The closest retry time in seconds if it is less than or equal to the maximum wait time.
            Returns the maximum wait time if the closest retry time exceeds the maximum wait time.
    """
    max_wait_time = OPENAI_MAX_WAIT_TIME
    try:
        error_details = json.loads(
            unprocessableEntityError.response.content.decode("utf-8")
        )
        filtered_time_list = [
            obj["retryAfter"]
            for obj in error_details["debugInfo"]["allBackends"]
            if obj["deployment"]
            == error_details["debugInfo"]["requestedDeployment"]
        ]

        # Get the current time in UTC
        current_time = datetime.datetime.now(datetime.timezone.utc)

        # Initialize variables to store the minimum difference and the closest time
        wait_times = []

        # Iterate through the list of times
        for time_str in filtered_time_list:
            # Parse the time string to a datetime object
            parsed_time = parser.isoparse(time_str)
            utc_time = (
                parsed_time.astimezone(datetime.timezone.utc)
                if parsed_time.tzinfo
                else parsed_time.replace(tzinfo=datetime.timezone.utc)
            )

            # Calculate the absolute difference between the current time and the parsed time
            time_diff = abs(current_time - utc_time)
            if time_diff:
                wait_times.append(time_diff.seconds)

        return min([*wait_times, max_wait_time])
    except Exception as e:
        logger.error(
            f"Exception occured in find_closest_time | {type(e)}: {str(e)}",
            exc_info=True,
        )
        return max_wait_time


def get_annotation_id(annot: IndirectObject):
    return int(
        repr(annot)
        .replace("IndirectObject", "")
        .replace("(", "")
        .replace(")", "")
        .replace(", ", "")
    )


def format_date(pdf_date_str: str, logger: logging.Logger) -> str:
    """
    Input date format should be %Y%m%d%H%M%S
    """
    if not pdf_date_str:
        return "N/A"
    try:
        return datetime.datetime.strptime(
            pdf_date_str.split("+")[0].split("-")[0], "D:%Y%m%d%H%M%S"
        ).strftime("%Y-%m-%d %H:%M:%S")
    except Exception as e:
        logger.error(f"Parsing date failed: {type(e)}: {str(e)}")
        return "N/A"


def log_exception_and_return_response(
    logger: logging.Logger,
    user_msg: str,
    error_obj: Exception | None,
    status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR,
) -> Response:
    """
    Logs an exception and returns a JSON response with the specified status code.
    Args:
        user_msg (str): The user-friendly message to be included in the response.
        error_obj (Exception | None): The exception object to be logged. Can be None.
        status_code (int, optional): The HTTP status code for the response. Defaults to 500.
    Returns:
        Response: A JSON response containing the user message and success status.
    """
    logger.error(
        f"{user_msg} | {type(error_obj)}: {str(error_obj)}", exc_info=True
    )

    return JSONResponse(
        status_code=status_code,
        content=vars(ResponseDTO(success=False, message=user_msg)),
    )


async def async_get_json_http_response(url, **kwargs):
    """
    Fetches a JSON response from the given URL asynchronously.

    Args:
        url (str): The URL to send the GET request to.
        **kwargs: Additional keyword arguments to pass to the `session.get` method.

    Returns:
        dict: The JSON response parsed into a dictionary.

    Raises:
        ValueError: If the response cannot be parsed as JSON, includes the response status and text.
    """
    async with aiohttp.ClientSession(trust_env=True) as session:
        async with session.get(url, **kwargs) as response:
            res_status = response.status
            res_text = await response.text()
    try:
        return json.loads(res_text)
    except Exception as e:
        raise ValueError(
            f"{type(e)}: {str(e)} | Response status: {res_status} | Response: {res_text}"
        )


def get_file_name_and_extension(full_filename: str):
    """
    Splits the given full filename into the filename without extension and the file extension.

    Args:
        full_filename (str): The full path or name of the file.

    Returns:
        tuple: A tuple containing the filename without the extension and the file extension in lowercase.
    """
    filename_wo_ext, file_extension = os.path.splitext(full_filename)
    file_extension = file_extension.lower()
    return filename_wo_ext, file_extension


def check_for_input_file_type(request):
    """
    Validates the file type of the source blob specified in the request.

    This function checks if the file specified in the `source_blob_path`
    attribute of the `request.blob_config` ends with a `.pdf` extension.
    If the file is not a PDF, an HTTPException with status code 400 is raised.

    Args:
        request: An object containing the `blob_config` attribute, which
                 includes the `source_blob_path` of the file to be validated.

    Raises:
        HTTPException: If the file does not have a `.pdf` extension, an
                       exception is raised with a 400 status code and an
                       appropriate error message.
    """
    source_file_name = request.blob_config.source_blob_path
    source_file_name = source_file_name.strip()
    if not source_file_name.endswith(FILE_TYPE_PDF):
        raise HTTPException(
            status_code=400,
            detail=FILE_UNSUPPORTED_ERROR.replace(
                "%s", ",".join([FILE_TYPE_PDF])
            ),
        )


def send_content_extraction_request(
    dto: ContentExtractionDTO, auth_token: str
):
    url = RAG_CONTENT_EXTRACTION_URL
    headers = {"Content-Type": "application/json", "Authorization": auth_token}
    from dataclasses import asdict
    import time

    request_json = asdict(dto)
    response = requests.post(
        url, headers=headers, json=request_json, verify=False
    )
    return response.json()


def extract_content_and_get_output_filename(
    blob_config: BlobConfig,
    document_intelligence_config: DocumentIntelligenceConfig,
    service_bus_config: ServiceBusConfig,
    auth_token: str,
    send_status_update: bool,
):
    """
    Extracts content from a document using provided configurations, sends a content extraction request,
    and polls a service bus for completion status. Returns the output filename if the extraction is successful.
    Args:
        blob_config: Configuration for the blob storage containing the document.
        document_intelligence_config: Configuration for the document intelligence service.
        service_bus_config (ServiceBusConfig): Configuration for the Azure Service Bus.
        auth_token: Authentication token for API requests.
        send_status_update: Callback or flag to send status updates during processing.
    Returns:
        str or None: The output filename if the blob was generated successfully, otherwise None.
    """
    if RAG_CONTENT_EXTRACTION_URL == "":
        raise ValueError("RAG_CONTENT_EXTRACTION_URL is not set")
    service_bus_config = ServiceBusConfig(
        service_bus_config.fully_qualified_namespace,
        RAG_AGENTS_INTEGRATION_TOPIC,
        service_bus_config.transport_type,
    )
    response = send_content_extraction_request(
        ContentExtractionDTO(
            blob_config=blob_config,
            document_intelligence_config=DocIntelligenceConfig(
                document_intelligence_config.endpoint,
                document_intelligence_config.api_key,
                FORMRECOGNIZER_MODEL,
            ),
            service_bus_config=service_bus_config,
            send_status_update=send_status_update,
        ),
        auth_token,
    )
    rag_call_rest_id = response["data"].split("/")[0]
    time.sleep(5)
    rag_output_doc_intel_file = response["data"]
    blob_generated = False
    use_amqp_over_websockets = (
        service_bus_config.transport_type == BusTransportType.WEBSOCKET
    )
    for _ in range(3):
        messages = get_messages_from_service_bus(
            RAG_AGENTS_INTEGRATION_TOPIC,
            RAG_AGENTS_INTEGRATION_SUBSCRIPTION,
            service_bus_config.fully_qualified_namespace,
            10,
            rag_call_rest_id,
            use_amqp_over_websockets,
        )
        for message in messages:
            if message.get("is_completed"):
                blob_generated = True
                break
        if blob_generated:
            break
        time.sleep(5)
    return rag_output_doc_intel_file if blob_generated else None
