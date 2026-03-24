"""The Async Module provides a set of asynchronous synchronization primitives.

These primitives and utilities are for use in Python's asyncio framework. 
It includes classes for barriers, semaphores, condition variables, events, 
locks, queues, and tasks, as well as functions to check if an object is a 
coroutine or a coroutine function. It is important to note that this module 
is designed to be used with Python 3.7 and above, as it relies on the asyncio 
library and its features.
"""
from asyncio.coroutines import iscoroutine, iscoroutinefunction
from asyncio.futures import Future as AsyncFuture
from asyncio.locks import (
    Barrier as AsyncBarrier,
)
from asyncio.locks import (
    BoundedSemaphore as AsyncBoundedSemaphore,
)
from asyncio.locks import (
    Condition as AsyncCondition,
)
from asyncio.locks import (
    Event as AsyncEvent,
)
from asyncio.locks import (
    Lock as AsyncLock,
)
from asyncio.locks import (
    Semaphore as AsyncSemaphore,
)
from asyncio.queues import (
    LifoQueue as AsyncLifoQueue,
)
from asyncio.queues import (
    PriorityQueue as AsyncPriorityQueue,
)
from asyncio.queues import (
    Queue as AsyncQueue,
)
from asyncio.tasks import Task as AsyncTask

__all__ = [
    "AsyncBarrier",
    "AsyncBoundedSemaphore",
    "AsyncCondition",
    "AsyncEvent",
    "AsyncFuture",
    "AsyncLifoQueue",
    "AsyncLock",
    "AsyncPriorityQueue",
    "AsyncQueue",
    "AsyncSemaphore",
    "AsyncTask",
    "iscoroutine",
    "iscoroutinefunction",
]
