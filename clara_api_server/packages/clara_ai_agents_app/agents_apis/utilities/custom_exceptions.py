UNKNOWN_ERROR_USER_MSG = "Apologies for the inconvenience caused. We are currently experiencing technical difficulties. Please try again later. If the issue persists report the incident with complete details to digital helpdesk."


class InvalidRequestException(Exception):
    error_type = "Invalid Request Error"

    def __init__(
        self,
        user_msg: str,
        error_obj: object | None = None,
        error_trace: str | None = None,
    ):
        self._user_msg = user_msg
        self._error_obj = error_obj
        self._error_trace = error_trace


class InvalidOperationException(Exception):
    error_type = "Invalid Operation Error"

    def __init__(
        self,
        user_msg: str,
        error_obj: object | None = None,
        error_trace: str | None = None,
    ):
        self._user_msg = user_msg
        self._error_obj = error_obj
        self._error_trace = error_trace


class AuthenticationException(Exception):
    """
    This class is to handle the token validation exception.
    """

    error_type = "Authentication Error"

    def __init__(
        self,
        user_msg: str,
        error_obj: object | None = None,
        error_trace: str | None = None,
    ):
        self.user_msg = user_msg
        self.error_obj = error_obj
        self.error_trace = error_trace


class DataNotFoundException(Exception):
    error_type = "Data Not Found Error"

    def __init__(
        self,
        user_msg: str,
        error_obj: object | None = None,
        error_trace: str | None = None,
    ):
        self.user_msg = user_msg
        self.error_obj = error_obj
        self.error_trace = error_trace


class ServiceBusSenderException(Exception):
    error_type = "Invalid Operation Error"

    def __init__(
        self,
        user_msg: str,
        error_obj: object | None = None,
        error_trace: str | None = None,
    ):
        self.user_msg = user_msg
        self.error_obj = error_obj
        self.error_trace = error_trace


class DIOutputException(Exception):
    error_type = "Invalid Operation Error"

    def __init__(
        self,
        user_msg: str,
        error_obj: object | None = None,
        error_trace: str | None = None,
    ):
        self.user_msg = user_msg
        self.error_obj = error_obj
        self.error_trace = error_trace


class ChunkToHTMLConversionException(Exception):
    error_type = "Invalid Operation Error"

    def __init__(
        self,
        user_msg: str,
        error_obj: object | None = None,
        error_trace: str | None = None,
    ):
        self.user_msg = user_msg
        self.error_obj = error_obj
        self.error_trace = error_trace


class OpenAICallException(Exception):
    error_type = "Invalid Operation Error"

    def __init__(
        self,
        user_msg: str,
        error_obj: object | None = None,
        error_trace: str | None = None,
    ):
        self.user_msg = user_msg
        self.error_obj = error_obj
        self.error_trace = error_trace


class OpenAIResponseParsingException(Exception):
    error_type = "Invalid Operation Error"

    def __init__(
        self,
        user_msg: str,
        error_obj: object | None = None,
        error_trace: str | None = None,
    ):
        self.user_msg = user_msg
        self.error_obj = error_obj
        self.error_trace = error_trace


class CommentExtractionException(Exception):
    error_type = "Invalid Operation Error"

    def __init__(
        self,
        user_msg: str,
        error_obj: object | None = None,
        error_trace: str | None = None,
    ):
        self.user_msg = user_msg
        self.error_obj = error_obj
        self.error_trace = error_trace


class ZipFileGenerationException(Exception):
    error_type = "Invalid Operation Error"

    def __init__(
        self,
        user_msg: str,
        error_obj: object | None = None,
        error_trace: str | None = None,
    ):
        self.user_msg = user_msg
        self.error_obj = error_obj
        self.error_trace = error_trace


class BlankDocumentException(Exception):
    error_type = "Invalid Operation Error"

    def __init__(
        self,
        user_msg: str,
        error_obj: object | None = None,
        error_trace: str | None = None,
    ):
        self.user_msg = user_msg
        self.error_obj = error_obj
        self.error_trace = error_trace


class FunctionInitializationError(Exception):
    error_type = "Function Initialization Error"

    def __init__(
        self,
        user_msg: str,
        error_obj: object | None = None,
        error_trace: str | None = None,
    ):
        self.user_msg = user_msg
        self.error_obj = error_obj
        self.error_trace = error_trace


class FunctionExecutionError(Exception):
    error_type = "Function Execution Error"

    def __init__(
        self,
        user_msg: str,
        error_obj: object | None = None,
        error_trace: str | None = None,
    ):
        self.user_msg = user_msg
        self.error_obj = error_obj
        self.error_trace = error_trace
