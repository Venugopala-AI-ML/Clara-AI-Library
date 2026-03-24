import logging
from collections import deque
from logging import (
    LogRecord,
)

import ray
import ray.actor
from beartype.typing import (
    Deque,
    List,
    Optional,
    Tuple,
)
from pydantic.dataclasses import dataclass
from ray.actor import ActorHandle
from rich.console import Console
from rich.logging import RichHandler
from rich.text import Text
from rich.traceback import Traceback

from clara_ai.api_utils.cli_utils.shutdown_handlers import thread_stop_event

__all__ = [
    "LogAggregator",
    "LOG_AGGREGATOR_ACTOR_NAME",
]

LOG_AGGREGATOR_ACTOR_NAME = "global_log_aggregator"


@ray.remote(num_cpus=0.01)
class LogAggregator:
    """Actor to aggregate logs from multiple sources."""

    def __init__(self) -> None:
        """Initialize the log aggregator."""
        from io import StringIO

        from clara_ai.api_utils.logging.app_logging import (
            create_appropriate_console,
            get_logger,
        )

        self.log_queue: Deque[str] = deque()
        console = create_appropriate_console(use_stringio=True)
        output_buffer: StringIO = console.file
        transform_logger = get_logger(
            "LogAggregator.__init__ logger",
            logging.DEBUG,
            console=console,
        )
        transform_logger.propagate = False
        transform_logger.info("Log Aggregator Initialized")
        self.log_queue.appendleft(output_buffer.getvalue())

    def add_log(self, rendered_log_record: str) -> None:
        """Add a log record to the queue."""
        # print(f"LogAggregagtor.add_log called: {rendered_log_record}")
        self.log_queue.appendleft(rendered_log_record)

    def count_logs(self) -> int:
        """Count the number of logs in the queue."""
        return len(self.log_queue)

    def get_log(self) -> Optional[str]:
        """Get the next log from the queue."""
        if len(self.log_queue) > 0:
            log_message = self.log_queue.pop()
            # print(f"LogAggregator.get_log: {log_message}")
            return log_message
        return None

    def get_logs(self, num_logs: int = 1) -> List[str]:
        """Get the next n logs from the queue."""
        logs = []
        try:
            if num_logs < 1:
                get_n = self.count_logs()
            else:
                get_n = num_logs
            for _ in range(get_n):
                log = self.get_log()
                if log is not None:
                    logs.append(log)
                else:
                    break
            return logs
        except Exception as e:
            print(f"Error getting logs: {e}")
        return logs

    def ping(self) -> bool:
        """Check if the actor is alive."""
        return True


def get_or_create_log_aggregator() -> ActorHandle:
    """Fetch the existing LogAggregator actor or create one if missing."""
    if thread_stop_event.is_set():
        import traceback

        print("Thread stop event is set. Cannot create log aggregator.")
        traceback.print_stack()
        return None
    try:
        return ray.get_actor(LOG_AGGREGATOR_ACTOR_NAME)
    except ValueError:
        return LogAggregator.options(
            name=LOG_AGGREGATOR_ACTOR_NAME, max_restarts=-1
        ).remote()
