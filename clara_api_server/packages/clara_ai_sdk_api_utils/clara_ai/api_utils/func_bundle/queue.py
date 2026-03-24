from asyncio import Event as AsyncioEvent
from threading import Event as ThreadingEvent

from aiologic import CapacityLimiter
from beartype import beartype
from beartype.typing import Optional, Union

from clara_ai.api_utils.func_bundle.bundle import FuncBundle
from clara_ai.api_utils.logging import get_named_logger
from clara_ai.api_utils.synchronize.aio import (
    AIO_Condition,
    AIO_Event,
    AIO_Future,
    AIO_PriorityQueue,
    AIO_REvent,
)

AnyEvent = Union[AIO_Event, AIO_REvent, AsyncioEvent, ThreadingEvent]

__all__ = [
    'FuncBundleTaskWithPriority',
    'FuncBundleTaskQueue',
]

@beartype
class FuncBundleTaskWithPriority:
    """A class that represents a task with a priority."""

    def __init__(
            self,
            future: AIO_Future,
            func_bundle: FuncBundle,
            priority: Optional[int] = None,
            limiter: Optional[CapacityLimiter] = None,
        ) -> None:
        """Initialize the FuncBundleTaskWithPriority.

        Parameters
        ----------
        future : AIO_Future
            The future to assign the result to.
        func_bundle : FuncBundle
            The function bundle to run.
        priority : int
            The priority of the task.
        limiter : CapacityLimiter
            The hierarchical capacity limiter to use for the task.

        """
        self.priority: Optional[int] = priority
        self.future: AIO_Future = future
        self.func_bundle: FuncBundle = func_bundle
        self.limiter: Optional[CapacityLimiter] = limiter

    def __lt__(self, other: 'FuncBundleTaskWithPriority') -> bool:
        """Compare two tasks by priority.

        Parameters
        ----------
        other : FuncBundleTaskWithPriority
            The other task to compare with.

        Returns
        -------
        bool:
            True if this task has a lower priority than the other task.

        """
        if self.priority is None:
            return False
        if other.priority is None:
            return True
        return self.priority < other.priority

    def __eq__(self, other: 'FuncBundleTaskWithPriority') -> bool:
        """Check if two tasks are equal by priority.

        Parameters
        ----------
        other : FuncBundleTaskWithPriority
            The other task to compare with.

        Returns
        -------
        bool:
            True if this task has the same priority as the other task.

        """
        if self.priority is None and other.priority is None:
            return True
        if self.priority is None or other.priority is None:
            return False
        return self.priority == other.priority


