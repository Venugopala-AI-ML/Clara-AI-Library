# from clara_ai.api_utils.logging.app_logging import (
#     CustomRichHandler,
#     configure_handler,
# )


import asyncio
import logging

from aiologic import Barrier
from aiomisc.log import basic_config
from aiomisc.service.uvicorn import UvicornApplication, UvicornService
from beartype.typing import Any, Optional, Union
from fastapi import FastAPI
from uvicorn import Config, Server

from clara_ai.api_utils.cli_utils.click_validators import ip_type
from clara_ai.api_utils.logging import get_named_logger


class RagAppApiService(UvicornService):
    """Service to run the Ray Serve application."""

    __required__ = frozenset({"app", "port", "host", "log_level"})

    def __init__(
            self,
            ready_barrier: Barrier,
            host: str = 'localhost', 
            port: int = 5000,
            log_level: int = logging.INFO,
        ) -> None:
        """Initialize the service."""
        basic_config(level=log_level, log_format="rich_tb", buffered=False)
        (self.logger, self.logger_handler) = get_named_logger(
            logger_name="rag_app_api_service",
            log_level=logging.INFO,
        )
        self.logger.info("Running Super Constructor")
        super().__init__(
            app="rag_app.app:build_complete_rag_fastapi_app",
            host=host,
            port=port,
            log_level=log_level,
            factory=True
        )
        self._ready_barrier = ready_barrier
        if isinstance(self.log_level, str):
            log_level = self.log_level.lower()
        else:
            log_level = self.log_level
        self.logger.info(
            f"Setting log level to {log_level} for {self.__class__.__name__}"
        )
        
        self.app: Union[str, FastAPI]
        self.port: int
        self.host: ip_type
        self.log_level: Union[int, str]
        # self.num_workers: Optional[int] = None
        self.server: Optional[Server] = None
        self.serve_task: Optional[asyncio.Task] = None
        self.factory: bool

    async def create_application(self) -> Union[UvicornApplication, str]:
        """Create the application."""
        return self.app

    async def start(self) -> Any:
        """Start the service."""
        from uvicorn.config import LOGGING_CONFIG

        app = await self.create_application()

        logging_config = LOGGING_CONFIG

        config = Config(
            app=app,
            host=self.host,
            port=self.port,
            uds=self.uds,
            fd=self.fd,
            http=self.http,
            ws=self.ws,
            ws_max_size=self.ws_max_size,
            ws_ping_interval=self.ws_ping_interval,
            ws_ping_timeout=self.ws_ping_timeout,
            ws_per_message_deflate=self.ws_per_message_deflate,
            lifespan=self.lifespan,
            access_log=self.access_log,
            interface=self.interface,
            proxy_headers=self.proxy_headers,
            server_header=self.server_header,
            date_header=self.date_header,
            forwarded_allow_ips=self.forwarded_allow_ips,
            root_path=self.root_path,
            limit_concurrency=self.limit_concurrency,
            limit_max_requests=self.limit_max_requests,
            backlog=self.backlog,
            timeout_keep_alive=self.timeout_keep_alive,
            timeout_notify=self.timeout_notify,
            timeout_graceful_shutdown=self.timeout_graceful_shutdown,
            callback_notify=self.callback_notify,
            ssl_keyfile=self.ssl_keyfile,
            ssl_certfile=self.ssl_certfile,
            ssl_keyfile_password=self.ssl_keyfile_password,
            ssl_version=self.ssl_version,
            ssl_cert_reqs=self.ssl_cert_reqs,
            ssl_ca_certs=self.ssl_ca_certs,
            ssl_ciphers=self.ssl_ciphers,
            headers=self.headers,
            factory=self.factory,
            h11_max_incomplete_event_size=self.h11_max_incomplete_event_size,
            # log_config=None,
            use_colors=True,
            # workers=self.num_workers
        )
        if not self.sock:
            self.sock = config.bind_socket()
        self.server: Server = Server(config)
        loop = asyncio.get_event_loop()
        self.serve_task = loop.create_task(
            self.server.serve(sockets=[self.sock]),
        )

        self.start_event.set()
        self.logger.info("Waiting at ready barrier (waiter # 2)")
        await self._ready_barrier  # 2
