from beartype.typing import Any, Optional, Protocol, Union


class LoggerType(Protocol):
    """A protocol that defines the interface for a logger.
    
    This protocol is used to ensure that any logger passed to the
    Clara API server adheres to a specific interface. This allows
    for flexibility in the choice of logging library while maintaining
    a consistent API for the rest of the application.
    
    """

    def debug(  # noqa: D102
        self,
        msg: object,
        *args: Any,
        exc_info: Union[bool, BaseException, None] = ...,
        stack_info: bool = ...,
        stacklevel: int = ...,
        extra: Optional[dict[str, Any]] = ...,
    ) -> None: ...

    def info(  # noqa: D102
        self,
        msg: object,
        *args: Any,
        exc_info: Union[bool, BaseException, None] = ...,
        stack_info: bool = ...,
        stacklevel: int = ...,
        extra: Optional[dict[str, Any]] = ...,
    ) -> None: ...

    def warning(  # noqa: D102
        self,
        msg: object,
        *args: Any,
        exc_info: Union[bool, BaseException, None] = ...,
        stack_info: bool = ...,
        stacklevel: int = ...,
        extra: Optional[dict[str, Any]] = ...,
    ) -> None: ...

    def error(  # noqa: D102
        self,
        msg: object,
        *args: Any,
        exc_info: Union[bool, BaseException, None] = ...,
        stack_info: bool = ...,
        stacklevel: int = ...,
        extra: Optional[dict[str, Any]] = ...,
    ) -> None: ...

    def critical(  # noqa: D102
        self,
        msg: object,
        *args: Any,
        exc_info: Union[bool, BaseException, None] = ...,
        stack_info: bool = ...,
        stacklevel: int = ...,
        extra: Optional[dict[str, Any]] = ...,
    ) -> None: ...

    def exception(  # noqa: D102
        self,
        msg: object,
        *args: Any,
        exc_info: Union[bool, BaseException, None] = True,
        stack_info: bool = ...,
        stacklevel: int = ...,
        extra: Optional[dict[str, Any]] = ...,
    ) -> None: ...

    def log(  # noqa: D102
        self,
        level: int,
        msg: object,
        *args: Any,
        exc_info: Union[bool, BaseException, None] = ...,
        stack_info: bool = ...,
        stacklevel: int = ...,
        extra: Optional[dict[str, Any]] = ...,
    ) -> None: ...
