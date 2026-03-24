"""This module provides the ContainsACSIndex class which integrates Azure Cognitive Search (ACS) functionalities
with document indexing and search capabilities.

Important Classes:
- ContainsACSIndex: A generic class that manages ACS index operations for a specified document type.

Example Usage:
    from contains_acs_index import ContainsACSIndex
    from some_module import MyDocumentType

    index = ContainsACSIndex(chunk_class=MyDocumentType, index_name="my-index")
    print(index.index_name)
    search_client = index.io
"""

from beartype.typing import Generic, Optional, Type, TypeVar

from azure.identity import DefaultAzureCredential
from azure.search.documents import SearchClient
from azure.search.documents.aio import SearchClient as AsyncSearchClient
from azure.search.documents.models import VectorizedQuery
from clara_ai.api_utils.sync_async_paired_clients import (
    SyncAsyncPairedClients,
)
from clara_ai.datamodels.document_types.base_document import (
    AzureSearchIndexDocument,
)

__all__ = ["ContainsACSIndex"]


T = TypeVar("T", bound=AzureSearchIndexDocument)


class ContainsACSIndex(Generic[T]):
    """Manages Azure Cognitive Search (ACS) index operations for a specified document type.

    Attributes:
        _credential (AzureKeyCredential): Credential for accessing Azure services.
        _index_name (str): Name of the ACS index.
        _chunk_class (Type[T]): Document class type used for indexing.
        _search_clients (SyncAsyncPairedClients): Synchronous and asynchronous search clients.
        vector_query (VectorizedQuery): Query object for vectorized searches.
        _knowledge_assistant_mode (bool): Mode flag for knowledge assistant.

    Methods:
        chunk_class: Returns the document class type used for indexing.
        index_name: Returns the name of the ACS index.
        io: Returns the synchronous search client.
        aio: Returns the asynchronous search client.
        knowledge_assistant_mode: Returns the mode flag for knowledge assistant.

    Example Usage:
        from contains_acs_index import ContainsACSIndex
        from some_module import MyDocumentType

        index = ContainsACSIndex(chunk_class=MyDocumentType, index_name="my-index")
        print(index.index_name)
        search_client = index.io

    """

    def __init__(
        self,
        chunk_class: Type[T],
        index_name: str,
        endpoint: str,
        knowledge_assistant_mode: bool = False,
        custom_filter_fields: Optional[list[str]] = None,
        *args,
        **kwargs
    ):
        """Initialize the ContainsACSIndex with the specified document type and index name.

        Parameters
        ----------
            chunk_class (Type[T]): Document class type used for indexing.
            index_name (str): Name of the ACS index.
            knowledge_assistant_mode (bool): Mode flag for knowledge assistant. Defaults to False.
            *args: Additional positional arguments.
            **kwargs: Additional keyword arguments.

        Raises
        ------
            ValueError: If the provided index_name is invalid.

        """
        super().__init__(*args, **kwargs)
        self._credential: DefaultAzureCredential = DefaultAzureCredential()
        self._index_name: str = index_name
        self._chunk_class: Type[T] = chunk_class
        self._search_clients = SyncAsyncPairedClients(
            io=SearchClient(
                endpoint=endpoint,
                index_name=index_name,
                credential=self._credential,
            ),
            aio=AsyncSearchClient(
                endpoint=endpoint,
                index_name=index_name,
                credential=self._credential,
            ),
        )
        self.vector_query: VectorizedQuery = VectorizedQuery(
            vector=None,
            k_nearest_neighbors=3,
            fields=self._chunk_class.get_embedding_field_name(),
        )
        self._knowledge_assistant_mode = knowledge_assistant_mode
        self._custom_filter_fields = custom_filter_fields

    @property
    def chunk_class(self) -> Type[AzureSearchIndexDocument]:
        """Returns the document class type used for indexing.

        Returns:
            Type[AzureSearchIndexDocument]: The document class type.

        """
        return self._chunk_class
    
    @property
    def custom_filter_fields(self) -> Optional[list[str]]:
        """Returns the custom filter fields.

        Returns:
            Optional[list[str]]: The custom filter fields.

        """
        return self._custom_filter_fields

    @property
    def index_name(self) -> str:
        """Returns the name of the ACS index.

        Returns:
            str: The name of the ACS index.

        """
        return self._index_name

    @property
    def io(self) -> SearchClient:
        """Returns the synchronous search client.

        Returns:
            SearchClient: The synchronous search client.

        """
        return self._search_clients.io

    @property
    def aio(self) -> AsyncSearchClient:
        """Returns the asynchronous search client.

        Returns:
            AsyncSearchClient: The asynchronous search client.

        """
        return self._search_clients.aio

    @property
    def knowledge_assistant_mode(self) -> bool:
        """Returns the mode flag for knowledge assistant.

        Returns:
            bool: The mode flag for knowledge assistant.

        """
        return self._knowledge_assistant_mode
