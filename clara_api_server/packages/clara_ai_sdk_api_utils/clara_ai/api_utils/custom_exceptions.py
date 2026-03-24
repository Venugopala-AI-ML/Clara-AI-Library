UNKNOWN_ERROR_TYPE = "Unknown Error"
UNKNOWN_ERROR_USER_MSG = "Apologies for the inconvenience caused. We are currently experiencing technical difficulties. Please try again later. If the issue persists report the incident with complete details to digital helpdesk."


class InvalidRequestException(Exception):
    error_type = "Invalid Request Error"

    def __init__(
        self,
        user_msg: str,
        error_obj: object | None = None,
        error_trace: str | None = None,
    ):
        self.user_msg = user_msg
        self.error_obj = error_obj
        self.error_trace = error_trace


class AuthenticationException(Exception):
    """This class is to handle the token validation exception.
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


class AuthorizationException(Exception):
    """This class is to handle the RBAC custom exception.
    """

    error_type = "Authorization Error"

    def __init__(
        self,
        user_msg: str = "Access denied",
        error_obj: object | None = None,
        error_trace: str | None = None,
    ):
        self.user_msg = user_msg
        self.error_obj = error_obj
        self.error_trace = error_trace


class InvalidOperationException(Exception):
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


class DataBaseException(Exception):
    error_type = "Database Error"

    def __init__(
        self,
        user_msg: str,
        error_obj: object | None = None,
        error_trace: str | None = None,
    ):
        self.user_msg = user_msg
        self.error_obj = error_obj
        self.error_trace = error_trace


class OpenAIException(Exception):
    error_type = "OpenAI Error"

    def __init__(
        self,
        user_msg: str,
        error_obj: object | None = None,
        error_trace: str | None = None,
    ):
        self.user_msg = user_msg
        self.error_obj = error_obj
        self.error_trace = error_trace


class DataAlreadyExistException(Exception):
    error_type = "Data Already Exist Error"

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
