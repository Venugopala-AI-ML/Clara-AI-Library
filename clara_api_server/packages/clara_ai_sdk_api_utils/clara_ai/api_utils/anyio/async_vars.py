import asyncio

import anyio
import anyio.abc
import anyio.lowlevel
from beartype.typing import Dict, Optional, Union

from clara_ai.api_utils.missing_type import MISSING, MissingType
from clara_ai.datamodels.pydantic.data_model import BaseClaraAiDataModel


class AsyncInfo(BaseClaraAiDataModel):
    """AsyncInfo that holds information about the async context.
    
    Attributes:
        thread_ident (int): The thread identifier.
        portal (anyio.abc.BlockingPortal): The blocking portal for the async context.
        task_group (anyio.abc.TaskGroup): The task group for the async context.
        loop (Optional[asyncio.AbstractEventLoop]): The event loop for the async context.
    
    """

    thread_ident: int
    portal: anyio.abc.BlockingPortal
    task_group: anyio.abc.TaskGroup
    loop: Optional[asyncio.AbstractEventLoop] = None


_async_registry: Dict[int, AsyncInfo] = {}
_async_info: anyio.lowlevel.RunVar[Union[AsyncInfo, MissingType]] = (
    anyio.lowlevel.RunVar("_async_info", default=MISSING)
)


def get_current_async_info() -> Optional[AsyncInfo]:
    return _async_info.get()


def get_registered_async_info(
    thread_ident: int
) -> Optional[Union[AsyncInfo, MissingType]]:
    return _async_registry.get(thread_ident, MISSING)
