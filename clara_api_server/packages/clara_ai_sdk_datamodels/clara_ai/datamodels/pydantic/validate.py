"""This module provides a customized validation function using Pydantic's `validate_call` decorator.
It is configured with specific settings for the AuditChat project.

Important Functions:
- validate_call_auditchat: A partial function of `validate_call` with custom configuration.

Example Usage:
    from clara_ai.datamodels.pydantic.validate import validate_call_auditchat

    @validate_call_auditchat
    def some_function(param1: int, param2: str) -> bool:
        return True
"""
import functools

from pydantic import validate_call

from clara_ai.datamodels.pydantic.config import validate_call_config

validate_call_auditchat = functools.partial(
    validate_call,
    config=validate_call_config,
    validate_return=True
)
"""
A partially applied `validate_call` function with custom configuration for the AuditChat project.

Parameters:
    *args: Positional arguments to be passed to the `validate_call` function.
    **kwargs: Keyword arguments to be passed to the `validate_call` function.

Returns:
    Callable: A function decorator that validates the arguments and return value of the decorated function.

Exceptions Raised:
    ValidationError: If the arguments or return value do not conform to the specified types.

Example Usage:
    @validate_call_auditchat
    def some_function(param1: int, param2: str) -> bool:
        return True
"""

__all__ = [
    'validate_call_auditchat'
]
