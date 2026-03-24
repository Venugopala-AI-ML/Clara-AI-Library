import multiprocessing
import multiprocessing.connection
import multiprocessing.managers
import multiprocessing.queues
import multiprocessing.resource_sharer
import multiprocessing.resource_tracker
import multiprocessing.synchronize
import multiprocessing.util
import threading

from clara_ai.api_utils.multiprocessing_utils.types import (
    MP_Condition,
)

cond: MP_Condition = multiprocessing.Condition()


class MPRateLimitTracker(threading.Thread):
    def __init__(
        self,
        manager: multiprocessing.managers.SyncManager,
    ) -> None:
        super().__init__()
        self.manager = manager
        self.manager.Array
        self.rate_limit_dict = (
            manager.dict()
        )
        self.lock = manager.Lock()
        self._stop_event = self.manager.Event()
        self._stop_event.clear()