import multiprocessing
import multiprocessing.connection
import multiprocessing.managers
import multiprocessing.pool
import multiprocessing.queues
import multiprocessing.shared_memory
import multiprocessing.synchronize

MP_Manager = multiprocessing.managers.BaseManager
MP_Dict = multiprocessing.managers.DictProxy
MP_List = multiprocessing.managers.ListProxy
MP_Value = multiprocessing.managers.ValueProxy
MP_Event = multiprocessing.synchronize.Event
MP_Barrier = multiprocessing.synchronize.Barrier
MP_Lock = multiprocessing.synchronize.Lock
MP_RLock = multiprocessing.synchronize.RLock
MP_Semaphore = multiprocessing.synchronize.Semaphore
MP_Condition = multiprocessing.synchronize.Condition
MP_BoundedSemaphore = multiprocessing.synchronize.BoundedSemaphore
MP_SemLock = multiprocessing.synchronize.SemLock
MP_Queue = multiprocessing.queues.Queue
MP_SimpleQueue = multiprocessing.queues.SimpleQueue
MP_JoinableQueue = multiprocessing.queues.JoinableQueue
MP_SharedMemory = multiprocessing.shared_memory.SharedMemory
MP_ShareableList = multiprocessing.shared_memory.ShareableList
MP_Listener = multiprocessing.connection.Listener
MP_Connection = multiprocessing.connection.Connection
MP_Pool = multiprocessing.pool.Pool
MP_ThreadPool = multiprocessing.pool.ThreadPool


# class Gate:
#     def __init__(
#             self,
#             manager: MP_Manager,
#             initially_open=True
#         ):
#         """Initialize the Gate with an external manager.

#         Args:
#             manager: A multiprocessing.Manager instance to manage shared resources.
#             initially_open (bool): Whether the gate is initially open.
        
#         """
#         self._is_open = manager.V
#         self._cond = Condition()

#     def open(self):
#         with self._cond:
#             self._is_open = True
#             self._cond.notify_all()  # Unblock all waiters

#     def close(self):
#         with self._cond:
#             self._is_open = False

#     def wait(self):
#         """Blocks if the gate is closed, passes through immediately if open."""
#         with self._cond:
#             while not self._is_open:
#                 self._cond.wait()

#     def is_open(self):
#         with self._cond:
#             return self._is_open
