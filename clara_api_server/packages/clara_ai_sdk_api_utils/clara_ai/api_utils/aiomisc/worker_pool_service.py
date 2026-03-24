import concurrent
import concurrent.futures
import time
from asyncio.futures import Future as AsyncFuture
from concurrent.futures import Future as SyncFuture
from contextlib import AsyncExitStack, asynccontextmanager, contextmanager
from enum import StrEnum
from threading import Thread
import anyio
import anyio.abc
import anyio.from_thread
import anyio.to_thread
import dill
import psutil
from aiologic import Barrier
from aiomisc.worker_pool import WorkerPool
from beartype import beartype
from beartype.typing import Any, Callable, Iterator, cast
from multiprocess import get_context  # type: ignore
from multiprocess.connection import Connection, wait
from multiprocess.context import SpawnContext
from pebble import asynchronous
from pebble.common.types import FutureType, ProcessFuture
from pebble.pool import ProcessPool, ThreadPool

from clara_ai.api_utils.aiomisc.app_context_service import (
    BaseAsyncApplicationContextService,
)
from clara_ai.api_utils.func_bundle.bundle import AsyncFuncBundle, FuncBundle
from clara_ai.api_utils.func_bundle.callback import FutureDoneCallBack
from clara_ai.api_utils.synchronize.aio import AIO_Future
from clara_ai.api_utils.logging import get_named_logger



__all__ = [
    "WorkerPoolService",
    "TaskType"
]


logger, handler = get_named_logger("worker_pool_service")


class TaskType(StrEnum):
    """Task type enum."""

    PROCESS = "process"
    THREAD = "thread"
    BACKGROUND = "background"


CURRENT_WORKERPOOL_SERVICE: "WorkerPoolService | None" = None


def get_cpu_count() -> int:
    """Get the number of logical CPUs available."""
    result: int | None
    result = psutil.cpu_count(logical=True)
    if result is None:
        raise RuntimeError("Failed to get the number of logical CPUs.")
    return result


