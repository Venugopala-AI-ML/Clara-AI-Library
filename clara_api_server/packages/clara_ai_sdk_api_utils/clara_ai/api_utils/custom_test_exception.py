from typing import Any


class ImBrokenAndStupidError(Exception):
    """Custom exception for testing error handling in the application."""

    def __init__(self, *args: Any, **kwargs: Any):
        """Initialize the exception with a custom message."""
        super().__init__("I'm broken and stupid, please fix me!")


class ImBrokenAndExtremelyStupidError(BaseException):
    """Custom exception for testing error handling in the application."""

    def __init__(self, *args: Any, **kwargs: Any):
        """Initialize the exception with a custom message."""
        super().__init__("I'm broken and extremely stupid, please fix me!")
