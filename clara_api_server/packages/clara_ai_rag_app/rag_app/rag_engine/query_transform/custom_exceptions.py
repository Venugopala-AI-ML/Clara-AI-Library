from beartype.typing import Optional


class BaseExceptionWithErrorInfo(Exception):
    """Base exception for errors with additional error information."""
    
    error_type: str
    user_msg: str
    error_obj: Optional[object]
    error_trace: Optional[str]

    def __init__(self, error_type: str, user_msg: str, error_obj: Optional[object] = None, error_trace: Optional[str] = None):
        self.error_type = error_type
        self.user_msg = user_msg
        self.error_obj = error_obj
        self.error_trace = error_trace
        super().__init__(self.user_msg)

    def to_dict(self):
        """Convert exception to a dictionary for structured logging or further processing."""
        return {
            "error_type": self.error_type,
            "user_msg": self.user_msg,
            "error_obj": self.error_obj,
            "error_trace": self.error_trace
        }


# Base exceptions
class QueryTransformationError(BaseExceptionWithErrorInfo):
    """Base exception for query transformation errors."""

    def __init__(self, message: str, original_query: Optional[str] = None, context: Optional[dict] = None):
        error_type = 'Query Transformation Error'
        user_msg = message or "An error occurred during the generation of sub questions."
        super().__init__(error_type, user_msg, error_obj={"original_query": original_query, "context": context})


class QueryDecompositionLimitError(QueryTransformationError):
    """Raised when maximum query decomposition depth is reached."""

    def __init__(self, original_query: Optional[str] = None, context: Optional[dict] = None):
        message = "Query decomposition depth limit reached."
        super().__init__(message, original_query, context)


class APILimitExceededError(QueryTransformationError):
    """Raised when API call limits are exceeded."""

    def __init__(self, original_query: Optional[str] = None, context: Optional[dict] = None):
        message = "API call limits exceeded."
        super().__init__(message, original_query, context)


class InsufficientContextError(QueryTransformationError):
    """Raised when insufficient context is available for query transformation."""

    def __init__(self, original_query: Optional[str] = None, context: Optional[dict] = None):
        message = "Insufficient context available for query transformation."
        super().__init__(message, original_query, context)


class QueryEngineException(BaseExceptionWithErrorInfo):
    """Base exception class for query engine errors."""

    def __init__(self, message: str, error_obj: Optional[object] = None, error_trace: Optional[str] = None):
        error_type = 'Query Engine Error'
        super().__init__(error_type, message, error_obj, error_trace)


class AzureSearchQueryEngineException(QueryEngineException):
    """Raised when there's an error in the AzureSearchQueryEngine."""

    def __init__(self, message: str, error_obj: Optional[object] = None, error_trace: Optional[str] = None):
        super().__init__(message, error_obj, error_trace)


class ResponseSynthesizerException(QueryEngineException):
    """Raised when there's an error in the response synthesizer."""

    def __init__(self, message: str, error_obj: Optional[object] = None, error_trace: Optional[str] = None):
        super().__init__(message, error_obj, error_trace)


class QueryTransformationException(QueryEngineException):
    """Raised when a query transformation fails."""

    def __init__(self, message: str, error_obj: Optional[object] = None, error_trace: Optional[str] = None):
        super().__init__(message, error_obj, error_trace)

# Specific exceptions for invalid operations or external systems


class InvalidRequestException(BaseExceptionWithErrorInfo):
    error_type = 'Invalid Request Error'

    def __init__(self, user_msg: str, error_obj: Optional[object] = None, error_trace: Optional[str] = None):
        super().__init__(self.error_type, user_msg, error_obj, error_trace)


class AuthenticationException(BaseExceptionWithErrorInfo):
    error_type = 'Authentication Error'

    def __init__(self, user_msg: str, error_obj: Optional[object] = None, error_trace: Optional[str] = None):
        super().__init__(self.error_type, user_msg, error_obj, error_trace)


class InvalidOperationException(BaseExceptionWithErrorInfo):
    error_type = 'Invalid Operation Error'

    def __init__(self, user_msg: str, error_obj: Optional[object] = None, error_trace: Optional[str] = None):
        super().__init__(self.error_type, user_msg, error_obj, error_trace)


class DataBaseException(BaseExceptionWithErrorInfo):
    error_type = 'Database Error'

    def __init__(self, user_msg: str, error_obj: Optional[object] = None, error_trace: Optional[str] = None):
        super().__init__(self.error_type, user_msg, error_obj, error_trace)


class OpenAIException(BaseExceptionWithErrorInfo):
    error_type = 'OpenAI Error'

    def __init__(self, user_msg: str, error_obj: Optional[object] = None, error_trace: Optional[str] = None):
        super().__init__(self.error_type, user_msg, error_obj, error_trace)


class DataNotFoundException(BaseExceptionWithErrorInfo):
    error_type = 'Data Not Found Error'

    def __init__(self, user_msg: str, error_obj: Optional[object] = None, error_trace: Optional[str] = None):
        super().__init__(self.error_type, user_msg, error_obj, error_trace)
