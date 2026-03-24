import asyncio
from multiprocessing.managers import (
    EventProxy as MP_EventProxy,
)
from multiprocessing.managers import (
    ListProxy as MP_ListProxy,
)
from multiprocessing.managers import (
    SyncManager as MP_SyncManager,
)

from beartype.typing import Any, Generic, Optional, TypeVar, Union
from multiprocess.managers import (
    EventProxy as MP_Dill_EventProxy,
)
from multiprocess.managers import (
    ListProxy as MP_Dill_ListProxy,
)
from multiprocess.managers import (
    SyncManager as MP_Dill_SyncManager,
)

T = TypeVar("T")
MP_Any_EventProxy = TypeVar(
    "MP_Any_EventProxy", bound=Union[MP_EventProxy, MP_Dill_EventProxy]
)
MP_Any_ListProxy = TypeVar(
    "MP_Any_ListProxy", bound=Union[MP_ListProxy, MP_Dill_ListProxy]
)
MP_Any_SyncManager = TypeVar(
    "MP_Any_SyncManager",
    bound=Union[MP_SyncManager, MP_Dill_SyncManager],
)


class MultiProcessingFuture(Generic[MP_Any_EventProxy, MP_Any_ListProxy]):
    """A Future object encapsulates the result of an asynchronous operation."""

    def __init__(self, manager: MP_SyncManager):
        self._event: MP_Any_EventProxy = manager.Event()
        self._value: MP_Any_ListProxy = manager.list()

        self._value.append(None)  # The Value
        self._value.append(None)  # The Exception
    
    def done(self) -> bool:
        """Check if the future is ready."""
        return self._event.is_set()
    
    def wait(self) -> bool:
        """Wait until the future is ready."""
        return self._event.wait()

    def result(self) -> Any:
        if not self.done():
            raise RuntimeError("Result not ready yet")
        if self._value[1] is not None:
            raise self._value[1]
        return self._value[0]
    
    def exception(self) -> Optional[BaseException]:
        if not self.done():
            raise RuntimeError("Result not ready yet")
        return self._value[1]
    
    def set_result(self, value: Any) -> None:
        """Store the result and wake any waiters."""
        if self.done():
            raise RuntimeError("Result already set")
        # 1) store the value  
        self._value[0] = value  
        # 2) signal the event  
        self._event.set()
    
    def set_exception(self, exception: BaseException) -> None:
        """Store the exception and wake any waiters."""
        if self.done():
            raise RuntimeError("Result already set")
        # 1) store the exception
        self._value[1] = exception
        # 2) signal the event
        self._event.set()
    
    def __await__(self) -> T:
        """Asynchronously wait until the future is ready."""
        coro = asyncio.to_thread(
            self.wait
        )
        yield from coro.__await__()
        return self.result()