@beartype
class FuncBundleTaskQueue:
    """Worker pool task queue."""

    def __init__(
            self,
            external_work_stop_event: Optional[AnyEvent] = None,
        ) -> None:
        import logging
        self._logger, self._handler = get_named_logger(
            logger_name="FuncBundleTaskQueue",
            log_level=logging.INFO,
        )
        self._pause_work_event: AIO_REvent = AIO_REvent()
        self._external_work_stop_event: Optional[Union[AIO_Event, AIO_REvent]]
        self._external_work_stop_event = external_work_stop_event
        self._task_queue: AIO_PriorityQueue = (
            AIO_PriorityQueue()
        )
        self._task_queue_cond: AIO_Condition = AIO_Condition()

    def work_is_stopped(self) -> bool:
        """Check if work is stopped."""
        self._logger.debug("Checking if work is stopped.")
        if self._external_work_stop_event is not None:
            return self._external_work_stop_event.is_set()
        return False

    def work_is_paused(self) -> bool:
        """Check if work is paused.."""
        self._logger.debug("Checking if work is paused.")
        return self._pause_work_event.is_set()

    def work_is_stopped_or_paused(self) -> bool:
        """Check if work is stopped or paused."""
        self._logger.debug("Checking if work is stopped or paused.")
        return (
            self.work_is_stopped()
            or
            self.work_is_paused()
        )

    def put(
            self, 
            fb: FuncBundle, 
            priority: Optional[int] = None,
            limiter: Optional[CapacityLimiter] = None,
        ) -> AIO_Future:
        """Add work to the queue."""
        self._logger.debug("Putting task into queue.")
        fut = AIO_Future()
        task = FuncBundleTaskWithPriority(
            future=fut,
            func_bundle=fb,
            priority=priority,
            limiter=limiter,
        )
        with self._task_queue_cond:
            self._task_queue.green_put(task)
            self._task_queue_cond.notify_all()
        return fut

    async def async_put(
            self, 
            fb: FuncBundle, 
            priority: Optional[int] = None,
            limiter: Optional[CapacityLimiter] = None,
        ) -> AIO_Future:
        """Add work to the queue."""
        self._logger.debug("Async Putting task into queue.")
        fut = AIO_Future()
        task = FuncBundleTaskWithPriority(
            future=fut,
            func_bundle=fb,
            priority=priority,
            limiter=limiter,
        )
        async with self._task_queue_cond:
            await self._task_queue.async_put(task)
            self._task_queue_cond.notify_all()
        return fut

    def can_get_work(self) -> bool:
        """Check if work can be taken from the queue."""
        self._logger.debug("Checking if work can be taken from the queue.")
        if self.work_is_stopped_or_paused():
            return False
        return bool(self._task_queue)

    def get(self) -> FuncBundleTaskWithPriority:
        """Get work from the queue."""
        self._logger.debug("Getting work from the queue.")
        if not self.can_get_work():
            raise RuntimeError("Cannot get work from the queue right now.")
        # Get the task from the queue
        task: FuncBundleTaskWithPriority = self._task_queue.green_get()
        return task

    async def async_get(self) -> FuncBundleTaskWithPriority:
        """Get work from the queue."""
        self._logger.debug("Async Getting work from the queue.")
        if not self.can_get_work():
            raise RuntimeError("Cannot get work from the queue right now.")
        # Get the task from the queue
        task: FuncBundleTaskWithPriority = await self._task_queue.async_get()
        return task

    def has_work(self) -> bool:
        """Check if there is work in the queue."""
        self._logger.debug("Checking in there is work in the queue.")
        return bool(self._task_queue)

    def empty(self) -> bool:
        """Check if the queue is empty."""
        self._logger.debug("Checking in the queue is empty.")
        return not bool(self._task_queue)

    def pause_work(self) -> None:
        """Pause work."""
        self._logger.debug("Pause the queue.")
        if self._pause_work_event.is_set():
            return
        self._pause_work_event.set()

    def resume_work(self) -> None:
        """Resume work."""
        self._logger.debug("Resume the queue.")
        if not self._pause_work_event.is_set():
            return
        self._pause_work_event.clear()

    def wait_for_work(self) -> None:
        """Wait for work to be added to the queue."""
        self._logger.debug("Waiting for work.")
        if self.work_is_stopped_or_paused():
            return
        with self._task_queue_cond:
            if self.has_work():
                self._logger.debug("Work is available, skipping sleep.")
                return
            self._logger.debug("Sleeping for work.")
            self._task_queue_cond.wait()

    async def async_wait_for_work(self) -> None:
        """Wait for work to be added to the queue."""
        self._logger.debug("Async Waiting for work.")
        if self.work_is_stopped_or_paused():
            return
        async with self._task_queue_cond:
            if self.has_work():
                self._logger.debug("Async Work is available, skipping sleep.")
                return
            self._logger.debug("Async Sleeping for work.")
            await self._task_queue_cond

    def wake_waiters(self) -> None:
        """Wake waiters."""
        self._logger.debug("Wake waiters.")
        self._task_queue_cond.notify_all()

    def boot_workers(self) -> None:
        """Boot workers."""
        self._logger.debug("Boot workers.")
        self.pause_work()
        self.wake_waiters()
