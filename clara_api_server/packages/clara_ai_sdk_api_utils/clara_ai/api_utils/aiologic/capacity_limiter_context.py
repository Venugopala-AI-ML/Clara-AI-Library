import asyncio
from collections import deque
from contextlib import asynccontextmanager, contextmanager
from types import TracebackType

import anyio
from aiologic import CapacityLimiter
from aiologic.lowlevel import (
    current_async_task_ident,
    current_green_task_ident,
)
from beartype.typing import AsyncGenerator, Generator, Self, Type

from clara_ai.api_utils.configs.env_config import ClaraApiUtilsConfig
from clara_ai.api_utils.logging import get_named_logger

logger, handler = get_named_logger("global limiter module")


def is_green_task_alive(borrower: tuple[str, int]) -> bool:
    import threading

    from aiologic.lowlevel import current_thread_ident
    library, task_id = borrower
    if library != "threading":
        raise RuntimeError(
            f"Unsupported library {library!r} for green task identification"
        )
    for t in threading.enumerate():
        if t.ident == task_id:
            # Check if the thread is alive
            return t.is_alive()
    return False


def is_async_task_alive(borrower: tuple[str, int]) -> bool:
    library, task_id = borrower
    if library != "asyncio":
        # If you only use asyncio, treat others as dead or raise
        raise RuntimeError(
            f"Unsupported library {library!r} for async task identification"
        )
    # Check if a task with this id is still running and not done
    for task in asyncio.all_tasks():
        if id(task) == task_id:
            return not task.done()
    return False


def detect_dead_borrowers(cl: CapacityLimiter) -> set[tuple[str, int]]:
    """Detect dead borrowers for a given CapacityLimiter."""
    from beartype.door import is_bearable
    dead_borrowers = set()
    borrower: tuple[str, int]
    for borrower in cl.borrowers:
        if not is_bearable(borrower, tuple[str, int]):
            # skip, this is some custom borrower type, not a task id
            continue
        if borrower[0] in {"threading", "gevent", "eventlet"}:
            if not is_green_task_alive(borrower):
                dead_borrowers.add(borrower)
        elif borrower[0] in {"asyncio", "curio", "trio"}:
            if not is_async_task_alive(borrower):
                dead_borrowers.add(borrower)
        else:
            # might be an arbitrary borrower type
            continue
    return dead_borrowers


def purge_dead_borrowers(cl: CapacityLimiter) -> None:
    """Purge dead borrowers from the CapacityLimiter."""
    from aiologic import Semaphore
    dead_borrowers = detect_dead_borrowers(cl)
    if dead_borrowers:
        logger.warning(
            f"Purging {len(dead_borrowers)} dead borrowers from capacity limiter"
        )
        semaphore_attr = f"_{cl.__class__.__name__}__semaphore"
        semaphore: Semaphore = getattr(cl, semaphore_attr)
        for borrower in dead_borrowers:
            try:
                logger.info(
                    f"Removing dead borrower {borrower} from {cl}"
                )
                cl.borrowers.remove(borrower)
                semaphore.release()
            except KeyError:
                # if it is already gone, the task may have been closing 
                # itself, nothing to stop about
                pass


