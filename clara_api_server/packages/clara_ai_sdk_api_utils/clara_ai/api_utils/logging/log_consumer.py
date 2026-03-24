from logging import LogRecord

import ray
from beartype.typing import List
from ray.actor import ActorHandle
from ray.exceptions import RayActorError

from clara_ai.api_utils.logging.app_logging import LoggerType
from clara_ai.api_utils.logging.log_aggregator import (
    get_or_create_log_aggregator,
)

__all__ = [
    "LogConsumer",
]


class LogConsumer:
    """Class to consume logs from a LogAggregator actor."""

    def __init__(
            self,
            log_aggregator: ActorHandle,
            # local_logger: LoggerType
        ) -> None:
        """Initialize the LogConsumer."""
        self._log_aggregator: ActorHandle = log_aggregator
        # self.local_logger: LoggerType = local_logger

    @property
    def log_aggregator(self) -> ActorHandle:
        """Get the log aggregator actor."""
        try:
            ray.get(self._log_aggregator.ping.remote())
        except RayActorError:
            self._log_aggregator = get_or_create_log_aggregator()
        except ValueError:
            self._log_aggregator = get_or_create_log_aggregator()
        return self._log_aggregator

    def consume_logs(self) -> None:
        """Consume rendered logs from the log aggregator and print them locally."""
        log_records_ref = self.log_aggregator.get_logs.remote()
        log_records: List[str] = ray.get(
            log_records_ref
        )
        for rendered_log_text in log_records:
            print(rendered_log_text)
