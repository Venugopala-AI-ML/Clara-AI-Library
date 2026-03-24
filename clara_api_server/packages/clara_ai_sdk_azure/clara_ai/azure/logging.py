"""The logging module configures the logging settings for the Azure SDK.

It sets the logging level for the Azure SDK to WARNING to reduce verbosity.

Important Functions:
- silence_azure_logging: Sets the logging level for Azure SDK to WARNING.

"""

import logging
from contextlib import contextmanager

from beartype.typing import Any, Generator, Union


@contextmanager
def silence_azure_logging() -> Generator[None, None, None]:
    """Set the logging level for Azure SDK to WARNING to reduce verbosity."""
    adjusted_loggers_former_setting = {}

    def adjust_level_for(
            logger_name: str, 
            level: Union[int, str] = logging.WARNING
        ) -> None:
        """Set the logging level for a specific logger to WARNING."""
        if isinstance(level, str):
            raise ValueError("Logging levels must use the integer constants.")
        logger = logging.getLogger(logger_name)
        adjusted_loggers_former_setting[logger_name] = logger.level
        logger.setLevel(max(logger.level, level))
    loggers_to_adjust = [
        "azure",
        "urllib3",
        "httpx"
    ]
    for logger_name in loggers_to_adjust:
        adjust_level_for(logger_name)
    
    yield

    for logger_name, former_setting in adjusted_loggers_former_setting.items():
        logger = logging.getLogger(logger_name)
        logger.setLevel(former_setting)


def execute_func_with_silenced_azure_logging(
    func: callable, 
    *args: Any, 
    **kwargs: Any
) -> Any:
    """Execute a function with silenced Azure logging."""
    with silence_azure_logging():
        return func(*args, **kwargs)


async def async_execute_func_with_silenced_azure_logging(
        func: callable, 
    *args: Any, 
    **kwargs: Any
) -> Any:
    """Execute an async function with silenced Azure logging."""
    with silence_azure_logging():
        return await func(*args, **kwargs)
