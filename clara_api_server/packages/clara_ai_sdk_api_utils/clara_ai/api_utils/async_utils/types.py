import inspect
from asyncio import Future, Task
from concurrent.futures import (
    Future as SyncFuture,
)
from concurrent.futures import (
    ProcessPoolExecutor,
    ThreadPoolExecutor,
)

from aiomisc import (
    ProcessPoolExecutor as AsyncProcessPoolExecutor,
)
from aiomisc import (
    ThreadPoolExecutor as AsyncThreadPoolExecutor,
)
from beartype.door import is_bearable, is_subhint
from beartype.typing import (
    Annotated,
    Any,
    Awaitable,
    Callable,
    Coroutine,
    TypeVar,
    Union,
)
from beartype.vale import Is

T = TypeVar("T")
C = TypeVar("C", bound=Callable[..., T])

def is_asyc_awaitable_type(object: Any) -> bool:
    """Check if the object is an async awaitable type."""
    return (
        inspect.iscoroutine(object)
        or
        inspect.isawaitable(object)
    )

def is_callable_returns_awaitable(
    object: Any,
) -> bool:
    """Check if the object is a callable that returns an awaitable."""
    if not callable(object):
        return False
    return_annot = inspect.signature(object).return_annotation
    return (
        inspect.iscoroutinefunction(object)
        or
        inspect.isasyncgen(object)
        or
        inspect.isasyncgenfunction(object)
        or
        is_subhint(Awaitable, return_annot)
    )


SyncFuture_T = SyncFuture[T]
Coroutine_T = Coroutine[Any, Any, T]
Future_T = Future[T]
Task_T = Task[T]
Awaitable_T = Awaitable[T]

Callable_T = Callable[..., T]
AsyncAwaitable = Union[Awaitable[Any], Coroutine[Any], Task[Any], Future[Any]]
AsyncAwaitable_T = Union[Awaitable_T, Coroutine_T, Task_T, Future_T]
NotAsyncAwaitable = Annotated[T, Is[lambda obj: not is_subhint(obj, AsyncAwaitable)]]

Submitable_Produces_T = Union[
    SyncFuture_T,
    Callable_T,
    AsyncAwaitable_T,
]

IsSyncFuture = Annotated[T, Is[lambda obj: is_bearable(obj, SyncFuture)]]
IsCoroutine_T = Annotated[Coroutine_T, Is[lambda obj: inspect.iscoroutine(obj)]]
IsAsyncAwaitable = Annotated[T, Is[lambda obj: is_asyc_awaitable_type(obj)]]
IsNotAsyncAwaitable_T = Annotated[T, Is[lambda obj: not is_asyc_awaitable_type(obj)]]
IsCallableReturnsAwaitable_T = Annotated[C, Is[lambda obj: is_callable_returns_awaitable(obj)]]
IsCallableReturnsNotAwaitable_T = Annotated[C, Is[lambda obj: callable(obj) and not is_callable_returns_awaitable(obj)]]

AsyncCallable_T = Callable[..., Coroutine_T]
ReturnsAwaitable_T = Callable[..., AsyncAwaitable_T]
SyncCallable_T = Callable[..., NotAsyncAwaitable]

AsyncExecutor = Union[AsyncThreadPoolExecutor, AsyncProcessPoolExecutor]
SyncExecutor = Union[ThreadPoolExecutor, ProcessPoolExecutor]
AnyExecutor = Union[AsyncExecutor, SyncExecutor]

