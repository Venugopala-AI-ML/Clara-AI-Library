import logging
import os
import time
from threading import Event, Thread

import ray
from ray.actor import ActorHandle
from ray.exceptions import RayActorError

from clara_ai.api_utils.cli_utils.shutdown_handlers import thread_stop_event
from clara_ai.api_utils.logging.app_logging import get_logger
from clara_ai.api_utils.logging.log_aggregator import (
    get_or_create_log_aggregator,
)
from clara_ai.api_utils.logging.log_consumer import LogConsumer
from clara_ai.api_utils.logging.ray_log_handler import (
    RayLogHandler,
    RayProcessType,
)

__all__ = [
    "LogConsumerThread",
]


class LogConsumerThread(Thread):
    """Thread to consume logs from a LogAggregator actor."""

    def __init__(
            self,
            # log_level: int = logging.INFO,
            poll_interval: float = 1.0
        ) -> None:
        """Initialize the LogConsumerThread."""
        super().__init__(daemon=True)
        self._log_aggregator = get_or_create_log_aggregator()
        # self.local_logger = get_logger(
        #     logger_name="DriverProcess",
        #     log_level=log_level,
        #     environment=os.environ['ENVIRONMENT']
        # )
        self.log_consumer = LogConsumer(
            log_aggregator=self._log_aggregator,
            # local_logger=self.local_logger
        )
        self.poll_interval = poll_interval
        self.running = Event()
        self.running.set()
        self.process_type = RayProcessType.classify_process()
        print(f"Init log consumer thread call from process: {self.process_type.generate_logger_name()}")
        if self.process_type != RayProcessType.DRIVER:
            raise RuntimeError("Log consumer thread can only be started in the driver process.")
    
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

    def run(self) -> None:
        """Run the log consumer."""
        process_type = RayProcessType.classify_process()
        print(f"From inside log consumer thread, process type result was: {process_type}")
        if self.process_type != RayProcessType.DRIVER:
            raise RuntimeError("Log consumer thread can only be started in the driver process.")
        while self.running.is_set():
            if thread_stop_event.is_set():
                print("Log consumer thread stopping.")
                self.stop()
                return
            # print("[Log Consumer Thread] Consuming logs")
            self.log_consumer.consume_logs()
            # print("[Log Consumer Thread] Sleeping")
            time.sleep(self.poll_interval)

    def stop(self) -> None:
        """Stop the log consumer."""
        print(f"stop log consumer thread call from process of type: {self.process_type}")
        if self.process_type != RayProcessType.DRIVER:
            raise RuntimeError("Log consumer thread can only be stopped in the driver process.")
        self.running.clear()
        
