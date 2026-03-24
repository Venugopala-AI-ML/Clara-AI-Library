
import asyncio
from logging import Logger

import ray
import ray.serve

from clara_ai.api_utils.async_utils.async_manager import AsyncManager
from clara_ai.api_utils.health_check_app.functions.health_check import (
    health_check,
)
from clara_ai.api_utils.health_check_app.models.request_dto import (
    HealthCheckDTO,
)


class HealthCheckService:
    """Encapsulate remote static functions for health check operations."""

    def __init__(self):
        raise NotImplementedError(
            "This class is meant to contain remote static functions"
        )
    
    @staticmethod
    @ray.remote(max_retries=0, num_cpus=0.01)
    def health_check(
        payload: HealthCheckDTO,
        logger: Logger
        ) -> bool:
        """Perform a health check asynchronously."""
        cor = health_check(payload=payload, logger=logger)
        try:
            return AsyncManager.run_coroutine_until_complete(cor)
        except Exception as e:
            logger.exception(
                "The task ended with an exception/error.", exc_info=e
            )