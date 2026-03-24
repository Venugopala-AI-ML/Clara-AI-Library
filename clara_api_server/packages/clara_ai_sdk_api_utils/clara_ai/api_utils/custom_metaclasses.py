import threading
from typing import Any, Dict, Type


class SingletonMeta(type):
    """A metaclass for creating singleton classes."""

    _instances: Dict[Type[Any], Any] = {}
    _lock = threading.Lock()  # Ensure thread safety

    def __call__(cls, *args: Any, **kwargs: Any) -> Any:
        """Modify the class to be a singleton."""
        with cls._lock:
            if cls not in cls._instances:
                cls._instances[cls] = super().__call__(*args, **kwargs)
        return cls._instances[cls]