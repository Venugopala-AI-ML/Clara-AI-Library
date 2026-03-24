import asyncio
import logging
import os

from beartype import beartype
from beartype.typing import Any, Coroutine, Optional, TypeVar

from clara_ai.api_utils.custom_decorators import ClassProperty
from clara_ai.api_utils.logging.app_logging import (
    create_appropriate_console,
    get_logger,
)
from clara_ai.api_utils.logging.ray_log_handler import RayLogHandler


@beartype
def async_loop_exception_handler(
        loop: asyncio.AbstractEventLoop, 
        context: dict[str, Any]
    ) -> None:
    """Handle exceptions for an asyncio event loop.

    Args:
        loop (asyncio.AbstractEventLoop): The event loop where the exception 
            occurred.
        context (Dict[str, Any]): A context dictionary containing details of 
            the exception. Keys may include 'exception', 'future', 'message', 
            etc.

    """
    logger, logger_handler = RayLogHandler.get_handled_logger(
        fallback_name='Uncaught_Exception_Handler',
        log_level=logging.INFO
    )
    message = context.get("message", None)
    exception = context.get("exception", None)
    task = context.get("future", None)  # This is often the Task object
    logger.error(
        "Unhandled exception in async backend: %s", 
        message, 
        exc_info=exception
    )
    if task is not None and not task.cancelled():
        task.cancel()  # cancel the problematic task
    # Do not call loop.stop() to avoid shutting down the loop or the actor
    # Optionally, you could defer to the default handler:
    # loop.default_exception_handler(context)


T = TypeVar("T")


@beartype
class AsyncManager:
    """AsyncManager is used to manage the async event loop."""

    _running_loop: Optional[asyncio.AbstractEventLoop] = None

    def __init__(self) -> None:
        """Raise an error if an attempt is made to instantiate the class."""
        raise NotImplementedError(
            "AsyncManager is implemented as a singleton and is meant "
            "to be used exclusively through its class methods rather than "
            "through direct instantiation."
        )
    
    def __new__(cls) -> None:
        """Raise an error if an attempt is made to instantiate the class."""
        raise NotImplementedError(
            "AsyncManager is implemented as a singleton and is meant "
            "to be used exclusively through its class methods rather than "
            "through direct instantiation."
        )
    
    @classmethod
    def _ensure_event_loop(cls) -> None:
        """Ensure that the event loop is running."""
        if cls._running_loop is None:
            try:
                cls._running_loop = asyncio.get_running_loop()
                # print("Async loop is already running.")
            except RuntimeError:
                cls._running_loop = asyncio.new_event_loop()
                asyncio.set_event_loop(cls._running_loop)
                # print("Created a new async loop.")
            cls._running_loop.set_exception_handler(async_loop_exception_handler)
            
    @ClassProperty
    @classmethod
    def running_loop(cls) -> asyncio.AbstractEventLoop:
        """Get the running event loop."""
        cls._ensure_event_loop()
        return cls._running_loop
    
    @classmethod
    def run_coroutine_threadsafe(cls, coro: Coroutine[Any, Any, T]) -> T:
        """Run a coroutine in the event loop."""
        cls._ensure_event_loop()
        loop: asyncio.AbstractEventLoop = cls.running_loop
        future = asyncio.run_coroutine_threadsafe(coro, loop)
        return future.result()
    
    @classmethod
    def run_coroutine_until_complete(cls, coro: Coroutine[Any, Any, T]) -> T:
        """Run a coroutine until it completes."""
        cls._ensure_event_loop()
        loop: asyncio.AbstractEventLoop = cls.running_loop
        return loop.run_until_complete(coro)
    
    @classmethod
    def schedule_coroutine(
        cls, 
        coro: Coroutine[Any, Any, T]
        ) -> "asyncio.Task[T]":
        """Schedule a coroutine for background execution.
         
        Immediately return the Task.
        """
        cls._ensure_event_loop()
        loop: asyncio.AbstractEventLoop = cls.running_loop
        return loop.create_task(coro)
    
    @classmethod
    def schedule_coroutine_retrieve_result(
        cls,
        coro: Coroutine[Any, Any, T]
        ) -> T:
        """Schedule a coroutine for background execution.

        Retrieve and return the result.
        """
        task: asyncio.Task[T] = cls.schedule_coroutine(coro)
        loop: asyncio.AbstractEventLoop = cls.running_loop
        return loop.run_until_complete(task)

    @classmethod
    def schedule_coroutine_ensure_future(
        cls,
        coro: Coroutine[Any, Any, T]
        ) -> "asyncio.Future[T]":
        """Schedule a coroutine for background execution."""
        cls._ensure_event_loop()
        loop: asyncio.AbstractEventLoop = cls.running_loop
        return asyncio.ensure_future(coro, loop=loop)
    
    @classmethod
    def schedule_coroutine_ensure_future_retrieve_result(
        cls,
        coro: Coroutine[Any, Any, T]
        ) -> T:
        """Schedule a coroutine for background execution.
        
        Retrieve and return the result.
        """
        future: asyncio.Future[T] = cls.schedule_coroutine_ensure_future(coro)
        loop: asyncio.AbstractEventLoop = cls.running_loop
        return loop.run_until_complete(future)
    
    @classmethod
    def run_coroutines_concurrently(
        cls, 
        coros: list[Coroutine[Any, Any, T]]
        ) -> list[T]:
        """Run multiple coroutines concurrently."""
        cls._ensure_event_loop()
        loop: asyncio.AbstractEventLoop = cls.running_loop
        gathered = asyncio.gather(*coros, loop=loop)
        return loop.run_until_complete(gathered)
    

AsyncManager._ensure_event_loop()
