from beartype.typing import (
    IO,
    Any,
    Callable,
    Generic,
    List,
    Optional,
    Protocol,
    TypeVar,
    runtime_checkable,
)

R = TypeVar("R")

@runtime_checkable
class EventLike(Protocol):
    """Protocol for any event type."""
    
    def set(self) -> None:
        """Set the event."""
        pass

    def is_set(self) -> bool:
        """Check if the event is set."""
        pass

    def wait(self) -> None:
        """Wait for the event to be set."""
        pass

@runtime_checkable
class REventLike(EventLike, Protocol):
    """Protocol for any event type with a reset."""
    
    def clear(self) -> None:
        """Clear the event."""
        pass

@runtime_checkable
class FutureLike(Protocol, Generic[R]):
    def add_done_callback(self, fn: Callable[["FutureLike[R]"], Any]) -> None: ...
    def cancel(self) -> bool: ...
    def cancelled(self) -> bool: ...
    def done(self) -> bool: ...
    def result(self) -> Any: ...
    def exception(self) -> BaseException | None: ...


@runtime_checkable
class TaskLike(FutureLike[R], Protocol):
    """Protocol for asyncio.Task-like objects, extending FutureLike."""

    def remove_done_callback(self, fn: Callable[[FutureLike], Any]) -> int:
        """Remove all instances of the callback from the list of callbacks.
        
        Returns the number of callbacks removed.
        """  # :contentReference[oaicite:1]{index=1}

    def get_stack(self, *, limit: Optional[int] = None) -> List[Any]:
        """Return the list of stack frames for this Task.
        
        If the Task is suspended, returns the current stack; otherwise empty.
        """  # :contentReference[oaicite:2]{index=2}

    def print_stack(self, *, limit: Optional[int] = None, file: Optional[IO] = None) -> None:
        """Print the stack or traceback for this Task to the given file.
        
        File default is (default=sys.stdout).
        
        """  # :contentReference[oaicite:3]{index=3}

    def get_coro(self) -> Any:
        """Return the coroutine object wrapped by the Task or None.
         
        None if it ran eagerly.
        """  # :contentReference[oaicite:4]{index=4}

    def get_name(self) -> str:
        """Return the name of the Task (default or as set via set_name())."""  
        # :contentReference[oaicite:5]{index=5}

    def set_name(self, name: Any) -> None:
        """Set the name of the Task; value is converted to str for repr()."""  
        # :contentReference[oaicite:6]{index=6}
