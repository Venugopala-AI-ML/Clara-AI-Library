import asyncio
import base64
import hashlib
import json
import os

# import string
import time
from datetime import datetime, timedelta
from time import perf_counter

from fastapi import Request
from starlette import status
from starlette.responses import JSONResponse, Response

from clara_ai.api_utils.logging.app_logging import LoggerType
from clara_ai.api_utils.logging.ray_log_handler import RayLogHandler
from clara_ai.azure.blob_storage import (
    AsyncAzureContainerManager,
)
from rag_app.rag.models.image_to_blob_dto import UploadImageDTO
from rag_app.rag.models.request_dto import (
    AzureBlobStorageConfig,
)

# from clara_ai.azure.blob_storage import (
#     AsyncAzureContainerManager,
#     AzureContainerManager,
# )
from rag_app.utilities.response_wrapper import ResponseDTO

logger, log_handler = RayLogHandler.get_handled_logger(fallback_name=__name__)


def save_to_json(output, json_file):
    # Convert the output dictionary to a JSON string
    json_output = json.dumps(output, indent=2)

    # Save the JSON string to a file
    with open(json_file, "w") as f:
        f.write(json_output)


def decode_custom(item):
    return base64.b64decode(item).decode("utf-8")


def is_allowed_extension(filename, allowed_extensions):
    _, file_extension = os.path.splitext(filename)
    return file_extension.lower() in allowed_extensions


def calculate_delay_deterministic(base, factor, jitter, count):
    """Calculate the delay with deterministic jitter."""
    calculated_delay = base * (
        jitter * (count % 10)
    )  # You can adjust the modulus value
    time_delay = factor * (calculated_delay / 4)
    return time_delay


class RetryWithExponentialBackoff:
    def __init__(self):
        self.initial_delay: float = 1
        self.exponential_base: float = 2
        self.jitter: bool = True
        self.max_retries: int = 15
        # self.errors: tuple = (openai.error.RateLimitError,)

    def __call__(self, func):
        def wrapper(*args, **kwargs):
            # Initialize variables
            self.num_retries = 0
            delay = self.initial_delay

            # Loop until a successful response or max_retries is hit or an exception is raised
            while True:
                try:
                    res = func(*args, **kwargs)
                    return res
                # Retry on specified errors
                except Exception:
                    # Increment retries
                    self.num_retries += 1
                    # print(f"Attempt {num_retries} failed: {e}")
                    # Check if max retries has been reached
                    if self.num_retries > self.max_retries:
                        raise Exception(
                            f"Maximum number of retries ({self.max_retries}) exceeded."
                        )
                    # Increment the delay
                    delay = calculate_delay_deterministic(
                        delay,
                        self.exponential_base,
                        self.jitter,
                        self.num_retries,
                    )
                    print(f"Retrying in {delay:.2f} seconds...")
                    # Sleep for the delay
                    time.sleep(delay)

        return wrapper


class RetryFormRecognizer:
    def __init__(self):

        self.max_retries: int = 50
        self.delay_seconds: int = 1

    def __call__(self, func):
        def wrapper(*args, **kwargs):
            retries = 0
            error = None
            while retries < self.max_retries:
                try:
                    result = func(*args, **kwargs)
                    return result
                except Exception as e:
                    error = "error occurred"
                    logger.error(error, exc_info=e)
                    retries += 1
                    print(
                        f"Retry {retries}/{self.max_retries} after {self.delay_seconds} seconds..."
                    )
                    time.sleep(self.delay_seconds)
            raise RuntimeError(
                f"{error} | Max retries ({self.max_retries}) exceeded. Unable to complete the operation."
            )

        return wrapper


def create_id(text):
    # Create a hash object
    hash_object = hashlib.sha256()
    # Convert the text to bytes and update the hash object
    hash_object.update(text.encode("utf-8"))
    # Get the hexadecimal representation of the hash value
    hash_value = hash_object.hexdigest()

    return hash_value


def get_fully_qualified_classname(obj: object) -> str:
    return f"{obj.__class__.__module__}.{obj.__class__.__name__}"


