from logging import Logger

from clara_ai.api_utils.health_check_app.models.request_dto import (
    HealthCheckDTO,
)


async def health_check(
        payload: HealthCheckDTO,
        logger: Logger) -> bool:
    return True

