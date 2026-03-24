from aiomisc import ProcessPoolExecutor, ThreadPoolExecutor
from beartype import beartype


@beartype
class PoolManager:
    """A class that manages the thread and process pools."""

    def __init__(
            self, 
            max_thread_workers: int = 10,
            max_process_workers: int = 5
        ) -> None:
        """Initialize the PoolManager."""
        self._thread_pool = ThreadPoolExecutor(
            max_workers=max_thread_workers
        )
        self._process_pool = ProcessPoolExecutor(
            max_workers=max_process_workers
        )
    
    def __del__(self) -> None:
        """Clean up the pools."""
        self._thread_pool.shutdown(wait=True)
        self._process_pool.shutdown(wait=True, cancel_futures=True)
    
    @property
    def thread_pool(self) -> ThreadPoolExecutor:
        """Get the thread pool."""
        return self._thread_pool
    
    @property
    def process_pool(self) -> ProcessPoolExecutor:
        """Get the process pool."""
        return self._process_pool