def flatted_dataframe(df, column_name):
    # Group by 'uuid' and aggregate the 'time_created' column into a list
    temp_column = list(filter(lambda x: x != "Created_at", column_name))
    grouped_df = (
        df.groupby(temp_column)["Created_at"].apply(list).reset_index()
    )

    # Explode the list of time values into separate rows
    exploded_df = grouped_df.explode("Created_at")
    temp_column.append("Created_at")
    # Rename the columns for clarity
    exploded_df.columns = temp_column
    return exploded_df.sort_values(by=["Conversation Id", "Created_at"])


def handle_image_result(result_data, session_id):
    image_format = result_data.get("format")
    base64_data = result_data.get("base64_data")

    # Decode the Base64 string
    image_data = base64.b64decode(base64_data)

    # Define the file path and name
    file_path = f"{session_id}.{image_format}"
    # Change the file extension if necessary

    # Write the binary data to a file
    with open(file_path, "wb") as file:
        file.write(image_data)

    print(f"Image saved as {file_path}")

    return file_path


def is_image_file(filename):
    # Define a tuple of common image file extensions
    image_extensions = (
        ".jpg",
        ".jpeg",
        ".png",
        ".gif",
        ".bmp",
        ".tiff",
        ".svg",
        ".webp",
    )

    # Check if the filename ends with any of these extensions
    return filename.lower().endswith(image_extensions)


def convert_file_to_base64(file_obj):
    import base64

    # If it's a BytesIO object, extract the underlying bytes:
    if hasattr(file_obj, "getvalue"):
        file_bytes = file_obj.getvalue()
    else:
        file_bytes = file_obj

    # Encode the bytes to base64
    return base64.b64encode(file_bytes).decode("utf-8")


def subtract_days_from_current_date(days_to_subtract):
    # Get the current date
    current_date = datetime.now()
    # Subtract the days
    new_date = current_date - timedelta(days=days_to_subtract)
    # Format the new date as a string in the format 'YYYY-MM-DD'
    new_date_str = new_date.strftime("%Y-%m-%d")
    return new_date_str


def get_request_headers(
    request: Request,
    header_keys=["Authorization", "X-Access-Token", "X-Rest-Id", "requestId"],
):
    headers = {}
    for key in header_keys:
        headers[key] = request.headers.get(key, "")

    return headers


def log_exception_and_return_response(
    logger: LoggerType,
    user_msg: str,
    error_obj: Exception,
    status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR,
) -> Response:
    """Log an exception and returns a JSON response with the specified status code.

    Args:
        logger (LoggerType): The logger instance used to log the error.
        user_msg (str): A user-friendly error message to include in the response.
        error_obj (Exception): The exception object to log.
        status_code (int, optional): The HTTP status code for the response. Defaults to 500.

    Returns:
        Response: A JSON response containing the error details.

    """
    logger.error(
        f"{user_msg} | {type(error_obj)}: {str(error_obj)}", exc_info=error_obj
    )

    return JSONResponse(
        status_code=status_code,
        content=vars(ResponseDTO(success=False, message=user_msg)),
    )


async def async_upload_image_files(
    blob_config: AzureBlobStorageConfig,
    files: list[UploadImageDTO],
):
    container_manager = AsyncAzureContainerManager(
        account_url=blob_config.endpoint
    )
    await container_manager.create_container_if_not_exists(
        container_name=blob_config.image_blob_container
    )
    t1 = perf_counter()
    cors = []
    for file in files:

        blob_name = file.filename + "/" + file.unique_id + ".png"
        cors.append(
            container_manager.upload_image_to_blob(
                image_bytes=base64.b64decode(file.data),
                file_name=file.filename,
                container_name=blob_config.image_blob_container,
                blob_name=blob_name,
                connection_timeout=14400,
            )
        )
    await asyncio.gather(*cors)
    logger.info(f"Time taken to upload file in blob: {perf_counter() - t1}s")


async def get_blob_url(
    blob_config: AzureBlobStorageConfig, blob_name: str
) -> str:
    container_manager = AsyncAzureContainerManager(
        account_url=blob_config.endpoint
    )
    await container_manager.create_container_if_not_exists(
        container_name=blob_config.image_blob_container
    )
    t1 = perf_counter()
    blob_client = container_manager.blob_service_client.get_blob_client(
        blob_config.image_blob_container, blob_name
    )

    b_url = blob_client.url
    logger.info(f"Time taken to get the blob url: {perf_counter() - t1}s")
    return b_url
