from typing import Any, AsyncGenerator

from azure.cosmos.aio import CosmosClient as AsyncCosmosClient
from azure.identity import DefaultAzureCredential


class AzureCosmosClient:
    def __init__(self, endpoint: str, access_key: str | None = None):
        self._endpoint = endpoint
        if access_key:
            self._credential = access_key
        else:
            self._credential = DefaultAzureCredential()


class AsyncAzureCosmosClient(AzureCosmosClient):
    def __init__(self, endpoint: str, access_key: str | None = None):
        super().__init__(endpoint, access_key)

    async def read_document(
        self,
        db: str,
        container: str,
        document_id: str,
        partition_key: str | None = None,
    ) -> dict[str, Any]:
        """
        Reads a document from an Azure Cosmos DB container.

        Args:
            db (str): The name of the database.
            container (str): The name of the container within the database.
            document_id (str): The unique identifier of the document to retrieve.
            partition_key (str | None, optional): The partition key associated with the document.
                If provided, the document will be retrieved using the partition key. Defaults to None.

        Returns:
            dict: The document retrieved from the container if found.

        Raises:
            azure.cosmos.exceptions.CosmosHttpResponseError: If the document cannot be retrieved
                due to an error in the Cosmos DB operation.
        """
        async with AsyncCosmosClient(
            self._endpoint, credential=self._credential
        ) as client:
            db_client = client.get_database_client(db)
            container_client = db_client.get_container_client(container)
            if partition_key:
                return await container_client.read_item(
                    item=document_id, partition_key=partition_key
                )
            else:
                query = f"SELECT * FROM c WHERE c.id = '{document_id}'"
                items = container_client.query_items(query=query)
                async for item in items:
                    return item
            return {}
                
    async def query_documents(self, db: str, container: str, query: str) -> AsyncGenerator[dict, None]:
        """
        Query documents from an Azure Cosmos DB container asynchronously.

        Args:
            db (str): The name of the database to query.
            container (str): The name of the container to query within the database.
            query (str): The SQL-like query string to execute against the container.

        Yields:
            dict: Each document matching the query as an asynchronous iterator.

        Notes:
            - This method uses the Azure Cosmos DB Python SDK to interact with the database.
            - The returned items are yielded one by one as they are retrieved from the query.
            - Ensure that the provided query string is valid for the Cosmos DB SQL API.
        """
        async with AsyncCosmosClient(
            self._endpoint,
            credential=self._credential,
        ) as client:
            db_client = client.get_database_client(db)
            container_client = db_client.get_container_client(container)
            items = container_client.query_items(query=query)
            async for item in items:
                yield item
        
    async def upsert_document(
        self,
        db: str,
        container: str,
        document_id: str,
        key_name: str,
        data: dict,
        partition_key: str | None = None,
    ):
        async with AsyncCosmosClient(
            self._endpoint,
            credential=self._credential,
        ) as client:
            db_client = client.get_database_client(db)
            container_client = db_client.get_container_client(container)
            if partition_key:
                document = await container_client.read_item(
                    item=document_id, partition_key=partition_key
                )
            else:
                query = f"SELECT * FROM c WHERE c.id = '{document_id}'"
                items = container_client.query_items(query=query)
                async for item in items:
                    document = item
                    break
            document[key_name] = data
            await container_client.upsert_item(body=document)
