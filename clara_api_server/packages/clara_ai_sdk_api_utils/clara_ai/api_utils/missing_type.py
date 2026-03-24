from aiologic import Lock
from beartype.typing import Any, Dict, Self


class MissingType:
    """Singleton class representing a missing value."""

    __slots__ = ()
    _lock = Lock()
    _instance = None

    def __new__(cls) -> Self:
        """Create a new instance of MissingType if it doesn't exist.
        
        This method is thread-safe and ensures that only one instance of
        MissingType is created, even in a multi-threaded environment.
        It uses a lock to synchronize access to the instance creation.
        This is a singleton pattern, meaning that only one instance of
        MissingType will exist throughout the lifetime of the program.
        The instance is created when the class is first accessed, and
        subsequent accesses will return the same instance.

        Returns:
            Self: The singleton instance of MissingType.
        
        """
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
            return cls._instance

    def __setattr__(self, name: str, value: Any) -> None:
        """Prevent setting attributes on the singleton instance."""
        raise AttributeError(f"{self.__class__.__name__} is immutable")

    def __repr__(self) -> str:
        """Return a string representation of the singleton instance."""
        return f"<MISSING at {id(self):#x}>"

    def __str__(self) -> str:
        """Return a string representation of the singleton instance."""
        return "<MISSING>"

    def __reduce__(self) -> tuple:
        """Prevent pickling of the singleton instance."""
        return (MissingType, ())

    def __init_subclass__(cls, **kwargs: Dict[str, Any]) -> None:
        """Prevent subclassing of the singleton instance."""
        raise TypeError(f"{cls.__name__} cannot be subclassed")

    def __eq__(self, other: Any) -> bool:
        """Check equality with another object."""
        return False

    def __hash__(self) -> int:
        """Raise an error to indicate the missing type is not hashable."""
        raise TypeError("Unhashable type: 'MISSING'")

    def __copy__(self) -> Self:
        """Prevent copying of the singleton instance."""
        raise TypeError("Cannot copy _MissingType instance")

    def __deepcopy__(self, memo: Any) -> Self:
        """Prevent deep copying of the singleton instance."""
        raise TypeError("Cannot deepcopy _MissingType instance")

    def __bool__(self) -> bool:
        """Return False when checking the truth value of the instance."""
        return False

    def __del__(self) -> None:
        """Prevent deletion of the singleton instance."""
        raise TypeError("Cannot delete _MissingType instance")


MISSING = MissingType()

__all__ = ["MISSING"]
