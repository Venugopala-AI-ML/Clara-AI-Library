"""The mp Module provides a set of multiprocess synchronization primitives.

It also provides a set of types and proxies for shared objects and queues that 
can be used in a multiprocess context. These primitives and utilities are 
for use in Python's multiprocess framework. It includes classes for 
barriers, semaphores, condition variables, events, locks, queues, and shared 
memory. It is important to note that this module is designed to be used with 
Python 3.7 and above, as it relies on the multiprocess library and its 
features. 

"""

from multiprocess.connection import (
    Pipe as MP_Dill_Pipe,
)
from multiprocess.managers import (
    AcquirerProxy as MP_Dill_AcquirerProxy,
)
from multiprocess.managers import (
    BarrierProxy as MP_Dill_BarrierProxy,
)
from multiprocess.managers import (
    BaseManager as MP_Dill_BaseManager,
)
from multiprocess.managers import (
    BaseProxy as MP_Dill_BaseProxy,
)
from multiprocess.managers import (
    ConditionProxy as MP_Dill_ConditionProxy,
)
from multiprocess.managers import (
    DictProxy as MP_Dill_DictProxy,
)
from multiprocess.managers import (
    EventProxy as MP_Dill_EventProxy,
)
from multiprocess.managers import (
    IteratorProxy as MP_Dill_IteratorProxy,
)
from multiprocess.managers import (
    ListProxy as MP_Dill_ListProxy,
)
from multiprocess.managers import (
    Namespace as MP_Dill_Namespace,
)
from multiprocess.managers import (
    NamespaceProxy as MP_Dill_NamespaceProxy,
)
from multiprocess.managers import (
    PoolProxy as MP_Dill_PoolProxy,
)
from multiprocess.managers import (
    SharedMemoryManager as MP_Dill_SharedMemoryManager,
)
from multiprocess.managers import (
    SyncManager as MP_Dill_SyncManager,
)
from multiprocess.managers import (
    ValueProxy as MP_Dill_ValueProxy,
)
from multiprocess.queues import (
    JoinableQueue as MP_Dill_JoinableQueue,
)
from multiprocess.queues import (
    Queue as MP_Dill_Queue,
)
from multiprocess.queues import (
    SimpleQueue as MP_Dill_SimpleQueue,
)
from multiprocess.shared_memory import (
    ShareableList as MP_Dill_ShareableList,
)
from multiprocess.shared_memory import (
    SharedMemory as MP_Dill_SharedMemory,
)
from multiprocess.sharedctypes import (
    Array as MP_Dill_Array,
)
from multiprocess.sharedctypes import (
    RawArray as MP_Dill_RawArray,
)
from multiprocess.sharedctypes import (
    RawValue as MP_Dill_RawValue,
)
from multiprocess.sharedctypes import (
    Synchronized as MP_Dill_Synchronized,
)
from multiprocess.sharedctypes import (
    SynchronizedArray as MP_Dill_SynchronizedArray,
)
from multiprocess.sharedctypes import (
    SynchronizedString as MP_Dill_SynchronizedString,
)
from multiprocess.sharedctypes import (
    Value as MP_Dill_Value,
)
from multiprocess.sharedctypes import (
    synchronized as mp_synchronized,
)
from multiprocess.synchronize import (
    Barrier as MP_Dill_Barrier,
)
from multiprocess.synchronize import (
    BoundedSemaphore as MP_Dill_BoundedSemaphore,
)
from multiprocess.synchronize import (
    Condition as MP_Dill_Condition,
)
from multiprocess.synchronize import (
    Event as MP_Dill_Event,
)
from multiprocess.synchronize import (
    Lock as MP_Dill_Lock,
)
from multiprocess.synchronize import (
    RLock as MP_Dill_RLock,
)
from multiprocess.synchronize import (
    Semaphore as MP_Dill_Semaphore,
)
from multiprocess.synchronize import (
    SemLock as MP_Dill_SemLock,
)

from clara_ai.api_utils.synchronize.mp._custom.future import (
    MultiProcessingFuture,
)

MP_Dill_Future = MultiProcessingFuture[MP_Dill_EventProxy, MP_Dill_ListProxy]  # type: ignore
MP_Dill_SyncManager.register(
    "Future",
    MP_Dill_Future,
)

__all__ = [
    "MP_Dill_AcquirerProxy",
    "MP_Dill_Array",
    "MP_Dill_Barrier",
    "MP_Dill_BarrierProxy",
    "MP_Dill_BaseManager",
    "MP_Dill_BaseProxy",
    "MP_Dill_BoundedSemaphore",
    "MP_Dill_Condition",
    "MP_Dill_ConditionProxy",
    "MP_Dill_DictProxy",
    "MP_Dill_Event",
    "MP_Dill_EventProxy",
    "MP_Dill_IteratorProxy",
    "MP_Dill_JoinableQueue",
    "MP_Dill_Lock",
    "MP_Dill_ListProxy",
    "MP_Dill_Namespace",
    "MP_Dill_NamespaceProxy",
    "MP_Dill_Pipe",
    "MP_Dill_PoolProxy",
    "MP_Dill_RLock",
    "MP_Dill_RawArray",
    "MP_Dill_RawValue",
    "MP_Dill_SemLock",
    "MP_Dill_Semaphore",
    "MP_Dill_SharedMemoryManager",
    "MP_Dill_ShareableList",
    "MP_Dill_SharedMemory",
    "MP_Dill_SimpleQueue",
    "MP_Dill_SyncManager",
    "MP_Dill_SynchronizedString",
    "mp_synchronized",
    "MP_Dill_Synchronized",
    "MP_Dill_SynchronizedArray",
    "MP_Dill_Value",
    "MP_Dill_ValueProxy",
    "MP_Dill_Queue",
]