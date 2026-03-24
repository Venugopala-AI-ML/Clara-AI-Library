from beartype.typing import Generic, TypeVar
from pydantic import BaseModel, Field

T = TypeVar("T")


class ResponseDTO(BaseModel, Generic[T]):
    data: T = Field(None)
    message: str = Field(None)
    success: bool = True

    def __init__(
        self, data: T = None, message: str = "", success: bool = True
    ) -> None:
        super().__init__()
        self.data = data
        self.message = message
        self.success = success
