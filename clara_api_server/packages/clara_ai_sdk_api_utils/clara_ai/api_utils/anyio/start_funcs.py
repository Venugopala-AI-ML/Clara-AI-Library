import asyncio
from concurrent.futures import Future as SyncFuture
from contextlib import contextmanager

import anyio
import anyio.abc
import anyio.from_thread
import anyio.lowlevel
from aioresult import ResultCapture
from beartype.typing import (
    Annotated,
    Any,
    Awaitable,
    Callable,
    Dict,
    Generator,
    Iterable,
    Optional,
    ParamSpec,
    Tuple,
    TypeVar,
)
from beartype.vale import IsInstance

from clara_ai.api_utils.anyio.async_vars import (
    AsyncInfo,
    _async_info,
    _async_registry,
)
from clara_ai.api_utils.func_bundle.bundle import FuncBundle
from clara_ai.api_utils.synchronize.aio import AIO_Future

P = ParamSpec("P")
R = TypeVar("R")
Callable_PR = Callable[P, R]
Callable_PR_NOT_FB = Annotated[Callable_PR, ~IsInstance[FuncBundle]]
AsyncCallable_PR = Callable[P, Awaitable[R]]


async def bind_resultcap_to_future(future: AIO_Future, result_cap: ResultCapture) -> None:
    """Bind a ResultCapture to a future.

    This function is designed to be used within a task group and will
    create a future that will be set with the result of the function. If an
    Exception occurs during the execution of the function, it will be set
    as an exception in the future.

    Args:
        future (AIO_Future): The future to bind.
        result_cap (ResultCapture): The ResultCapture to bind to the future.

    """
    try:
        result = await result_cap.wait_done()
        future.set_result(result)
    except Exception as e:
        future.set_exception(e)

@contextmanager
def run_async_main(
    func: Callable[P, Awaitable[R]],
    *args: Any,
    backend: str = "asyncio",
    backend_options: Optional[Dict[str, Any]] = None,
    **kwargs: Dict[str, Any]
) -> Generator[
    Tuple[
        anyio.abc.BlockingPortal,
        anyio.abc.TaskGroup,
        Optional[asyncio.AbstractEventLoop],
        SyncFuture[R]
    ], None, None]:
    """Set up and tear down an anyio event loop in a thread.

    Auto-registers loop and provides portal, task group, and loop handle.
    """
    import threading
    from functools import partial
    pfunc = partial(func, *args, **kwargs)
    # Start the anyio event loop in this thread
    portal: anyio.abc.BlockingPortal
    with anyio.from_thread.start_blocking_portal(
        backend=backend,
        backend_options=backend_options
    ) as portal:
        # Create a new task group inside this loop
        tg_cm: anyio.abc.TaskGroup = portal.call(anyio.create_task_group)
        with portal.wrap_async_context_manager(tg_cm) as tg:
            try:
                loop = asyncio.get_running_loop()
            except RuntimeError:
                loop = None
            thread_ident = threading.get_ident()
            # Register the loop context
            async_info: AsyncInfo = AsyncInfo(
                thread_ident=thread_ident,
                portal=portal,
                task_group=tg,
                loop=loop,
            )
            _async_registry[thread_ident] = async_info
            token = _async_info.set(async_info)

            try:
                future = portal.start_task_soon(pfunc)
                yield (portal, tg, loop, future)
                future.result()
            finally:
                # Cleanup
                _async_registry.pop(thread_ident, None)
                _async_info.reset(token=token)
                portal.call(tg.cancel_scope.cancel)


def run_remote_sync_main(
        func: Callable[P, R], 
        *args: Any,
        backend: str = "asyncio",
        callbacks: Optional[Iterable[Callable[[SyncFuture], None]]] = None,
        **kwargs: Dict[str, Any]
    ) -> R:
    """Run a synchronous function in the main thread.

    This function is designed to be used within a task group and will
    create a future that will be set with the result of the function. If an
    Exception occurs during the execution of the function, it will be set
    as an exception in the future.

    Args:
        func (Callable[P, R]): The function to be executed.
        args (Any): Positional arguments to pass to the function.
        kwargs (Dict[str, Any]): Keyword arguments to pass to the function.

    Returns:
        R: The result of the function execution.

    """
    future: SyncFuture
    portal: anyio.abc.BlockingPortal
    tg: anyio.abc.TaskGroup
    loop: Optional[asyncio.AbstractEventLoop]
    with run_async_main(
        func,
        *args,
        **kwargs,
        backend=backend,
        backend_options={"loop": asyncio.get_event_loop()},
    ) as (portal, tg, loop, future):
        for callback in callbacks or []:
            future.add_done_callback(callback)
        return future.result()
    