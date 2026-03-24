"""This module defines the base class `AuditChatModel` for creating audit chat models using Pydantic and abstract base classes.

Important Classes:
- AuditChatModel: An abstract base class for audit chat models, providing a standard interface for instance creation.

Example Usage:
    from clara_ai.datamodels.pydantic.auditchat_model import AuditChatModel

    class MyAuditChatModel(AuditChatModel):
        @classmethod
        def create_instance(cls, field1: str, field2: int) -> 'MyAuditChatModel':
            return cls(field1=field1, field2=field2)

    instance = MyAuditChatModel.create_instance(field1="example", field2=123)
"""
import abc

from pydantic import BaseModel

from clara_ai.datamodels.pydantic.config import model_config


class AuditChatModel(BaseModel, abc.ABC):
    """Abstract base class for audit chat models, providing a standard interface for instance creation.

    Attributes:
        model_config (dict): Configuration settings for the model.

    Methods:
        create_instance: Abstract method to create an instance of the model.

    """

    model_config = model_config

    def __init__(self, *args, **kwargs):
        """Initialize the AuditChatModel instance.

        Parameters
        ----------
            *args: Variable length argument list.
            **kwargs: Arbitrary keyword arguments.

        """
        super().__init__(*args, **kwargs)

    @classmethod
    @abc.abstractmethod
    def create_instance(cls) -> 'AuditChatModel':
        """Abstract method to create an instance of the model. This method should be re-implemented in all subclasses.

        Any time new fields are added in a subclass, this method needs to be overridden.

        Returns:
            AuditChatModel: An instance of the subclass.

        Example Usage:
            class MyAuditChatModel(AuditChatModel):
                @classmethod
                def create_instance(cls, field1: str, field2: int) -> 'MyAuditChatModel':
                    return cls(field1=field1, field2=field2)

            instance = MyAuditChatModel.create_instance(field1="example", field2=123)

        """
        ...


__all__ = [
    'AuditChatModel'
]
