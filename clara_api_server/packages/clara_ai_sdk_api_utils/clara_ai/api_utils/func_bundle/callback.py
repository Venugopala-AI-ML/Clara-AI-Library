import anyio
import asyncio

from beartype import beartype

from clara_ai.api_utils.synchronize.aio import AIO_Future
from clara_ai.api_utils.synchronize.protocols import FutureLike

__all__ = [
    "FutureDoneCallBack",
]


@beartype
class FutureDoneCallBack:
    """A class that represents a callback for an asyncio Future done event."""

    def __init__(self, future: AIO_Future) -> None:
        """Initialize the AioFutureDoneCallBack.

        Parameters
        ----------
        future : AIO_Future
            The asyncio Future to be monitored.

        """
        self._future = future

    def __call__(self, future: FutureLike) -> None:
        """Set the referenced AIO Future to have the asyncio future's result.

        Parameters
        ----------
        future : asyncio.Future
            The asyncio Future that has completed.

        """
        if future.cancelled():
            self._future.set_exception(
                RuntimeError("The future was cancelled.")
            )
        else:
            e = future.exception()
            if e is not None:
                self._future.set_exception(e)
            else:
                result = future.result()
                if isinstance(result, Exception):
                    self._future.set_exception(result)
                elif isinstance(result, asyncio.CancelledError):
                    self._future.set_exception(
                        RuntimeError("The future was cancelled.")
                    )
                elif isinstance(result, BaseException):
                    self._future.set_exception(
                        RuntimeError(
                            "The future raised a BaseException: "
                            f"{type(result).__name__}; msg:{result}.")
                    )
                else:
                    self._future.set_result(result)
