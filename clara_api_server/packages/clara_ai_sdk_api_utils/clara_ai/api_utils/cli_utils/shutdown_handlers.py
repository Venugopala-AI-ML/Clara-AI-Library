import asyncio
import atexit
import logging
import os
import platform
import signal
import sys
import threading
import warnings
from types import FrameType

import ray
import ray.serve
import ray.serve.context
import ray.serve.exceptions
from beartype.typing import Optional

from clara_ai.api_utils.logging.app_logging import get_logger


def is_ray_serve_running() -> bool:
    """Check if Ray Serve is running."""
    if not ray.is_initialized():
        return False
    try:
        ray.serve.context._get_global_client()
        return True
    except ray.serve.exceptions.RayServeException:
        return False


async_stop_event = asyncio.Event()
thread_stop_event = threading.Event()
_ray_shutdown = False


def shutdown_ray() -> None:
    """Shutdown Ray Serve and Ray."""
    global _ray_shutdown
    if _ray_shutdown:
        return
    _ray_shutdown = True

    print("\nSetting Stop Events...")
    async_stop_event.set()
    thread_stop_event.set()

    # This function will be called on normal interpreter shutdown.
    did_something = False
    if is_ray_serve_running():
        print("\nShutting down Ray Serve...")
        ray.serve.shutdown()
        print("Ray serve stopped.")
        did_something = True
    else:
        print("\nRay Serve is not running.")
    if ray.is_initialized():
        print("\nShutting down Ray...")
        ray.shutdown()
        print("Ray stopped.")
        did_something = True
    else:
        print("\nRay is not running.")
    if not did_something:
        warnings.warn("Ray wasn't running, so nothing was done.", stacklevel=2)


def handle_uncaught_exception(
    exc_type: type,
    exc_value: BaseException,
    exc_traceback: Optional[FrameType],
) -> None:
    """Handle uncaught exceptions."""
    shutdown_ray()
    sys.__excepthook__(exc_type, exc_value, exc_traceback)


async def wait_for_shutdown() -> None:
    """Wait for SIGINT or SIGTERM to shutdown the server."""
    atexit.register(shutdown_ray)
    sys.excepthook = handle_uncaught_exception
    global async_stop_event
    global thread_stop_event

    def shutdown_handler(sig: int, frame: Optional[FrameType]) -> None:
        """Signal handler for SIGINT and SIGTERM."""
        shutdown_ray()

    local_logger = get_logger(
        logger_name="DriverProcess",
        log_level=logging.INFO,
        # environment=os.environ['ENVIRONMENT']
    )
    # Use traditional signal handling on Windows
    local_logger.info("Setting up Signal Handlers")
    signal.signal(signal.SIGINT, shutdown_handler)
    signal.signal(signal.SIGTERM, shutdown_handler)
    signal.signal(signal.SIGABRT, shutdown_handler)

    if platform.system() == "Windows":
        local_logger.info("Setting up Windows Specific Signal Handlers")
        # import ctypes
        signal.signal(signal.SIGBREAK, shutdown_handler)

        # def windows_console_handler(ctrl_type: int) -> bool:
        #     """Handle Windows console events."""
        #     # CTRL_CLOSE_EVENT, CTRL_LOGOFF_EVENT, CTRL_SHUTDOWN_EVENT
        #     if ctrl_type in (2, 5, 6):
        #         shutdown_handler(ctrl_type, None)
        #         return True  # Prevent immediate termination
        #     return False  # Allow default behavior

        # ctypes.windll.kernel32.SetConsoleCtrlHandler(
        #     ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_int)(windows_console_handler), True
        # )


    local_logger.info(
        "All deployments started. Press Ctrl-C to interrupt and Shut-Down"
    )
    await async_stop_event.wait()
