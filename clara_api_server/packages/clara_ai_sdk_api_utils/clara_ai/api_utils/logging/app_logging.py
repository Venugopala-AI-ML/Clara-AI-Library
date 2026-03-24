"""Provide utility functions for configuring and retrieving loggers with optional Azure integration.

This module provides utility functions for configuring and retrieving loggers with support for both
standard and rich logging formats. It also includes optional integration with Azure Application Insights
for logging in non-local environments.
Classes:
    None
Functions:
    logger_exists(logger_name: str) -> bool:
        Check if a logger with the given name exists.
    _assemble_logger()
        Assembles and configures a logger with either a standard or rich console handler.
    get_logger()
        Get a logger with the specified name and configuration.
Constants:
    LoggerType: A type alias for Union[Logger, LoggerAdapter].
Usage:
    - Use `get_logger` to retrieve a configured logger instance.
    - Use `logger_exists` to check if a logger with a specific name already exists.
    - `_assemble_logger` is an internal utility function for assembling logger instances.
Dependencies:
    - Python's built-in `logging` module.
    - `azure.monitor.opentelemetry.exporter` for Azure Application Insights integration.
    - `opentelemetry` for OpenTelemetry logging support.
    - `rich.logging.RichHandler` for rich logging format (optional).
    - `beartype.typing` for type annotations.
"""

import logging
import os
from logging import Logger, LoggerAdapter

from azure.monitor.opentelemetry.exporter import AzureMonitorLogExporter
from beartype.typing import Any, Optional, Union
from opentelemetry._logs import (
    get_logger_provider,
    set_logger_provider,
)
from opentelemetry.sdk._logs import (
    LoggerProvider,
    LoggingHandler,
)
from opentelemetry.sdk._logs.export import BatchLogRecordProcessor
from rich.console import Console
from rich.logging import RichHandler

__all__ = [
    "LoggerType",
    "get_logger",
]


LoggerType = Union[Logger, LoggerAdapter]
_telemetry_initialized = False


def initialize_telemetry(app_insights_conn_str: str) -> None:
    logger_provider = LoggerProvider()
    set_logger_provider(logger_provider)
    exporter = AzureMonitorLogExporter.from_connection_string(
        app_insights_conn_str
    )
    get_logger_provider().add_log_record_processor(
        BatchLogRecordProcessor(exporter, schedule_delay_millis=60000)
    )
    _telemetry_initialized = True


def logger_exists(logger_name: str) -> bool:
    """Check if a logger with the given name exists.

    Args:
        logger_name (str): The name of the logger to check.

    Returns:
        bool: True if a logger with the given name exists, False otherwise.

    """
    return logger_name in logging.Logger.manager.loggerDict


def create_appropriate_console(use_stringio: bool) -> Console:
    if use_stringio:
        from io import StringIO

        file = StringIO()
    else:
        file = None
    allow_color = os.environ["ENVIRONMENT"] in {"local", "dev"}
    if os.environ.get("NO_COLOR", "0") == "1":
        allow_color = False
    if os.environ.get("FORCE_COLOR", "0") == "1":
        allow_color = True
    if allow_color:
        # print("USING COLOR")
        color_system = "auto"
    else:
        # print("NOT USING COLOR")
        color_system = None
    return Console(
        no_color=(not allow_color),
        color_system=color_system,
        file=file,
        width=79,
        force_terminal=True,
    )


def create_temporary_logger(
        logger_name: str, 
        logging_level: int = logging.INFO,
        propagate: bool = False
    ) -> LoggerType:
    """Get a logger with the specified name.

    Args:
        logger_name (str): The name of the logger.
        logging_level (int, optional): The logging level. Defaults to logging.INFO.

    Returns:
        LoggerType: Configured logger instance.

    """
    temp_logger = logging.Logger(name=logger_name, level=logging_level)
    temp_logger.propagate = propagate
    return temp_logger


def configure_logger_with_rich_handler(
    logger: LoggerType,
    console: Optional[Console] = None,
) -> None:
    """Configure a logger with a rich console handler.

    Args:
        logger (LoggerType): The logger to configure.
        console (Optional[Console]): A rich console instance for rich logging (default is None).

    Returns:
        LoggerType: The configured logger instance.

    """
    if console is None:
        console = create_appropriate_console(use_stringio=False)
    console_formatter = logging.Formatter(
        "%(asctime)s | %(name)s | %(filename)s::%(funcName)s::%(lineno)d | %(message)s"
    )
    console_handler = RichHandler(
        console=console,
        show_level=True,
        show_time=False,
        show_path=False,
        omit_repeated_times=True,
        rich_tracebacks=True,
        markup=False,
    )
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)


def configure_logger_with_opentelemetry_handler(
    logger: LoggerType,
    app_insights_conn_str: Optional[str] = None,
) -> None:
    """Configure a logger with an OpenTelemetry handler for Azure Application Insights.

    Args:
        logger (LoggerType): The logger to configure.
        app_insights_conn_str (Optional[str]): Connection string for Azure Application Insights.

    Returns:
        LoggerType: The configured logger instance.

    """
    if not _telemetry_initialized:
        initialize_telemetry(app_insights_conn_str)
    environment = os.getenv("ENVIRONMENT", "local")
    if app_insights_conn_str is not None and environment not in {
        "dev",
        "local",
    }:
        azure_formatter = logging.Formatter(
            "%(name)s | %(levelname)s | %(filename)s"
            "::%(funcName)s::%(lineno)d | %(message)s"
        )
        azure_handler = LoggingHandler()
        azure_handler.setFormatter(azure_formatter)
        logger.addHandler(azure_handler)


def get_logger(
    logger_name: Optional[str] = None,
    log_level: int = logging.INFO,
    extra: Any = None,
    use_rich_logging: bool = True,
    console: Optional[Console] = None,
    app_insights_conn_str: Optional[str] = None,
    create_temporary: bool = False,
) -> LoggerType:
    """Assembles and configures a logger with either a standard or rich console handler.

    Args:
        logger_name (Optional[str]): Name of the logger (default is the root logger).
        log_level (int): The logging level (default is logging.INFO).
        extra (Any): Extra information to add to the logger, if needed (default is None).
        use_rich_logging (bool): Whether to use rich logging (default is True).
        console (Optional[Console]): A rich console instance for rich logging (default is None).
        app_insights_conn_str (Optional[str]): Connection string for Azure Application Insights.
        create_temporary (bool): Whether to create a temporary logger (default is False).

    Returns:
        logging.Logger: The configured logger instance.

    """
    if create_temporary:
        logger = create_temporary_logger(
            logger_name=logger_name,
            logging_level=log_level,
            propagate=False
        )
    elif logger_exists(logger_name):
        logger = logging.getLogger(logger_name)
        logger.propagate = False
        return logger
    else:
        logger = logging.getLogger(logger_name or "")
        logger.propagate = False
    if len(logger.handlers) > 0:
        logger.handlers.clear()
    logger.setLevel(log_level)
    if use_rich_logging:
        configure_logger_with_rich_handler(logger=logger, console=console)
    if app_insights_conn_str is not None:
        configure_logger_with_opentelemetry_handler(
            logger=logger, app_insights_conn_str=app_insights_conn_str
        )
    if extra is not None:
        return logging.LoggerAdapter(logger, extra)
    return logger
