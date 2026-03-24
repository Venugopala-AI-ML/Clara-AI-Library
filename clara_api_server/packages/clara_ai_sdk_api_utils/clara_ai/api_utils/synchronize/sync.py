"""The Sync Module provides a set of synchronous synchronization primitives.

These are the standard synchronization primitives provided by Python's threading
library. It includes classes for barriers, semaphores, condition variables,
events, locks, and reentrant locks. These primitives are used for thread
synchronization and coordination in multi-threaded programs. The classes
provided in this module are designed to be used with Python 3.7 and above, as
they rely on the threading library and its features. 
"""
from concurrent.futures import Future as SyncFuture
from threading import (
    Barrier as SyncBarrier,
)
from threading import (
    BoundedSemaphore as SyncBoundedSemaphore,
)
from threading import (
    Condition as SyncCondition,
)
from threading import (
    Event as SyncEvent,
)
from threading import (
    Lock as SyncLock,
)
from threading import (
    RLock as SyncRLock,
)
from threading import (
    Semaphore as SyncSemaphore,
)

__all__ = [
    "SyncFuture",
    "SyncBarrier",
    "SyncBoundedSemaphore",
    "SyncCondition",
    "SyncEvent",
    "SyncLock",
    "SyncRLock",
    "SyncSemaphore"
]
