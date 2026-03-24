"""The FuncBundle Module (func_bundle.py) for Clara AI SDK API utils.

This module provides a set of classes and functions for creating
function bundles that can be used to run functions in different
contexts, such as in different threads or processes. The
FuncBundle class is the base class for creating function
bundles, and the AsyncFuncBundle class provides support for async
functions. The module also provides a set of decorators and runners 
that can be used to apply decorators and runners to the function bundles.

The FuncBundle class is a generic class that takes two type
parameters: P and R. The P type parameter is a ParamSpec that
represents the parameters of the function, and the R type
parameter is a TypeVar that represents the return type of
the function. The FuncBundle class has a number of methods
that can be used to create and manipulate function bundles,
including the __init__ method, which initializes the
function bundle, the __call__ method, which calls the
function, and the apply_decorator and apply_runner methods,
which apply decorators and runners to the function bundle.
"""
import asyncio
import inspect

from beartype import beartype
from beartype.typing import (
    Any,
    Callable,
    Concatenate,
    Coroutine,
    Dict,
    Generic,
    ParamSpec,
    Tuple,
    TypeVar,
    Union,
)

from clara_ai.api_utils.logging import get_named_logger

__all__ = [
    'FuncBundle',
    'AsyncFuncBundle',
    'Function_T',
    'Decorator_T',
    'Runner_T',
    'R',
    'P',
    "CanBeEnsuredAsFutureR",
    'ArgsField',
    'KWargsField',
    'PossiblyAsyncReturn',
    'CoroR',
    'FutR',
    'TaskR',
]

R = TypeVar("R")
CoroR = TypeVar("CoroR", bound=Coroutine[Any, Any, R])
FutR = TypeVar("FutR", bound=asyncio.Future[R])
TaskR = TypeVar("TaskR", bound=asyncio.Task[R])

CanBeEnsuredAsFutureR = Union[CoroR, FutR, TaskR]

P = ParamSpec("P")
ArgsField = Tuple[Any, ...]
KWargsField = Dict[str, Any]
PossiblyAsyncReturn = TypeVar(
    "PossiblyAsyncReturn", 
    bound=Union[R, Coroutine[Any, Any, R]]
)

Function_T = Callable[P, R]
Decorator_T = Callable[Concatenate[Function_T, P], Function_T]
Runner_T = Callable[Concatenate[ArgsField, Function_T, P], PossiblyAsyncReturn]


def is_decorated_with_shield(func) -> bool:
    visited = set()

    while hasattr(func, "__wrapped__"):
        if id(func) in visited:
            break
        visited.add(id(func))

        code_obj = getattr(func, "__code__", None)
        if code_obj and "shield" in code_obj.co_names:
            # This detects asyncio.shield usage
            return True

        func = getattr(func, "__wrapped__", None)

    return False




@beartype
class FuncBundle(Generic[R]):
    """Bundle for function."""

    def __init__(
        self,
        func: Function_T,
        args: ArgsField = None,
        kwargs: KWargsField = None, 
    ) -> None:
        """Initialize the function bundle.
        
        Args:
            func (Function_T): The function to bundle.
            args (ArgsField): The arguments to pass to the function.
            kwargs (KWargsField): The keyword arguments to pass to the
                function.
        
        """
        cls = self.__class__
        # print(f"cls: {cls}, func: {func}, func_cls: {func_cls_name}, args: {args}, kwargs: {kwargs}")
        is_async = (
            asyncio.iscoroutinefunction(func)
            or
            is_decorated_with_shield(func)
        )
        if cls is FuncBundle and is_async:
            raise ValueError(
                "FuncBundle Function cannot be an async function."
            )
        elif issubclass(cls, AsyncFuncBundle) and not is_async:
            raise ValueError(
                "AsyncFuncBundle Function must be an async function."
            )
        self.func = func
        try:
            self.sig = inspect.signature(func)
        except ValueError:
            self.sig = inspect.signature(func.__call__)
        self.args = args if args is not None else ()
        self.kwargs = kwargs if kwargs is not None else {}

    @property
    def is_async(self) -> bool:
        """Check if the function is async."""
        return False

    def __call__(self) -> R:
        """Call the function."""
        return self.func(*self.args, **self.kwargs)
    
    def get_partialed_func(
        self,
    ) -> Callable[[], R]:
        """Get the partialed function."""
        from functools import partial
        return partial(self.func, *self.args, **self.kwargs)
    
    def run_remotely(self) -> R | Exception:
        """Run the function in a different context."""
        try:
            if self.is_async:
                import os

                import anyio
                # if sys.platform == "win32":
                #     # Windows-specific event loop policy
                #     loop_policy = asyncio.WindowsSelectorEventLoopPolicy()
                # else:
                #     loop_policy = asyncio.DefaultEventLoopPolicy()
                # asyncio.set_event_loop_policy(loop_policy)
                return anyio.run(
                    self.get_partialed_func(),
                    backend='asyncio',
                    backend_options={
                        'debug':(
                            os.environ.get("RAG_API_DEBUG", "False").lower() 
                            in
                            {"1", "true", "yes", "y"}
                        )
                    },
                )
            else:
                return self()
        except Exception as e:
            logger, handler = get_named_logger("FuncBundle.run_remotely")
            logger.exception(
                f"Exception of type {type(e)}; message: {e}",
                exc_info=e,
            )
            return e

    def apply_decorator(
        self,
        decorator: Decorator_T,
        *args: ArgsField,
        **kwargs: KWargsField,
    ) -> None:
        """Apply a decorator to the function.
        
        This is useful for applying a decorator to the function
        that will be used to run the function in a different
        context, such as a different thread or process.
        Traits of a valid decorator:
        - It should be callable.
        - It should accept the function as the first argument.
        - It should return a callable object that returns
            the output of the decorated function.
        """
        self.func = decorator(self.func, *args, **kwargs)
    
    def apply_runner(
        self,
        runner: Runner_T,
        *args: ArgsField,
        **kwargs: KWargsField,
    ) -> None:
        """Apply a runner to the function.
        
        This is useful for applying a runner to the function
        that will be used to run the function in a different
        context, such as a different thread or process.

        Traits of a valid runner:
        - It should be callable.
        - It should accept the function after its own parameters.
        - All Subsequent positional arguments should be passed to the function 
            to be executed by the runner, and marked as *args.
        - If it uses keyword arguments, they should not be eligible to be 
            positional.
        
        Args:
            runner (Runner_T): The runner to apply to the function.
            *args: The arguments to pass to the runner.
            **kwargs: The keyword arguments to pass to the runner.
        
        """
        from functools import partial
        partialed_fb_func = partial(self.func, *self.args, **self.kwargs)
        self.args = (*args, partialed_fb_func)
        self.kwargs = kwargs
        self.func = runner


@beartype
class AsyncFuncBundle(FuncBundle[R]):
    """Bundle for async function."""

    @property
    def is_async(self) -> bool:
        """Check if the function is async."""
        return True

    async def __call__(self) -> R:
        """Call the function."""
        return await self.func(*self.args, **self.kwargs)

    async def run_shielded(self) -> R:
        """Run the function in a different context."""
        import anyio
        try:
            with anyio.CancelScope(shield=True) as scope:
                return await self()
        except anyio.get_cancelled_exc_class():
            from clara_ai.api_utils.logging import get_named_logger
            logger, handler = get_named_logger("AsyncFuncBundle")
            logger.warning("The operation was cancelled.")
            pass
