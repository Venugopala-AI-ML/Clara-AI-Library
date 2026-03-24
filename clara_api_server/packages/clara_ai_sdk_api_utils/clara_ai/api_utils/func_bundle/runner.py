import asyncio
from abc import ABC, abstractmethod

from aiologic import (
    CapacityLimiter,
)
from beartype import beartype
from beartype.typing import Optional

from clara_ai.api_utils.func_bundle.callback import FutureDoneCallBack
from clara_ai.api_utils.func_bundle.queue import FuncBundleTaskWithPriority
from clara_ai.api_utils.synchronize.protocols import (
    FutureLike,
)

__all__ = [
    'FuncBundleRunner',
    'FuncBundleAsyncioRunner',
]


@beartype
class FuncBundleRunner(ABC):
    
    @abstractmethod
    def __init__(
            self,
            task: FuncBundleTaskWithPriority
        ) -> None:
        """Initialize the FuncBundleRunner.

        Parameters
        ----------
        task: FuncBundleTaskWithPriority

        """
        self._task: FuncBundleTaskWithPriority = task

    @abstractmethod
    async def __call__(
            self,
        ) -> None:
        ...


@beartype
class ReleaseLimiterCallback:
    def __init__(
            self, 
            limiter: CapacityLimiter, 
            borrower: Optional[object] = None
        ) -> None:
        self._limiter: CapacityLimiter = limiter
        self._borrower: Optional[object] = borrower
    
    def __call__(self, _: FutureLike) -> None:
        if self._borrower is not None:
            self._limiter.green_release_on_behalf_of(
                borrower=self._borrower
            )
        else:
            self._limiter.green_release()

@beartype
class FuncBundleAsyncioRunner(FuncBundleRunner):
    """A class that runs a function bundle in a an async context."""

    def __init__(
            self,
            loop: asyncio.AbstractEventLoop,
            task: FuncBundleTaskWithPriority
        ) -> None:
        """Initialize the FuncBundleAsyncioRunner.

        Parameters
        ----------
        loop : asyncio.AbstractEventLoop
            The asyncio loop to run the function bundle in.
        task : FuncBundleTaskWithPriority
            The task to run in the function bundle.

        """
        super().__init__(
            task=task
        )
        self._loop: asyncio.AbstractEventLoop = loop

    async def __call__(
            self,
        ) -> None:
        """Run the Asyncio function bundle.
        
        This method runs the function bundle in the event loop.
        
        """
        if self._task.limiter is not None:
            await self._task.limiter.async_acquire()
        if self._task.func_bundle.is_async:
            async_fut = asyncio.ensure_future(
                coro_or_future=self._task.func_bundle(), 
                loop=self._loop
            )
        else:
            async_fut: asyncio.Future = self._loop.run_in_executor(
                executor=None,
                func=self._task.func_bundle,
            )
        async_fut.add_done_callback(
            FutureDoneCallBack(future=self._task.future)
        )
        if self._task.limiter is not None:
            async_fut.add_done_callback(
                ReleaseLimiterCallback(
                    limiter=self._task.limiter
                )
            )
