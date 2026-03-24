import traceback
from typing import Any

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from starlette import status
from starlette.responses import JSONResponse, Response

from clara_ai.api_utils.logging import LoggerType
from clara_ai.api_utils.response_wrapper import ResponseDTO


def _get_fqcn(obj: object) -> str:
    "Returns fully qualified class name of object."
    return f"{obj.__class__.__module__}.{obj.__class__.__name__}"

def _get_trace(exc: Exception):
    """
    This is to get the error trace to log into db if required in future.
    """
    traceback_header = "Traceback (most recent call last): \n"
    get_trace = lambda e: ''.join(traceback.format_tb(e.__traceback__))
    if hasattr(exc, "error_obj"):
        return f"{traceback_header}{get_trace(exc.error_obj)}\nDuring handling of the above exception, another exception occurred:\n\n{traceback_header}{get_trace(exc)}"
    else:
        return f"{traceback_header}{get_trace(exc)}"
    

def log_exception_and_return_response(
    logger: LoggerType,
    user_msg: str,
    error_obj: Exception | None,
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

    if error_obj:
        logger.error(
            f"{user_msg} | {_get_fqcn(error_obj)}: {str(error_obj)}", exc_info=error_obj
        )
    else:
        logger.error(user_msg, exc_info=True)

    return JSONResponse(
        status_code=status_code,
        content=vars(ResponseDTO(success=False, message=user_msg)),
    )


def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    return JSONResponse(
        content=vars(
            ResponseDTO(
                data=exc.errors(),
                message="Payload validation error",
                success=False,
            )
        ),
        status_code=status.HTTP_400_BAD_REQUEST,
    )

def set_validation_error_openapi_schema(openapi_schema: dict[str, Any]) -> dict[str, Any]:
    """
    Modifies the given OpenAPI schema to update the validation error response.

    This function performs two main actions:
    1. Sets or updates the "HTTPValidationError" schema under the "components/schemas" section of the OpenAPI schema, defining its structure with "data", "message", and "success" properties.
    2. Iterates through all API paths and methods, replacing any response with status code "422" (Unprocessable Entity) with "400" (Bad Request).

    Should be called after the `validation_exception_handler` has been added to the app.

    Args:
        openapi_schema (dict[str, Any]): The OpenAPI schema dictionary to modify.

    Returns:
        dict[str, Any]: The modified OpenAPI schema with updated validation error schema and response codes.
    """
    openapi_schema["components"]["schemas"]["HTTPValidationError"] = {
        "title": "HTTPValidationError",
        "type": "object",
        "properties": {
            "data": {
                "type": "array",
                     "items": {"$ref": "#/components/schemas/ValidationError"}
                     },
            "message": {"type": "string"},
            "success": {"type": "boolean"}
        },
    }
    for _, methods in openapi_schema["paths"].items():
        for _, details in methods.items():
            if "responses" in details and "422" in details["responses"]:
                details["responses"]["400"] = details["responses"].pop("422")
    return openapi_schema
