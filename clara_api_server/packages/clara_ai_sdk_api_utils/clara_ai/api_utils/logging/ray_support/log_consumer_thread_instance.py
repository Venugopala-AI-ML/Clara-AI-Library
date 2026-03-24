from threading import Lock

from beartype.typing import Optional

from clara_ai.api_utils.logging import get_named_logger
from clara_ai.api_utils.logging.ray_support.log_consumer_thread import (
    LogConsumerThread,
)

logger, log_handler = get_named_logger(logger_name=__name__)

__all__ = [
    "log_consumer_thread",
    "log_consumer_thread_lock",
    "start_log_consumer_thread",
    "stop_log_consumer_thread",
]

log_consumer_thread: Optional[LogConsumerThread] = None
log_consumer_thread_lock = Lock()


def start_log_consumer_thread() -> None:
    """Start the log consumer thread."""
    logger, handler = get_named_logger(logger_name=__name__)
    global log_consumer_thread
    with log_consumer_thread_lock:
        if log_consumer_thread is None:
            log_consumer_thread = LogConsumerThread()
            log_consumer_thread.start()
    logger.info("Log consumer thread started.")


def stop_log_consumer_thread() -> None:
    """Stop the log consumer thread."""
    logger, handler = get_named_logger(logger_name=__name__)
    logger.info("Stopping Log consumer thread.")
    global log_consumer_thread
    with log_consumer_thread_lock:
        if log_consumer_thread is not None:
            log_consumer_thread.stop()
            log_consumer_thread.join()
            del log_consumer_thread
            log_consumer_thread = None