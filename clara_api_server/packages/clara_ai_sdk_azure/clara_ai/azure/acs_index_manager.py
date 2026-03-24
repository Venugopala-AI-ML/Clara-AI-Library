"""This module provides functionality for managing Azure Cognitive Search (ACS) indexes.

Important Classes:
- ACSIndexManager: Manages creation, deletion, and checking of ACS indexes.

Example Usage:
    from rag_engine.common.api_layers.azure.acs_index_manager import ACSIndexManager
    from rag_engine.common.document_types.base_document import YourDocumentSchema

    manager = ACSIndexManager()
    await manager.async_create_or_update_acs_index("your-index-name", YourDocumentSchema)
    exists = await manager.async_check_acs_index("your-index-name")
    if exists:
        await manager.async_delete_acs_index("your-index-name")
"""

from beartype.typing import List, Optional, Type

from azure.identity import DefaultAzureCredential
from azure.search.documents.indexes import SearchIndexClient
from azure.search.documents.indexes.aio import (
    SearchIndexClient as AsyncSearchIndexClient,
)
from clara_ai.api_utils.logging.ray_log_handler import RayLogHandler
from clara_ai.api_utils.sync_async_paired_clients import (
    SyncAsyncPairedClients,
)
from clara_ai.datamodels.document_types.base_document import (
    AzureSearchIndexDocument,
)
from clara_ai.datamodels.pydantic.validate import validate_call_auditchat
from rag_app.rag.models.request_dto import (
    EmbeddingServiceConfig,
)

logger, log_handler = RayLogHandler.get_handled_logger(fallback_name=__name__)

# Disabling this for now, the DTO now requests the caller provide the size
# mapping_model_name_to_dim = {
#     "text-embedding-3-small": 1536,
#     "text-embedding-3-large": 3072,
#     "text-embedding-ada-002": 1536,
# }


class ACSIndexManager:
    """Manages Azure Cognitive Search (ACS) indexes.

    Attributes:
        credential (AzureKeyCredential): Credential for authenticating with Azure services.
        search_index_clients (SyncAsyncPairedClients): Synchronous and asynchronous clients for interacting with ACS.

    Methods:
        async_check_acs_index: Checks whether an ACS index exists.
        async_create_or_update_acs_index: Creates or updates an ACS index.
        async_delete_acs_index: Deletes an ACS index.
        async_recreate_acs_index: Recreates an ACS index by deleting it first if it exists.

    Example Usage:
        manager = ACSIndexManager()
        await manager.async_create_or_update_acs_index("your-index-name", YourDocumentSchema)
        exists = await manager.async_check_acs_index("your-index-name")
        if exists:
            await manager.async_delete_acs_index("your-index-name")

    """

    @validate_call_auditchat
    def __init__(
        self,
        azure_ai_search_endpoint: str,
        embedding_config: EmbeddingServiceConfig = None,
    ):
        """Initializes the ACSIndexManager with the necessary credentials and clients."""
        self.search_endpoint = azure_ai_search_endpoint
        self.credential: DefaultAzureCredential = DefaultAzureCredential()
        self.search_index_clients: SyncAsyncPairedClients[
            SearchIndexClient, AsyncSearchIndexClient
        ] = SyncAsyncPairedClients(
            io=SearchIndexClient(self.search_endpoint, self.credential),
            aio=AsyncSearchIndexClient(self.search_endpoint, self.credential),
        )
        if embedding_config is not None:
            self.embedding_model_name = embedding_config.embedding_model_name
            self.embedding_model_dim = embedding_config.vectorstore_dimensions

    @validate_call_auditchat
    async def async_check_acs_index(
        self,
        index: str,
        api_version: str,
    ) -> bool:
        """Checks whether the ACS Index exists or not.

        Parameters
        ----------
            index (str): The name of the index to check.

        Returns
        -------
            bool: True if the index exists, False otherwise.

        Exceptions Raised:
            ValueError: If there is an error parsing the response.
            Exception: For any other exceptions that occur during the process.

        Example Usage:
            exists = await manager.async_check_acs_index("your-index-name")

        """
        logger.info("Checking if ACS Index Exists")
        try:
            indices = await self.search_index_clients.aio.list_index_names()
            # service_endpoint = self.search_endpoint
            # key = self.search_key
            # url = service_endpoint + f"/indexes?api-version={api_version}&$select=name"

            # headers = {
            #     "Content-Type": "application/json",
            #     "api-key": key,
            #     "User-Agent": "your bot 0.1",
            # }

            # indexdata = None
            # async with aiohttp.ClientSession(trust_env=True) as session:
            #     async with session.get(url, headers=headers) as response:
            #         res_status = response.status
            #         res_text = await response.text()
            # try:
            #     indexdata = json.loads(res_text)
            # except Exception as e:
            #     raise ValueError(
            #         f"{type(e)}: {str(e)} | Response status: {res_status} | Response: {res_text}"
            #     )

            if not indices:
                return False

            for indexname in indices:
                if indexname.name == index:
                    logger.info(f"Index {index} exists")
                    return True
            logger.info(f"Index {index} does not exist")
            return False
        except Exception as exec:
            logger.error(
                "Exception occured in check_index_exist: ", exc_info=exec
            )

    @validate_call_auditchat
    async def async_create_or_update_acs_index(
        self,
        index_name: str,
        chunk_schema: Type[AzureSearchIndexDocument],
        vector_dimension: int,
        custom_filter_fields: Optional[List[str]] = None,
    ):
        """Create or update an ACS Index.

        Parameters
        ----------
            index_name (str): The name of the index to create or update.
            chunk_schema (Type[AzureSearchIndexDocument]): The schema of the document to be indexed.
            custom_filter_fields (Optional[List[str]]): A list of custom string fields for filtering

        Example Usage:
            await manager.async_create_or_update_acs_index("your-index-name", YourDocumentSchema)

        """
        logger.info(f"Creating / Updating Azure Search Index {index_name}")
        search_index = chunk_schema.get_searchindex_configuration(
            index_name=index_name,
            custom_filter_fields=custom_filter_fields,
            vector_dimension=vector_dimension,
        )

        await self.search_index_clients.aio.create_or_update_index(
            search_index
        )

    @validate_call_auditchat
    async def async_delete_acs_index(self, index_name: str):
        """Deletes an ACS Index.

        Parameters
        ----------
            index_name (str): The name of the index to delete.

        Example Usage:
            await manager.async_delete_acs_index("your-index-name")

        """
        logger.info(f"Deleting Azure Search Index {index_name}")

        await self.search_index_clients.aio.delete_index(index=index_name)

    @validate_call_auditchat
    async def async_recreate_acs_index(
        self,
        index_name: str,
        chunk_schema: Type[AzureSearchIndexDocument],
        api_version: str,
        vector_dimension: int,
        custom_filter_fields: Optional[List[str]] = None,
    ):
        """Deletes an index if it exists, then creates an ACS Index.

        Parameters
        ----------
            index_name (str): The name of the index to recreate.
            chunk_schema (Type[AzureSearchIndexDocument]): The schema of the document to be indexed.

        Example Usage:
            await manager.async_recreate_acs_index("your-index-name", YourDocumentSchema)

        """
        logger.info(f"Re-Creating Fresh Azure Search Index {index_name}")
        if await self.async_check_acs_index(
            index=index_name, api_version=api_version
        ):
            await self.async_delete_acs_index(index_name=index_name)

        await self.async_create_or_update_acs_index(
            index_name=index_name,
            chunk_schema=chunk_schema,
            vector_dimension=vector_dimension,
            custom_filter_fields=custom_filter_fields
        )
