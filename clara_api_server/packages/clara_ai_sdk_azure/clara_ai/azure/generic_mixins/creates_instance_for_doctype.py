"""This module provides an abstract base class for creating instances of objects that inherit from the mixin.
These objects are programmed to use the methods provided by the Pydantic class to interact correctly with Azure Cognitive Search (ACS).

Important Classes:
- GenericCreatesInstanceForDocumentType: An abstract base class for creating instances of specific objects that interact with ACS.

Example Usage:
    from rag_engine.indexing.core.indexing_process import ACSIndexManager
    from rag_engine.common.document_types.some_document import SomeDocumentType
    from clara_ai.azure.generic_mixins.creates_instance_for_doctype import GenericCreatesInstanceForDocumentType

    class ConcreteCreatesInstance(GenericCreatesInstanceForDocumentType[SomeDocumentType]):
        def for_document_type(cls, manager, chunk_class, index_name):
            # Implementation here
            pass

    manager = ACSIndexManager()
    instance_creator = ConcreteCreatesInstance.for_document_type(manager, SomeDocumentType, "index_name")
"""
import abc

from beartype.typing import Generic, Type, TypeVar

from clara_ai.azure.acs_index_manager import ACSIndexManager
from clara_ai.datamodels.document_types.base_document import (
    AzureSearchIndexDocument,
)

T = TypeVar('T', bound=AzureSearchIndexDocument)


class GenericCreatesInstanceForDocumentType(Generic[T], abc.ABC):
    """An abstract base class for creating instances of objects that inherit from this mixin.
    These objects are programmed to use the methods provided by the Pydantic class to interact correctly with ACS.

    Methods:
        for_document_type: Creates an instance for a specific object type that interacts with ACS.

    Example Usage:
        class ConcreteCreatesInstance(GenericCreatesInstanceForDocumentType[SomeDocumentType]):
            def for_document_type(cls, manager, chunk_class, index_name):
                # Implementation here
                pass

        manager = ACSIndexManager()
        instance_creator = ConcreteCreatesInstance.for_document_type(manager, SomeDocumentType, "index_name")

    """

    @classmethod
    @abc.abstractmethod
    def for_document_type(
        cls,
        manager: ACSIndexManager,
        chunk_class: Type[T],
        index_name: str,
    ) -> 'GenericCreatesInstanceForDocumentType[T]':
        """Creates an instance for a specific object type that interacts with ACS.

        Parameters
        ----------
            manager (ACSIndexManager): The manager responsible for handling the ACS index.
            chunk_class (Type[T]): The class type of the object to be created.
            index_name (str): The name of the index where the object will interact.

        Returns
        -------
            GenericCreatesInstanceForDocumentType[T]: An instance of the class for the specified object type.

        Exceptions Raised:
            NotImplementedError: If the method is not implemented in a subclass.

        Example Usage:
            manager = ACSIndexManager()
            instance_creator = ConcreteCreatesInstance.for_document_type(manager, SomeDocumentType, "index_name")

        """
        ...
