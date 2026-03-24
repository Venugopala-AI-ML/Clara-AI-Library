import uuid
from logging import Logger, LoggerAdapter

from doc_analyzer_apis.configs.env_config import ENVIRONMENT, OAUTH_CONFIG
from doc_analyzer_apis.constants.app_constants import SWAGGER_URLS
from doc_analyzer_apis.utilities.logging_wrapper import get_doc_analyzer_logger
from doc_analyzer_apis.utilities.response_wrapper import ResponseDTO
from fastapi import Request
from starlette import status
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse, Response

from clara_ai.api_utils.custom_exceptions import (
    UNKNOWN_ERROR_USER_MSG,
    AuthenticationException,
    DataNotFoundException,
    InvalidRequestException,
)
from clara_ai.security.token_validator import TokenValidator

_token_validator = TokenValidator(
    audience=OAUTH_CONFIG["client_id"],
    tenant_id=OAUTH_CONFIG["tenant_id"],
    authority=OAUTH_CONFIG["authority"],
)


def _log_exception_and_return_response(
    logger: Logger | LoggerAdapter,
    user_msg: str,
    error_obj: Exception,
    status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR,
) -> Response:

    logger.error(
        f"{user_msg} | {type(error_obj)}: {str(error_obj)}", exc_info=error_obj
    )

    return JSONResponse(
        status_code=status_code,
        content=vars(ResponseDTO(success=False, message=user_msg)),
    )


class ApplicationMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        rest_id = request.headers.get("X-Rest-Id", str(uuid.uuid4()))
        request.state.rest_id = rest_id
        logger = get_doc_analyzer_logger({"rest-id": rest_id})
        logger.info(
            f"[{request.client.host}:{request.client.port}][{request.method}] {request.url.path}"
        )
        if (
            request.url.path in SWAGGER_URLS and ENVIRONMENT in ("local", "dev")
        ) or request.url.path == "/health-check":
            return await call_next(request)
        try:
            if ENVIRONMENT != "local":
                authorization = request.headers.get("Authorization")
                identity_info = await _token_validator.validate_access_token(authorization)
                logger.debug(f"API is being access by principal id: '{identity_info.principal_id}'")
            response = await call_next(request)
        except InvalidRequestException as e:
            response = _log_exception_and_return_response(
                logger, e.user_msg, e.error_obj, status.HTTP_404_NOT_FOUND
            )
        except AuthenticationException as e:
            response = _log_exception_and_return_response(
                logger, e.user_msg, e.error_obj, status.HTTP_401_UNAUTHORIZED
            )
        except DataNotFoundException as e:
            response = _log_exception_and_return_response(
                logger, e.user_msg, e.error_obj, status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            response = _log_exception_and_return_response(
                logger,
                UNKNOWN_ERROR_USER_MSG,
                e,
                status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        response.headers["X-Rest-Id"] = rest_id
        return response
