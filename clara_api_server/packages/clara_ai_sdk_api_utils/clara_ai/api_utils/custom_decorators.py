import threading
import time

from beartype.typing import (
    Any,
    Callable,
    Dict,
    NoReturn,
    Tuple,
    Type,
    TypeVar,
    Union,
)

from clara_ai.api_utils.logging.ray_log_handler import RayLogHandler

logger, log_handler = RayLogHandler.get_handled_logger(fallback_name=__name__)

T = TypeVar("T")


def benchmark(f: Callable[..., T]) -> Callable[..., T]:
    """Use this decorator to log time taken by the function."""

    def inner_f(*args: Tuple[Any], **kwargs: Dict[str, Any]) -> T:
        start_time = time.time()
        result = f(*args, **kwargs)
        logger.debug(
            f"Total time taken by {f.__name__}: {time.time() - start_time} s"
            )
        return result

    return inner_f


def background(
        f: Callable[..., Union[None, NoReturn]]
    ) -> Callable[..., Union[None, NoReturn]]:
    """Run function in the background.

    use @background above the function you want to run in the background.
    """

    def bg_f(*args: Tuple[Any], **kwargs: Dict[str, Any]) -> Union[None, NoReturn]:
        threading.Thread(target=f, args=args, kwargs=kwargs).start()

    return bg_f


class ClassProperty:
    """A decorator that allows a method to be accessed as a class-level property.

    The decorated method should have the signature (cls: Type[Any]) -> T.
    """

    def __init__(self, func: Callable[[Type[Any]], T]) -> None:
        """Initialize the ClassProperty decorator."""
        assert isinstance(func, classmethod), (
                "ClassProperty must be a classmethod."
            )
        self.func = func
    
    def __get__(self, instance: Any, owner: Type[Any]) -> T:
        """Get the value of the class property."""
        return self.func.__get__(instance, owner)()