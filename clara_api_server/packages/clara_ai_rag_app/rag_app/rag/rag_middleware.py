import logging

from fastapi import Request
from starlette import status
from starlette.middleware.base import (
    BaseHTTPMiddleware,
    RequestResponseEndpoint,
)
from starlette.responses import Response
from starlette.types import ASGIApp

from clara_ai.api_utils.custom_exceptions import (
    UNKNOWN_ERROR_USER_MSG,
    AuthenticationException,
    DataNotFoundException,
)
from clara_ai.api_utils.logging.ray_log_handler import RayLogHandler
from clara_ai.security.token_validator import TokenValidator
from rag_app.configs.env_config import ENVIRONMENT, OAUTH_CONFIG
from rag_app.constants.app_constants import SWAGGER_URLS
from rag_app.utilities.utils import log_exception_and_return_response

_token_validator = TokenValidator(
            audience=OAUTH_CONFIG["client_id"],
            tenant_id=OAUTH_CONFIG["tenant_id"],
            authority=OAUTH_CONFIG["authority"],
        )


class RagApplicationMiddleware(BaseHTTPMiddleware):
    """Middleware for handling exceptions and logging in the RAG API."""

    def __init__(self, app: ASGIApp) -> None:
        """Initialize the RagApplicationMiddleware."""
        super().__init__(app)
        (
            self.handled_logger, 
            self.log_handler
        ) = RayLogHandler.get_handled_logger(
            fallback_name="RagApplicationMiddleware", log_level=logging.INFO
        )

    async def dispatch(
            self, 
            request: Request, 
            call_next: RequestResponseEndpoint
        ) -> Response:
        """Dispatch method for the HealthCheckApplicationMiddleware."""
        self.handled_logger.info(f"Incoming Request on: {request.url.path}")
        if request.url.path in SWAGGER_URLS and ENVIRONMENT in {"dev", "local"}:
            return await call_next(request)
        try:
            # # FIXME: Authentication should not be off in dev environment
            # # For temporary purpose set ENVIROMENT=local in azure dev environment
            if ENVIRONMENT not in {"dev", "local"}:
                self.handled_logger.info("Validating access token")
                authorization = request.headers.get("Authorization")
                identity_info = await _token_validator.validate_access_token(authorization)
                self.handled_logger.debug(f"API is being access by principal id: '{identity_info.principal_id}'")
            else:
                self.handled_logger.info("Skipping token validation in dev/local environment")
            response = await call_next(request)
        except AuthenticationException as e:
            response = log_exception_and_return_response(
                self.handled_logger,
                e.user_msg,
                e.error_obj, 
                status.HTTP_401_UNAUTHORIZED
            )
        except DataNotFoundException as e:
            response = log_exception_and_return_response(
                self.handled_logger,
                e.user_msg, 
                e.error_obj, 
                status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            response = log_exception_and_return_response(
                self.handled_logger,
                UNKNOWN_ERROR_USER_MSG,
                e,
                status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        return response
