"""This module provides the ACSGenericWithContentSummaryPair class, which is used to manage paired indices in Azure Cognitive Search. One index contains content chunks, while the other contains summaries.

Important Classes:
- ACSGenericWithContentSummaryPair: A generic class for managing paired indices with content and summary documents.

"""
import abc

from beartype.typing import Generic, Type, TypeVar, final

from clara_ai.azure.acs_index_manager import ACSIndexManager
from clara_ai.azure.generic_mixins.creates_instance_for_doctype import (
    GenericCreatesInstanceForDocumentType,
)
from clara_ai.datamodels.document_types.base_document import (
    AzureSearchIndexDocument,
)

DocT1 = TypeVar('DocT1', bound=AzureSearchIndexDocument)
DocT2 = TypeVar('DocT2', bound=AzureSearchIndexDocument)
T1 = GenericCreatesInstanceForDocumentType[DocT1]
T2 = GenericCreatesInstanceForDocumentType[DocT2]
F = TypeVar('F', bound=T1)
S = TypeVar('S', bound=T2)


class ACSGenericWithContentSummaryPair(Generic[F, S], abc.ABC):
    """A generic class for managing paired indices with content and summary documents in Azure Cognitive Search.

    Attributes:
        _content (F): The content document instance.
        _summary (S): The summary document instance.

    Methods:
        content: Returns the content document instance.
        summary: Returns the summary document instance.
        _create_pair: Creates a content-summary pair using the provided parameters.
        create_pair: Abstract method to be implemented by subclasses for creating content-summary pairs.

    """

    # @validate_call_auditchat
    def __init__(
        self,
        content: F,
        summary: S,
    ) -> None:
        """Initializes the ACSGenericWithContentSummaryPair with content and summary documents.

        Parameters
        ----------
            content (F): The content document instance.
            summary (S): The summary document instance.

        """
        super().__init__()
        self._content: F = content
        self._summary: S = summary
    
    @final
    @property
    def content(self) -> F:
        """Returns the content document instance.

        Returns:
            F: The content document instance.

        """
        return self._content
    
    @final
    @property
    def summary(self) -> S:
        """Returns the summary document instance.

        Returns:
            S: The summary document instance.

        """
        return self._summary

    @final
    @classmethod
    def _create_pair(
        cls, 
        index_name: str, 
        manager: ACSIndexManager, 
        class_generic_for_docs: Type[GenericCreatesInstanceForDocumentType],
        document_class_for_content: Type[DocT1],
        document_class_for_summary: Type[DocT2],
        knowledge_assistant_mode: bool = False

        ) -> 'ACSGenericWithContentSummaryPair':
        """Creates a content-summary pair using the provided parameters.

        Parameters
        ----------
            index_name (str): The name of the index.
            manager (ACSIndexManager): The ACS index manager instance.
            class_generic_for_docs (Type[GenericCreatesInstanceForDocumentType]): The generic class for creating document instances.
            document_class_for_content (Type[DocT1]): The document class for content.
            document_class_for_summary (Type[DocT2]): The document class for summary.
            knowledge_assistant_mode (bool): Whether the index should be treated as a knowledge base

        Returns
        -------
            ACSGenericWithContentSummaryPair: An instance of ACSGenericWithContentSummaryPair.

        Example Usage:
            pair = MyDocumentPair._create_pair('my_index', manager, MyDocumentType, ContentDocument, SummaryDocument)

        """
        content_obj = class_generic_for_docs.for_document_type(
                index_name=index_name,
                manager=manager,
                chunk_class=document_class_for_content,
                knowledge_assistant_mode=knowledge_assistant_mode
            )
        summary_obj = class_generic_for_docs.for_document_type(
                index_name=f'documentsummary-{index_name}',
                manager=manager,
                chunk_class=document_class_for_summary,
                knowledge_assistant_mode=knowledge_assistant_mode
            )
        return cls(
            content=content_obj,
            summary=summary_obj,
        )

    @classmethod
    @abc.abstractmethod
    def create_pair(cls, index_name: str, manager: ACSIndexManager) -> 'ACSGenericWithContentSummaryPair':
        """Abstract method to be implemented by subclasses for creating content-summary pairs.

        Parameters
        ----------
            index_name (str): The name of the index.
            manager (ACSIndexManager): The ACS index manager instance.

        Returns
        -------
            ACSGenericWithContentSummaryPair: An instance of ACSGenericWithContentSummaryPair.

        """
        pass


