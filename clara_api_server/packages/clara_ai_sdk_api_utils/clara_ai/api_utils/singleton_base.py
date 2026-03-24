from abc import ABC, abstractmethod

from beartype import beartype
from beartype.typing import Any, Type, TypeVar, cast

T = TypeVar('T', bound='SingletonBase')


@beartype
class SingletonBase(ABC):
    """Abstract base class for singleton classes."""

    def __init_subclass__(cls, **kwargs: Any) -> None:
        """Initialize the subclass.
        
        This method is called when a class is subclassed.
        It checks if the subclass is a direct subclass of SingletonBase.
        
        Args:
            cls: The subclass being created.
            **kwargs: Additional keyword arguments.
        
        Raises:
            TypeError: If cls is not a direct subclass of SingletonBase.
        
        """
        super().__init_subclass__(**kwargs)
        # Check if Base is in the immediate bases of the new subclass.
        if SingletonBase not in cls.__bases__:
            raise TypeError(
                f"Class {cls.__name__} is not a direct subclass of Base. "
                "Only one level of subclassing is allowed."
            )

    def __new__(cls: Type[T], *args: Any, **kwargs: Any) -> T:
        """Create a new instance of the singleton class if it doesn't exist."""
        if not hasattr(cls, '_instance'):
            cls._instance = super().__new__(cls)
        return cast(T, cls._instance)

    @abstractmethod
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        """Initialize the singleton instance."""
        pass
