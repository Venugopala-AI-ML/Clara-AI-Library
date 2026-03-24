import os
import uuid

from fastapi import Request
from jwt import DecodeError
from starlette import status
from starlette.middleware.base import BaseHTTPMiddleware

from agents_apis.configs.env_config import OAUTH_CONFIG
from agents_apis.configs.logging_config import logger
from agents_apis.constants.constants import SWAGGER_URLS
from agents_apis.middlewares.token_validator import TokenValidator
from agents_apis.middlewares.utils import (
    log_exception_and_return_response,
)
from agents_apis.utilities.custom_exceptions import (
    UNKNOWN_ERROR_USER_MSG,
    AuthenticationException,
    DataNotFoundException,
)

token_validator = TokenValidator(
    audience=OAUTH_CONFIG["client_id"],
    tenant_id=OAUTH_CONFIG["tenant_id"],
    authority=OAUTH_CONFIG["authority"],
)


class ApplicationMiddleware(BaseHTTPMiddleware):
    def url_ends_with_any_path(self, request_url, paths):
        for path in paths:
            if request_url.endswith(path):
                return True
        return False

    async def dispatch(self, request: Request, call_next):
        environment = os.environ.get("ENVIRONMENT", "local")
        rest_id = request.headers.get("X-Rest-Id", str(uuid.uuid4()))
        request.state.rest_id = rest_id

        if (
            self.url_ends_with_any_path(request.url.path, SWAGGER_URLS)
            or environment == "dev"
        ):
            return await call_next(request)
        else:
            authorization = request.headers.get("Authorization")
            try:
                identity_info = await token_validator.validate_access_token(
                    authorization
                )
                logger.debug(
                    f"API is being access by principal id: '{identity_info.principal_id}'"
                )
                response = await call_next(request)
            except AuthenticationException as e:
                response = log_exception_and_return_response(
                    e.user_msg, e.error_obj, status.HTTP_401_UNAUTHORIZED
                )
            except DataNotFoundException as e:
                response = log_exception_and_return_response(
                    e.user_msg, e.error_obj, status.HTTP_404_NOT_FOUND
                )
            except DecodeError as e:
                response = log_exception_and_return_response(
                    "Unable to decode the token. " + " ".join(e.args), e, status.HTTP_401_UNAUTHORIZED
                )
            except Exception as e:
                response = log_exception_and_return_response(
                    UNKNOWN_ERROR_USER_MSG,
                    e,
                    status.HTTP_500_INTERNAL_SERVER_ERROR,
                )
        return response
