import asyncio
import atexit
import contextvars
import logging
import os
from abc import abstractmethod
from collections import deque
from contextlib import AsyncExitStack, asynccontextmanager, contextmanager
from enum import StrEnum

import aiomisc
import anyio
import anyio.from_thread
from aiomisc.service import Service, ServiceMeta
from anyio import TaskInfo
from anyio.abc import BlockingPortal, TaskGroup
from beartype import beartype
from beartype.typing import (
    Any,
    AsyncIterator,
    Deque,
    Dict,
    Iterator,
    List,
    Optional,
    Tuple,
)

from clara_ai.api_utils.custom_metaclasses import SingletonMeta
from clara_ai.api_utils.func_bundle.bundle import FuncBundle
from clara_ai.api_utils.logging import get_named_logger
from clara_ai.datamodels.pydantic.data_model import BaseClaraAiDataModel

__all__ = [
    "BaseAsyncApplicationContextService",
]


class SingletonServiceMeta(ServiceMeta, SingletonMeta):
    """Meta class for singleton services."""
    
    def __new__(
        cls, name: str, bases: Tuple, namespace: Dict, **kwds: Any,
    ) -> Any:
        instance = super().__new__(
            cls, name, bases, dict(namespace), **kwds
        )
        return instance
    

@beartype
class BaseAsyncApplicationContextService(
    Service,
    metaclass=SingletonServiceMeta
):
    """Mixin class to manage the lifecycle of an async application context."""

    __async_required__ = ('start', 'stop', "_initialize", "_cleanup")

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        """Initialize the async application context."""
        super().__init__(*args, **kwargs)
        self.logger, self.loghandler = get_named_logger(
            logger_name=self.__class__.__name__,
            log_level=kwargs.get("log_level", logging.INFO),
        )
        self.logger.info("__init__ Called")
        self._module_initialize_event = asyncio.Event()
        self._module_cleanup_event = asyncio.Event()
        self._blocking_portal: Optional[BlockingPortal] = None
        self._task_group: Optional[TaskGroup] = None
        self._portal_task: Optional[TaskInfo] = None
        self._portal_thread_ident: Optional[int] = None
        self._clear_management_events()
        self.logger.info("__init__ Completed")
        self._stop_event = asyncio.Event()
        self._context_manager: Optional[AsyncExitStack] = None
    
    @property
    def ctx_mgr(self) -> AsyncExitStack:
        """Get the internal context manager.

        This is used to manage the lifecycle of the async application context.

        Returns:
            AsyncExitStack: The internal context manager.
        
        """
        if self._context_manager is None:
            raise RuntimeError("Context manager is not initialized.")
        return self._context_manager
    
    @property
    def stop_event(self) -> asyncio.Event:
        """Get the stop event.

        This event is used to signal the service to stop. It is set when the
        service is stopped and cleared when the service is started.

        Returns:
            asyncio.Event: The stop event.
        
        """
        return self._stop_event
    
    def _get_unique_id(self) -> str:
        """Get a unique ID for the module.
        
        This function is used to generate a unique ID for the module. It is used
        to identify the module in logs and other places.
        
        Returns:
            str: The unique ID for the module.
        
        """
        cls_name = self.__class__.__name__
        thread_ident = self._portal_thread_ident
        pid = os.getpid()
        try:
            task_id = hex(id(
                self._portal_task
            ))
        except RuntimeError:
            task_id = str(None)
        uniq_str = (
            f"Class: {cls_name}"
            f"pid:{pid}; "
            f"thread: {thread_ident}; "
            f"task_id: {task_id}"
        )
        return uniq_str
    
    def _log_error(self, msg: str, e: Optional[Exception] = None) -> None:
        """Log an error message with exception details.
        
        Args:
            e (Exception): The exception to log.
            msg (str): The message to log.
        
        """
        self.logger.error(f"{msg}. {self._get_unique_id()}", exc_info=e)
    
    def _log(self, msg: str, level: Optional[int] = None) -> None:
        """Log a message.
        
        Args:
            msg (str): The message to log.
            level (Optional[int]): The logging level to use. If None, use the
                default logging level.
        
        """
        if level is not None:
            level_override = level
        else:
            level_override = logging.INFO
        self.logger.log(
            level=level_override, 
            msg=f"{msg}. {self._get_unique_id()}"
        )

    def _clear_management_events(self) -> None:
        """Clear the management events."""
        self._module_initialize_event.clear()
        self._module_cleanup_event.clear()
    
    @contextmanager
    def _managed_blocking_portal(self) -> Iterator[None]:
        """Manage the threaded event loop context."""
        import threading
        self._blocking_portal = self.ctx_mgr.enter_context(
            anyio.from_thread.start_blocking_portal(
                backend="asyncio",
            )
        ) 
        self._task_group = self._blocking_portal._task_group
        
        async def get_parent_task_and_thread_ident() -> Optional[TaskInfo]:
            """Get the parent task."""
            current_task = anyio.get_current_task()
            for task in anyio.get_running_tasks():
                if task.id == current_task.parent_id:
                    return task, threading.get_ident()
            return None
        fut = self._blocking_portal.start_task_soon(
            get_parent_task_and_thread_ident
        )
        self._portal_task, self._portal_thread_ident = fut.result()
        try:
            yield
        finally:
            if self._blocking_portal is not None:
                self._task_group = None
                self._portal_task = None
                self._portal_thread_ident = None

    @property
    def module_initialize_event(self) -> asyncio.Event:
        """Get the module initialize event.
        
        Returns:
            asyncio.Event: The module initialize event.
        
        """
        return self._module_initialize_event
    
    @property
    def module_cleanup_event(self) -> asyncio.Event:
        """Get the module cleanup event.
        
        Returns:
            asyncio.Event: The module cleanup event.
        
        """
        return self._module_cleanup_event

    @property
    def portal(self) -> BlockingPortal:
        """Get the blocking portal.
        
        Returns:
            BlockingPortal: The portal.
        
        """
        if not self._module_initialize_event.is_set():
            raise RuntimeError("Async Manager Module is not initialized.")
        return self._blocking_portal

    @property
    def task_group(self) -> TaskGroup:
        """Get the task group.
        
        Returns:
            TaskGroup: The task group.
        
        """
        if not self._module_initialize_event.is_set():
            raise RuntimeError("Async Manager Module is not initialized.")
        return self._task_group
    
    @abstractmethod
    async def _initialize(self) -> None:
        """Initialize the async application context.

        This method is called when the service is started. It should be
        overridden by subclasses to perform any initialization tasks.

        """
        self._context_manager = AsyncExitStack()
        try:
            self._context_manager.enter_context(
                self._managed_blocking_portal()
            )
        except:
            self.logger.error(
                msg="Async Application Context Module Initialization Failed",
            )
            await self.stop()
            raise
    
    @abstractmethod
    async def _cleanup(self) -> None:
        """Cleanup the async application context.

        This method is called when the service is stopped. It should be
        overridden by subclasses to perform any cleanup tasks.

        """
        try:
            if self._context_manager is not None:
                await self._context_manager.aclose()
            
        except:
            self.logger.error(
                msg="Async Application Context Module Cleanup Failed",
            )
            await self.stop()
            raise
        finally:
            del self._context_manager
            self._context_manager = None
        
    @abstractmethod
    async def _post_start(self) -> None:
        """Post start tasks.

        This method is called after the service is started. It should be
        overridden by subclasses to perform any post-start tasks.

        """
        pass

    async def start(self) -> Any:
        """Start the service."""
        self.logger.info(
            "Start Called: "
            f"Init Event Status: {self._module_initialize_event.is_set()} "
            f"Cleanup Event Status: {self._module_cleanup_event.is_set()}",
            
        )
        await self._initialize()
        if self.module_initialize_event.is_set():
            self.start_event.set()
        else:
            raise RuntimeError(
                "Worker Pool Service failed to initialize."
            )
        self._log(
            msg="Async Application Context Module Started",
            level=logging.INFO
        )
        await self._post_start()

    async def stop(self, exception: Optional[Exception] = None) -> Any:
        """Stop the service."""
        self.logger.info("Stop Called")
        self.logger.info(
            f"Init Event Status: {self._module_initialize_event.is_set()}"
            f"Cleanup Event Status: {self._module_cleanup_event.is_set()}"
        )
        if exception is not None:
            if isinstance(exception, RuntimeError):
                if "Interrupt signal received" in str(exception):
                    self.logger.info(
                        msg="Async Application Context Service Killed by Interrupt.",
                    )
                else:
                    self.logger.error(
                        msg="Async Application Context Module Stopped with Error",
                        exc_info=exception,
                    )
        else:
            self.logger.info(
                msg="Async Application Context Module Stopped",
            )
        await self._cleanup()
        self.module_cleanup_event.set()
        self.logger.info(
            f"Async Application Context Module Cleanup Completed"
        )
