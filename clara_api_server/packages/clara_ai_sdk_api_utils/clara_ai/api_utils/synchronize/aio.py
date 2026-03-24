"""The AIO Module provides a set of universal synchronization primitives.

They are provided by aiologic package and are compatible with both threaded
 and async concurrency models. This module is designed to be used with 
 Python 3.7 and above, as it relies on the asyncio library and its features.

"""
from aiologic import (
    Barrier as AIO_Barrier,
)
from aiologic import (
    BoundedSemaphore as AIO_BoundedSemaphore,
)
from aiologic import (
    CapacityLimiter as AIO_CapacityLimiter,
)
from aiologic import (
    Condition as AIO_Condition,
)
from aiologic import (
    Event as AIO_Event,
)
from aiologic import (
    Latch as AIO_Latch,
)
from aiologic import (
    LifoQueue as AIO_LifoQueue,
)
from aiologic import (
    Lock as AIO_Lock,
)
from aiologic import (
    PLock as AIO_PLock,
)
from aiologic import (
    PriorityQueue as AIO_PriorityQueue,
)
from aiologic import (
    Queue as AIO_Queue,
)
from aiologic import (
    RCapacityLimiter as AIO_RCapacityLimiter,
)
from aiologic import (
    ResourceGuard as AIO_ResourceGuard,
)
from aiologic import (
    REvent as AIO_REvent,
)
from aiologic import (
    RLock as AIO_RLock,
)
from aiologic import (
    Semaphore as AIO_Semaphore,
)
from aiologic import (
    SimpleQueue as AIO_SimpleQueue,
)
from beartype.typing import Any, Callable, Generic, List, Optional, TypeVar

__all__ = [
    "AIO_Barrier",
    "AIO_BoundedSemaphore",
    "AIO_CapacityLimiter",
    "AIO_Condition",
    "AIO_Event",
    "AIO_Future",
    "AIO_Latch",
    "AIO_LifoQueue",
    "AIO_Lock",
    "AIO_PLock",
    "AIO_PriorityQueue",
    "AIO_Queue",
    "AIO_RCapacityLimiter",
    "AIO_ResourceGuard",
    "AIO_REvent",
    "AIO_RLock",
    "AIO_Semaphore",
    "AIO_SimpleQueue",
]

T = TypeVar("T")


class AIO_Future(Generic[T]):  # noqa: N801
    """A Future object encapsulates the result of an asynchronous operation."""

    def __init__(self) -> None:
        """Initialize the Future object.
        
        The Future object is not yet done and has no result or exception.
        
        Attributes:
            _event (AIO_Event): An event object to signal when the future is 
                done.
            _value (Optional[_T]): The result of the operation, if available.
            _exception (Optional[Exception]): The exception raised during the 
                operation, if any.
        
        """
        self._event: AIO_Event = AIO_Event()
        self._value: Optional[T] = None
        self._exception: Optional[Exception] = None
        self._callbacks: List[Callable[[AIO_Future], None]] = []
    
    def done(self) -> bool:
        """Check if the future is ready.
        
        Returns:
            bool: True if the future is done, False otherwise.
        
        """
        return self._event.is_set()
    
    def wait(self) -> bool:
        """Wait until the future is ready.
        
        This method blocks until the future is done.
        """
        return self._event.wait()

    def result(self) -> T:
        """Return the result if the future is done, otherwise raise an exception.
        
        Raises:
            RuntimeError: If the future is not done.
            Exception: If the future raised an exception.
        
        Returns:
            _T: The result of the operation.
        
        """
        if not self.done():
            raise RuntimeError("Result not ready yet")
        if self._exception is not None:
            raise self._exception
        return self._value
    
    def exception(self) -> Optional[Exception]:
        """Return the exception if the future is done, otherwise None.
        
        Raises:
            RuntimeError: If the future is not done.
        
        Returns:
            Optional[Exception]: The exception raised during the operation, if any.
        
        """
        if not self.done():
            raise RuntimeError("Result not ready yet")
        return self._exception
    
    def set_result(self, value: Any) -> None:
        """Store the result and wake any waiters.
        
        This method is called when the operation is completed successfully.
        
        Args:
            value (Any): The result of the operation.
        
        Raises:
            RuntimeError: If the result is already set.
        
        """
        if self._event.is_set():
            raise RuntimeError("Result already set")
        # 1) store the value  
        self._value = value  
        # 2) signal the event  
        self._event.set()
    
    def set_exception(self, exception: Exception) -> None:
        """Store the exception and wake any waiters.
        
        This method is called when the operation raises an exception.
        
        Args:
            exception (Exception): The exception raised during the operation.
        
        Raises:
            RuntimeError: If the result is already set.
        
        """
        if self._event.is_set():
            raise RuntimeError("Result already set")
        # 1) store the exception
        self._exception = exception
        # 2) signal the event
        self._event.set()
    
    def __await__(self) -> T:
        """Asynchronously wait until the future is ready.
        
        This method is called when the future is awaited.
        It returns an awaitable object that will yield when the future is done.
        This allows the future to be used in an async context.
        
        Returns:
            _T: The result of the operation.
        
        """
        yield from self._event.__await__()
        return self.result()

    def add_done_callback(self, fn: Callable[['AIO_Future'], None]) -> None:
        """Add a callback to be called when the future is done.
        
        Args:
            fn (Callable[[AIO_Future], None]): The callback function to be called.
        
        """
        self._callbacks.append(fn)
    
    def remove_done_callback(self, fn: Callable[['AIO_Future'], None]) -> None:
        """Remove a callback from the list of callbacks.
        
        Args:
            fn (Callable[[AIO_Future], None]): The callback function to be removed.
        
        """
        self._callbacks.remove(fn)