@beartype
class WorkerPoolService(BaseAsyncApplicationContextService):
    """Worker pool module state manager."""

    def __init__(
            self,
            *args: Any,
            ready_barrier: Barrier,
            **kwargs: Any
        ) -> None:
        """Initialize the singleton instance of WorkerPoolModuleState.

        Args:
            ready_barrier (Barrier): The barrier to be used for synchronization.

        """
        super().__init__(*args, **kwargs)
        self._ready_barrier: Barrier = ready_barrier
    
    def _execute_func_bundle_in_thread(
        self,
        fb: FuncBundle,
    ) -> SyncFuture:
        future = SyncFuture()

        def _thread() -> None:
            try:
                result = fb.run_remotely()
            except BaseException as e:
                if not future.done():
                    future.set_exception(e)
            else:
                if not future.done():
                    if isinstance(result, BaseException):
                        future.set_exception(result)
                    else:
                        future.set_result(result)

        t = Thread(target=_thread, daemon=True)
        t.start()

        return future
    
    def _execute_func_bundle_in_process(
        self,
        fb: FuncBundle,
        timeout: int = 3600  # 1 hour in seconds
    ) -> SyncFuture:
        ctx: SpawnContext = get_context("spawn")
        recv_end, send_end = ctx.Pipe(duplex=False)
        
        def put_obj_into_pipe(
            o: Any,
            conn: Connection,
        ) -> None:
            from openai import OpenAIError
            if isinstance(o, OpenAIError):
                # APIStatusError is not pickleable, so we convert it to a string
                o = RuntimeError(f"OpenAI {type(o).__name__}: {o}")
            if isinstance(o, BaseException):
                case_str = "exception"
            else:
                case_str = "result"
            try:
                conn.send((case_str, o))
            except BaseException as e:
                new_e = RuntimeError(
                    f"Failed to send {(case_str, o)} through pipe: {e}"
                )
                conn.send(("exception", new_e))

        def get_from_pipe(conn: Connection) -> tuple[bool, Any]:
            kind, result = conn.recv()
            if kind == "exception":
                return False, result
            elif kind == "result":
                return True, result
            else:
                raise ValueError(f"Unknown result kind: {kind}")

        future = SyncFuture()

        def _child(
            pickled_fb: bytes,
            conn: Connection,
        ) -> None:
            try:
                fb_param: FuncBundle = dill.loads(pickled_fb)
                result = fb_param.run_remotely()
                put_obj_into_pipe(result, conn)
            except BaseException as e:
                put_obj_into_pipe(e, conn)
            finally:
                conn.close()

        p = ctx.Process(
            target=_child, 
            args=(dill.dumps(fb), send_end), 
            daemon=True
        )
        p.start()
        send_end.close()  # close the send end in the parent process
        
        def _monitor() -> None:
            try:
                if not wait([recv_end], timeout=timeout):
                    # no data in time
                    raise TimeoutError(
                        f"Process timed out after {timeout}s"
                    )
                ok, result = get_from_pipe(recv_end)
                if not future.done():
                    if not ok:
                        logger.warning(
                            f"Process {p.pid} returned an exception: {result}"
                        )
                        future.set_exception(result)
                    else:
                        future.set_result(result)
            except EOFError:
                # child died without sending anything
                if not future.done():
                    logger.warning(
                        f"Process {p.pid} died without sending any data."
                    )
                    future.set_exception(
                        RuntimeError(
                            f"Worker {p.pid} died without sending any data."
                        )
                    )
            except BaseException as exc:
                logger.exception(
                    f"An base-exception error occurred while monitoring process {p.pid}: {exc}",
                    exc_info=exc,
                )
                if not future.done():
                    future.set_exception(exc)
            finally:
                recv_end.close()
                p.terminate()
                p.join(2)
                if p.is_alive():
                    p.kill()
                    p.join()
                p.close()
        t = Thread(target=_monitor, daemon=True)
        t.start()

        return future

    def submit_func_bundle(
        self,
        fb: FuncBundle,
        task_type: TaskType = TaskType.BACKGROUND,
        timeout: int | None = None,
    ) -> AIO_Future:
        from beartype.door import is_bearable
        if task_type == TaskType.BACKGROUND:
            if timeout is not None:
                self.logger.warning(
                    "Timeout is ignored for background tasks."
                )
            self.logger.info("Submitting task to background thread")
            if not is_bearable(fb, AsyncFuncBundle):
                afb = AsyncFuncBundle(
                    func=anyio.to_thread.run_sync,
                    args=(fb,),
                )
            else:
                afb = fb
            sync_future = self.portal.start_task_soon(
                func=afb.run_shielded
            )
            future = AIO_Future()
            sync_future.add_done_callback(
                FutureDoneCallBack(future=future)
            )
        elif task_type == TaskType.PROCESS:
            self.logger.info("Submitting task to process pool")
            if timeout is None:
                timeout = 3600  # 1 hour in seconds
            future = AIO_Future()
            pfut = self._execute_func_bundle_in_process(fb, timeout=timeout)
            pfut = cast(concurrent.futures.Future, pfut)
            pfut.add_done_callback(
                FutureDoneCallBack(future=future)
            )
        elif task_type == TaskType.THREAD:
            self.logger.info("Submitting task to thread pool")
            if timeout is not None:
                self.logger.warning(
                    "Timeout is ignored for thread tasks."
                )
            future = AIO_Future()
            tfut = self._execute_func_bundle_in_thread(fb)
            tfut = cast(concurrent.futures.Future, tfut)
            tfut.add_done_callback(
                FutureDoneCallBack(future=future)
            )
        else:
            raise ValueError(f"Invalid task type: {task_type}")
        return future

    async def _initialize(self) -> Any:
        """Start the service.

        This function is used to start the service. It is used to start the
        worker pool.

        Returns:
            None

        """
        global CURRENT_WORKERPOOL_SERVICE
        try:
            await super()._initialize()
            self.module_initialize_event.set()
            CURRENT_WORKERPOOL_SERVICE = self
        except Exception as e:
            self.logger.error(
                "Worker Pool Service failed to start.",
                exc_info=e,
            )

    async def _post_start(self) -> None:
        """Post start tasks.

        This method is called after the service is started. It should be
        overridden by subclasses to perform any post-start tasks.

        """
        self.logger.info("Waiting at ready barrier (waiter # 3)")
        await self._ready_barrier  # 3

    async def _cleanup(self, exception: Exception | None = None) -> Any:
        """Stop the service.

        This function is used to stop the service. It is used to stop the
        worker pool.

        Returns:
            None

        """
        global CURRENT_WORKERPOOL_SERVICE
        try:
            CURRENT_WORKERPOOL_SERVICE = None
            self.stop_event.set()
            await super()._cleanup()
        except Exception as e:
            self.logger.error(
                "Worker Pool Service failed to stop cleanly.",
                exc_info=e,
            )

    @classmethod
    def get_current_worker_pool_service(
        cls,
    ) -> "WorkerPoolService | None":
        """Get the current worker pool service.

        Returns:
            WorkerPoolModuleService: The current worker pool service.

        """
        return CURRENT_WORKERPOOL_SERVICE