class WithLimiters:
    def __init__(
        self,
        limiters: tuple[CapacityLimiter, ...],
        borrower: object | None = None
    ) -> None:
        """Initialize the context manager with limiters."""
        self.limiters: tuple[CapacityLimiter, ...] = limiters
        self.borrower: object | None = borrower
        self.limiters_aqcuired: deque[CapacityLimiter] = deque()
    
    def _set_null_borrower(self, task_is_green: bool) -> None:
        if self.borrower is None:
            if task_is_green:
                self.borrower = current_green_task_ident()
            else:
                self.borrower = current_async_task_ident()
    
    def _check_exception_is_purged_key(self, e: Exception) -> bool:
        """Check if the exception is a KeyError due to purged borrower."""
        # This is a workaround for the fact that we cannot check the type of
        # the exception in __exit__ or __aexit__ methods, as it may be
        # re-raised by the context manager.
        if isinstance(e, KeyError):
            return True
        if isinstance(e, RuntimeError):
            # This is a specific case for aiologic where it raises a RuntimeError
            # if the borrower is not found.
            # We check the message to see if it matches the expected error.
            # This is not ideal, but it works for now.
            package_keyerr_as_runtime_str = (
                "this borrower is not holding"
                " any of this CapacityLimiter's tokens"
            )
            err_str = str(e)
            if (
                err_str == package_keyerr_as_runtime_str or 
                err_str.startswith(package_keyerr_as_runtime_str)
            ):
                return True
        return False
    
    def __enter__(self) -> Self:
        """Enter the context manager."""
        self._set_null_borrower(task_is_green=True)
        try:
            for limiter in self.limiters:
                # purge_dead_borrowers(limiter)
                try:
                    limiter.green_acquire_on_behalf_of(borrower=self.borrower)
                except Exception as e:
                    logger.exception(
                        f"{self.borrower} Failed to acquire limiter",
                        exc_info=e,
                    )
                    raise
                else:
                    self.limiters_aqcuired.appendleft(limiter)
        except Exception as e:
            logger.exception(
                "An exception occurred while setting up limiters "
                f"for {self.borrower}",
                exc_info=e,
            )
    
    def __exit__(
            self, 
            exc_type: Type[BaseException] | None, 
            exc_value: BaseException | None, 
            traceback: TracebackType | None,
        ) -> bool | None:
        if exc_type is not None:
            logger.exception(
                "An exception occurred in the limiter managed code",
                exc_info=(exc_type, exc_value, traceback),
            )
        exceptions = []
        # Release limiters in reverse order
        while self.limiters_aqcuired:
            limiter = self.limiters_aqcuired.popleft()
            try:
                limiter.green_release_on_behalf_of(borrower=self.borrower)
            except Exception as e:
                logger.exception(
                    f"{self.borrower} Failed to release limiter",
                    exc_info=e,
                )
                # if not self._check_exception_is_purged_key(e):
                # The purge dead borrowers may have removed the key for us
                # it is acceptable for that to occur, so we do not raise
                exceptions.append(e)
        if exceptions:
            raise ExceptionGroup(
                "Errors occurred while releasing limiters "
                f"for {self.borrower}",
                exceptions
            )
    
    async def __aenter__(self) -> Self:
        """Enter the async context manager."""
        self._set_null_borrower(task_is_green=False)
        try:
            for limiter in self.limiters:
                # purge_dead_borrowers(limiter)
                try:
                    await limiter.async_acquire_on_behalf_of(
                        borrower=self.borrower
                    )
                except Exception as e:
                    logger.exception(
                        f"{self.borrower} Failed to acquire limiter",
                        exc_info=e,
                    )
                    raise
                else:
                    self.limiters_aqcuired.appendleft(limiter)
                await anyio.sleep(0)  # Yield control to event loop
        except Exception as e:
            logger.exception(
                "An exception occurred while setting up limiters "
                f"or in limiter controlled code for {self.borrower}",
                exc_info=e,
            )
            raise
    
    async def __aexit__(
            self, 
            exc_type: Type[BaseException] | None, 
            exc_value: BaseException | None, 
            traceback: TracebackType | None,
        ) -> bool | None:
        if exc_type is not None:
            logger.exception(
                "An exception occurred in the limiter managed code"
                f" for {self.borrower}",
                exc_info=(exc_type, exc_value, traceback),
            )
        exceptions = []
        while self.limiters_aqcuired:
            limiter = self.limiters_aqcuired.popleft()
            try:
                limiter.async_release_on_behalf_of(borrower=self.borrower)
            except Exception as e:
                logger.exception(
                    f"{self.borrower} Failed to release limiter",
                    exc_info=e,
                )
                # if not self._check_exception_is_purged_key(e):
                # The purge dead borrowers may have removed the key for us
                # it is acceptable for that to occur, so we do not raise
                exceptions.append(e)
            await anyio.sleep(0)  # Yield control to event loop
        if exceptions:
            raise ExceptionGroup(
                f"Errors occurred while releasing limiters for {self.borrower}",
                exceptions
            )