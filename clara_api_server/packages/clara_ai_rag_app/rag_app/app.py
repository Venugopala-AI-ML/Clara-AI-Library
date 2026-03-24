"""The rag_app.app module defines the main FastAPI application for the RAG (Retrieval-Augmented Generation) service.

It imports and mounts two FastAPI sub-applications:
1. `rag_fastapi_app`: Handles RAG-related endpoints, mounted at the `API_SERVICE_URL`.
2. `health_fastapi_app`: Provides health check endpoints, mounted at the `STATUS_SERVICE_URL`.

Attributes:
    complete_rag_fastapi_app (FastAPI): The main FastAPI application that combines the RAG and health check sub-applications.

"""
from contextlib import asynccontextmanager

from beartype.typing import AsyncGenerator

# from clara_ai.api_utils.log_exception_and_return_response import set_validation_error_openapi_schema
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.routing import APIRoute

from clara_ai.api_utils.health_check_app.health_controller import (
    health_fastapi_app,
)
from clara_ai.api_utils.logging import get_named_logger
from rag_app.configs.env_config import app_config
from rag_app.rag.rag_controller import rag_fastapi_app
from rag_app.rag.ready_barrier import RAG_APP_READY_BARRIER


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Event handler for application startup. Sets the event to indicate that the application has started.

    This function is called when the FastAPI application starts up.
    It sets the `fast_api_startup_event` to indicate that the application is ready.

    """
    import logging
    logger, handler = get_named_logger(
        "rag_app_api_lifespan", 
        log_level=logging.INFO
    )
    logger.info("Starting lifespan context manager")
    try:
        logger.info("Waiting at ready barrier (waiter # 4)")
        await RAG_APP_READY_BARRIER  # 4
        yield
    except Exception as e:
        logger.error("Exception during lifespan startup:", exc_info=e)
        raise


def build_complete_rag_fastapi_app() -> FastAPI:
    """Build the complete FastAPI application by mounting the RAG and health check sub-applications.

    Returns:
        FastAPI: The main FastAPI application that combines the RAG and health check sub-applications.

    """
    import logging
    logger, handler = get_named_logger(
        "rag_app_api_service", 
        log_level=logging.INFO
    )
    logger.info("Creating RAG FastAPI app")
    complete_rag_fastapi_app = FastAPI(
        docs_url=None, 
        redoc_url=None, 
        lifespan=lifespan
    )
    logger.info("Mounting RAG FastAPI app")
    complete_rag_fastapi_app.mount(
        app_config.API_SERVICE_URL, 
        rag_fastapi_app
    )
    complete_rag_fastapi_app.mount(
        app_config.STATUS_SERVICE_URL, 
        health_fastapi_app
    )

    logger.info("Adding functionality to list all routes")
    
    # # FIXME: After adding this in rag app, swagger is not loading
    # complete_rag_fastapi_app.openapi_schema = set_validation_error_openapi_schema(complete_rag_fastapi_app.openapi())

    @complete_rag_fastapi_app.get("/")
    def list_routes() -> HTMLResponse:
        """List all available routes in the FastAPI application.
        
        Returns:
            JSONResponse: A JSON response containing the list of routes.
        
        """
        routes = []
        route: APIRoute
        for route in complete_rag_fastapi_app.routes:
            route_path: str = route.path
            skip_this = False
            for prefix in ["/docs", "/openapi.json", "/redoc"]:
                if route_path.startswith(prefix):
                    skip_this = True
                    break
            if route_path == "/":
                skip_this = True
            if skip_this:
                continue
            routes.append(f'<li><a href="{route.path}">{route.path}</a></li>')
        html_list_content = "\n".join(routes)
        html_content = f"""<html>
            <head>
                <title>Available Routes</title>
            </head>
            <body>
                <h1>Available Routes</h1>
                <ul>
                    {html_list_content}
                </ul>
            </body>
        </html>
        """
        return HTMLResponse(content=html_content, status_code=200)
    logger.info("returning complete RAG FastAPI app")
    return complete_rag_fastapi_app

