"""Module defines the base class `BaseClaraAiDataModel` for creating audit chat models using Pydantic and abstract base classes.

Important Classes:
- AuditChatModel: An abstract base class for audit chat models, providing a standard interface for instance creation.

Example Usage:
    from clara_ai.datamodels.pydantic.auditchat_model import BaseClaraAiDocumentDataModel

    class MyClaraAiModel(BaseClaraAiDocumentDataModel):
        field1: str
        field2: int

    instance = MyClaraAiModel(field1="example", field2=123)
"""
import abc

from beartype.typing import Any
from pydantic import BaseModel

from clara_ai.datamodels.pydantic.config import model_config


class BaseClaraAiDataModel(BaseModel, abc.ABC):
    """Abstract base class for Clara AI data models.
    
    Sets the pydantic model configuration for all subclasses.
    
    Attributes:
        model_config: Configuration for the Pydantic model.
    
    """

    model_config = model_config

    def __init__(self, *args, **kwargs: Any):
        """Initialize the BaseClaraAiDataModel instance.

        Parameters
        ----------
            *args: Variable length argument list.
            **kwargs: Arbitrary keyword arguments.

        """
        super().__init__(**kwargs)


# class BaseClaraAiDocumentDataModel(BaseClaraAiDataModel):
#     """Abstract base class for audit chat models, providing a standard interface for instance creation.

#     Methods:
#         create_instance: Abstract method to create an instance of the model.

#     """

#     def __init__(self, *args: Any, **kwargs: Any):
#         """Initialize the AuditChatModel instance.

#         Parameters
#         ----------
#             *args: Variable length argument list.
#             **kwargs: Arbitrary keyword arguments.

#         """
#         super().__init__(*args, **kwargs)


__all__ = [
    'BaseClaraAiDataModel'
]
