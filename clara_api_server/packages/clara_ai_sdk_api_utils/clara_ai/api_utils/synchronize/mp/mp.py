"""The mp Module provides a set of multiprocessing synchronization primitives.

It also provides a set of types and proxies for shared objects and queues that 
can be used in a multiprocessing context. These primitives and utilities are 
for use in Python's multiprocessing framework. It includes classes for 
barriers, semaphores, condition variables, events, locks, queues, and shared 
memory. It is important to note that this module is designed to be used with 
Python 3.7 and above, as it relies on the multiprocessing library and its 
features. 

"""
from multiprocessing.connection import (
    Pipe as MP_Pipe,
)
from multiprocessing.managers import (
    AcquirerProxy as MP_AcquirerProxy,
)
from multiprocessing.managers import (
    BarrierProxy as MP_BarrierProxy,
)
from multiprocessing.managers import (
    BaseManager as MP_BaseManager,
)
from multiprocessing.managers import (
    BaseProxy as MP_BaseProxy,
)
from multiprocessing.managers import (
    ConditionProxy as MP_ConditionProxy,
)
from multiprocessing.managers import (
    DictProxy as MP_DictProxy,
)
from multiprocessing.managers import (
    EventProxy as MP_EventProxy,
)
from multiprocessing.managers import (
    IteratorProxy as MP_IteratorProxy,
)
from multiprocessing.managers import (
    ListProxy as MP_ListProxy,
)
from multiprocessing.managers import (
    Namespace as MP_Namespace,
)
from multiprocessing.managers import (
    NamespaceProxy as MP_NamespaceProxy,
)
from multiprocessing.managers import (
    PoolProxy as MP_PoolProxy,
)
from multiprocessing.managers import (
    SharedMemoryManager as MP_SharedMemoryManager,
)
from multiprocessing.managers import (
    SyncManager as MP_SyncManager,
)
from multiprocessing.managers import (
    ValueProxy as MP_ValueProxy,
)
from multiprocessing.queues import (
    JoinableQueue as MP_JoinableQueue,
)
from multiprocessing.queues import (
    Queue as MP_Queue,
)
from multiprocessing.queues import (
    SimpleQueue as MP_SimpleQueue,
)
from multiprocessing.shared_memory import (
    ShareableList as MP_ShareableList,
)
from multiprocessing.shared_memory import (
    SharedMemory as MP_SharedMemory,
)
from multiprocessing.sharedctypes import (
    Array as MP_Array,
)
from multiprocessing.sharedctypes import (
    RawArray as MP_RawArray,
)
from multiprocessing.sharedctypes import (
    RawValue as MP_RawValue,
)
from multiprocessing.sharedctypes import (
    Synchronized as MP_Synchronized,
)
from multiprocessing.sharedctypes import (
    SynchronizedArray as MP_SynchronizedArray,
)
from multiprocessing.sharedctypes import (
    SynchronizedString as MP_SynchronizedString,
)
from multiprocessing.sharedctypes import (
    Value as MP_Value,
)
from multiprocessing.sharedctypes import (
    synchronized as mp_synchronized,
)
from multiprocessing.synchronize import (
    Barrier as MP_Barrier,
)
from multiprocessing.synchronize import (
    BoundedSemaphore as MP_BoundedSemaphore,
)
from multiprocessing.synchronize import (
    Condition as MP_Condition,
)
from multiprocessing.synchronize import (
    Event as MP_Event,
)
from multiprocessing.synchronize import (
    Lock as MP_Lock,
)
from multiprocessing.synchronize import (
    RLock as MP_RLock,
)
from multiprocessing.synchronize import (
    Semaphore as MP_Semaphore,
)
from multiprocessing.synchronize import (
    SemLock as MP_SemLock,
)

from clara_ai.api_utils.synchronize.mp._custom.future import (
    MultiProcessingFuture,
)

MP_Future = MultiProcessingFuture[MP_EventProxy, MP_ListProxy]  # type: ignore
MP_SyncManager.register(
    "Future",
    MP_Future,
)

__all__ = [
    "MP_AcquirerProxy",
    "MP_Array",
    "MP_Barrier",
    "MP_BarrierProxy",
    "MP_BaseManager",
    "MP_BaseProxy",
    "MP_BoundedSemaphore",
    "MP_Condition",
    "MP_ConditionProxy",
    "MP_DictProxy",
    "MP_Event",
    "MP_EventProxy",
    "MP_Future",
    "MP_IteratorProxy",
    "MP_JoinableQueue",
    "MP_Lock",
    "MP_ListProxy",
    "MP_Namespace",
    "MP_NamespaceProxy",
    "MP_Pipe",
    "MP_PoolProxy",
    "MP_RLock",
    "MP_RawArray",
    "MP_RawValue",
    "MP_SemLock",
    "MP_Semaphore",
    "MP_SharedMemoryManager",
    "MP_ShareableList",
    "MP_SharedMemory",
    "MP_SimpleQueue",
    "MP_SyncManager",
    "MP_SynchronizedString",
    "mp_synchronized",
    "MP_Synchronized",
    "MP_SynchronizedArray",
    "MP_Value",
    "MP_ValueProxy",
    "MP_Queue",
]