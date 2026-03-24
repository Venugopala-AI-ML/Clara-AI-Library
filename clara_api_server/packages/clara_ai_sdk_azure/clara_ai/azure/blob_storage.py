import uuid
from datetime import datetime
from typing import Optional

from azure.core.exceptions import (
    AzureError,
    ClientAuthenticationError,
    ResourceExistsError,
    ResourceNotFoundError,
    ServiceRequestError,
)
from azure.identity import DefaultAzureCredential
from azure.storage.blob import BlobServiceClient
from azure.storage.blob.aio import BlobServiceClient as AsyncBlobServiceClient

# # Initialize logging
from clara_ai.api_utils.logging.ray_log_handler import RayLogHandler
from clara_ai.api_utils.sync_async_paired_clients import (
    SyncAsyncPairedClients,
)

logger, log_handler = RayLogHandler.get_handled_logger(fallback_name=__name__)


class SyncAzureContainerManager:
    """A class to manage file operations in an Azure Blob Storage container.

    Attributes
    ----------
    connection_string : str
        Connection string to the Azure Blob Storage account.

    """

    def __init__(
        self,
        connection_string: str = None,
        account_url: str = None,
        account_key: str = None,
    ):
        """Initializes the BlobFileManager with either a connection string or
        account URL and key.

        Parameters
        ----------
        connection_string : str, optional
            Connection string to the Azure Blob Storage account.
        account_url : str, optional
            URL to the Azure Blob Storage account.
        account_key : str, optional

        """
        if connection_string:
            self.blob_service_client = (
                BlobServiceClient.from_connection_string(connection_string)
            )
            self.account_url = None
            self.account_key = None
        elif account_url and account_key:
            self.blob_service_client = BlobServiceClient(
                account_url=account_url, credential=account_key
            )
            self.account_url = account_url
            self.account_key = account_key
        else:
            raise ValueError(
                "Either connection_string or both account_url and account_key "
                "must be provided."
            )

    def get_blob_names(
        self, container_name: str, prefix: str = ""
    ) -> list[str]:
        """Retrieves a list of blob names from a specified container in Azure Blob
        Storage.
        If a prefix is provided, it filters blobs by the given prefix.

        Parameters
        ----------
        container_name : str
            The name of the container to list blobs from.
        prefix : str, optional
            The prefix to filter blobs by (default is "").

        Returns
        -------
        list
            A list of blob names that match the given prefix.

        """
        container_client = self.blob_service_client.get_container_client(
            container_name
        )
        blob_list = container_client.list_blobs(name_starts_with=prefix)
        res = []
        try:
            for blob in blob_list:
                # Append the blob name to the result list,
                # removing the prefix if provided
                res.append(blob.name)
        except Exception as e:
            logger.error(
                "Error getting file names from blob",
                exc_info=e,
            )
        return res

    def read_blob(self, container_name: str, blob_name: str) -> bytes:
        """Reads the content of a blob from a specified container in Azure Blob
        Storage.

        Parameters
        ----------
        container_name : str
            The name of the container where the blob is stored.
        blob_name : str
            The name of the blob to read.

        Returns
        -------
        bytes
            The content of the blob.

        """
        blob_client = self.blob_service_client.get_blob_client(
            container=container_name, blob=blob_name
        )
        data = blob_client.download_blob().readall()
        return data

    def upload_blob(
        self,
        container_name: str,
        blob_name: str,
        data: bytes | str,
        overwrite: bool = True,
        connection_timeout: int = 14400,
    ) -> None:
        """Uploads data to a blob in the specified container.

        Parameters
        ----------
        container_name : str
            The name of the container to upload the blob to.
        blob_name : str
            The name of the blob to upload.
        data : bytes or str
            The data to upload to the blob.
        overwrite : bool, optional
            Whether to overwrite the blob if it already exists
            (default is True).
        connection_timeout : int, optional
            The connection timeout in seconds (default is 14400).

        """
        try:
            blob_client = self.blob_service_client.get_blob_client(
                container=container_name, blob=blob_name
            )
            blob_client.upload_blob(
                data,
                overwrite=overwrite,
                connection_timeout=connection_timeout,
            )
            logger.info(
                f"Successfully uploaded blob: {blob_name} to container: "
                f"{container_name}"
            )
        except Exception as e:
            logger.error(
                "Error uploading blob",
                exc_info=e,
            )

    def list_blobs_in_container_paginated(
        self,
        container_name: str,
        search_value: str = "",
        page_number: int = 1,
        page_size: int = 10,
    ):
        """List blobs in a container with pagination and optional search
        filtering.

        Parameters
        ----------
        container_name : str
            The name of the container to list blobs from.
        search_value : str, optional
            A string to filter blobs by name. Defaults to ''.
        page_number : int, optional
            The page number to retrieve. Defaults to 1.
        page_size : int, optional
            The number of blobs per page. Defaults to 10.

        Returns
        -------
        dict
            A dictionary containing:
                - 'blobs' (list): A list of blob names for the specified page.
                - 'total_pages' (int): The total number of pages available.

        """
        container_client = self.blob_service_client.get_container_client(
            container_name
        )
        blobs_list = []
        # List all blobs in the container
        blob_list = container_client.list_blobs()
        for blob in blob_list:
            blobs_list.append(blob.name)

        # Filter blobs based on search value
        if search_value and search_value != "":
            blobs_list = [blob for blob in blobs_list if search_value in blob]

        # Sort blobs alphabetically
        blobs_list.sort()

        # Paginate the sorted list
        total_blobs = len(blobs_list)
        total_pages = (
            total_blobs + page_size - 1
        ) // page_size  # Calculate total pages
        start_index = (page_number - 1) * page_size
        end_index = start_index + page_size
        paginated_blobs = blobs_list[start_index:end_index]

        return {"blobs": paginated_blobs, "total_pages": total_pages}

    def delete_blobs(self, container_name: str, blob_names: list) -> None:
        """Deletes multiple blobs from a specified container.

        Parameters
        ----------
        container_name : str
            The name of the container from which to delete blobs.
        blob_names : list
            A list of blob names to delete.

        """
        try:
            container_client = self.blob_service_client.get_container_client(
                container_name
            )
            for blob_name in blob_names:
                blob_client = container_client.get_blob_client(blob_name)
                blob_client.delete_blob()
                logger.info(
                    f"Successfully deleted blob: {blob_name} from "
                    f"container: {container_name}"
                )
        except Exception as e:
            logger.error(
                "Error deleting blobs",
                exc_info=e,
            )

    def blob_exists(self, container_name: str, blob_name: str) -> bool:
        """Checks if a blob exists in the specified container.

        Parameters
        ----------
        container_name : str
            The name of the container to check.
        blob_name : str
            The name of the blob to check.

        Returns
        -------
        bool
            True if the blob exists, False otherwise.

        """
        try:
            blob_client = self.blob_service_client.get_blob_client(
                container=container_name, blob=blob_name
            )
            return blob_client.exists()
        except Exception as e:
            logger.error(
                "Error checking blob existence",
                exc_info=e,
            )
            return False

    def get_blob_properties(self, container_name: str, blob_name: str):
        """Retrieves properties of a blob in the specified container.

        Parameters
        ----------
        container_name : str
            The name of the container containing the blob.
        blob_name : str
            The name of the blob to retrieve properties for.

        Returns
        -------
        dict
            A dictionary containing the properties of the blob.

        """
        try:
            blob_client = self.blob_service_client.get_blob_client(
                container=container_name, blob=blob_name
            )
            properties = blob_client.get_blob_properties()
            logger.info(
                f"Successfully retrieved properties for blob: {blob_name} "
                f"in container: {container_name}"
            )
            return properties
        except Exception as e:
            logger.error(
                "Error retrieving blob properties",
                exc_info=e,
            )
            return None

    def list_containers(self) -> list[str]:
        """Lists all containers in the storage account.

        Returns
        -------
        list
            A list of container names in the storage account.

        """
        try:
            containers = self.blob_service_client.list_containers()
            container_names = [container.name for container in containers]
            logger.info(
                "Successfully listed all containers in the storage account."
            )
            return container_names
        except Exception as e:
            logger.error(
                "Error listing containers",
                exc_info=e,
            )
            return []

    def create_container(self, container_name: str) -> None:
        """Creates a new container in the storage account.

        Parameters
        ----------
        container_name : str
            The name of the container to create.

        """
        try:
            self.blob_service_client.create_container(container_name)
            logger.info(f"Successfully created container: {container_name}")
        except Exception as e:
            logger.error(
                "Error creating container",
                exc_info=e,
            )
            raise e

    def delete_container(self, container_name: str) -> None:
        """Deletes a container in the storage account.

        Parameters
        ----------
        container_name : str
            The name of the container to delete.

        """
        try:
            container_client = self.blob_service_client.get_container_client(
                container_name
            )
            container_client.delete_container()
            logger.info(f"Successfully deleted container: {container_name}")
        except Exception as e:
            logger.error(
                "Error deleting container",
                exc_info=True,
            )
            raise e

    def container_exists(self, container_name: str) -> bool:
        """Checks if a container exists in the storage account.

        Parameters
        ----------
        container_name : str
            The name of the container to check.

        Returns
        -------
        bool
            True if the container exists, False otherwise.

        """
        try:
            container_client = self.blob_service_client.get_container_client(
                container_name
            )
            exists = container_client.exists()
            logger.info(f"Container '{container_name}' exists: {exists}")
            return exists
        except Exception as e:
            logger.error(
                f"Error checking if container '{container_name}' exists",
                exc_info=e,
            )
            return False


class AsyncAzureContainerManager:
    """A class to manage file operations in an Azure Blob Storage container.

    Attributes
    ----------
    connection_string : str
        Connection string to the Azure Blob Storage account.

    """

    def __init__(
        self,
        connection_string: str = None,
        account_url: str = None,
        account_key: str = None,
    ):
        """Initializes the BlobFileManager with either a connection string or
        account URL and key.

        Parameters
        ----------
        connection_string : str, optional
            Connection string to the Azure Blob Storage account.
        account_url : str, optional
            URL to the Azure Blob Storage account.
        account_key : str, optional
            Key to the Azure Blob Storage account.

        """
        if connection_string:
            self.blob_service_client = (
                AsyncBlobServiceClient.from_connection_string(
                    connection_string
                )
            )
            self.account_url = None
            self.account_key = None
        elif account_url and account_key:
            self.blob_service_client = AsyncBlobServiceClient(
                account_url=account_url, credential=account_key
            )
            self.account_url = account_url
            self.account_key = account_key
        elif account_url:
            self.blob_service_client = AsyncBlobServiceClient(
                account_url=account_url, credential=DefaultAzureCredential()
            )
            self.account_url = account_url
            self.account_key = None
        else:
            raise ValueError(
                "Either connection_string or both account_url and account_key "
                "must be provided."
            )

    async def get_blob_names(
        self, container_name: str, prefix: str = ""
    ) -> list[str]:
        """Asynchronously retrieves a list of blob names from a specified
        container in Azure Blob Storage.
        If a prefix is provided, it filters blobs by the given prefix.

        Parameters
        ----------
        container_name : str
            The name of the container to list blobs from.
        prefix : str, optional
            The prefix to filter blobs by (default is "").

        Returns
        -------
        list
            A list of blob names that match the given prefix.

        """
        container_client = self.blob_service_client.get_container_client(
            container_name
        )
        blob_list = container_client.list_blobs(name_starts_with=prefix)
        res = []
        try:
            async for blob in blob_list:
                # Append the blob name to the result list,
                # removing the prefix if provided
                res.append(blob.name)
        except Exception as e:
            logger.error(
                "Error getting file names from blob",
                exc_info=e,
            )
        return res

    async def read_blob(self, container_name: str, blob_name: str) -> bytes:
        """Asynchronously reads the content of a blob from a specified container
        in Azure Blob Storage.

        Parameters
        ----------
        container_name : str
            The name of the container where the blob is stored.
        blob_name : str
            The name of the blob to read.

        Returns
        -------
        bytes
            The content of the blob.

        """
        blob_client = self.blob_service_client.get_blob_client(
            container=container_name, blob=blob_name
        )
        stream_downloader = await blob_client.download_blob()
        data = await stream_downloader.readall()
        return data

    async def upload_blob(
        self,
        container_name: str,
        blob_name: str,
        data: bytes | str,
        overwrite: bool = True,
        connection_timeout: int = 14400,
    ) -> None:
        """Asynchronously uploads data to a blob in the specified container.

        Parameters
        ----------
        container_name : str
            The name of the container to upload the blob to.
        blob_name : str
            The name of the blob to upload.
        data : bytes or str
            The data to upload to the blob.
        overwrite : bool, optional
            Whether to overwrite the blob if it already exists
            (default is True).
        connection_timeout : int, optional
            The connection timeout in seconds (default is 14400).

        """
        try:
            blob_client = self.blob_service_client.get_blob_client(
                container=container_name, blob=blob_name
            )
            await blob_client.upload_blob(
                data,
                overwrite=overwrite,
                connection_timeout=connection_timeout,
            )
            logger.info(
                f"Successfully uploaded blob: {blob_name} to container: "
                f"{container_name}"
            )
        except Exception as e:
            logger.error(
                "Error uploading blob",
                exc_info=e,
            )

    async def upload_image_to_blob(
        self,
        image_bytes: bytes,
        file_name: str,
        container_name: str,
        content_type: str = "image",
        blob_name: Optional[str] = None,
        metadata: Optional[dict] = None,
        connection_timeout: int = 14400,
    ) -> None:
        """Asynchronously uploads an image to a blob in the specified container.

        Parameters
        ----------
        image_bytes : bytes
            The image data to upload.
        file_name : str
            The name of the file to upload.
        container_name : str
            The name of the container to upload the image to.
        content_type : str, optional
            The content type of the image (default is "image").
        blob_name : str, optional
            The name of the blob to upload the image to.
        metadata : dict, optional
            Metadata to associate with the image (default is None).
        connection_timeout : int, optional
            The connection timeout in seconds (default is 14400).

        Raises
        ------
            No exceptions are raised as they are caught and logged internally.

        """
        function_start_time = datetime.now()
        logger.info("Starting upload of image to blob storage")

        if not blob_name:
            # Generate a unique name with timestamp and UUID
            timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
            unique_id = str(uuid.uuid4())[:8]
            blob_name = f"image-{file_name}-{unique_id}.blob"
            logger.debug(f"Generated blob name: {blob_name}")

        # Create default metadata if not provided
        if metadata is None:
            metadata = {}

        # Add upload timestamp to metadata
        metadata["upload_timestamp"] = datetime.now().isoformat()
        metadata["content_type"] = content_type

        blob_url = None
        blob_service_client = None

        try:
            # Validate inputs
            if not image_bytes:
                logger.error("No image data provided")
                return False, "No image data provided", None

            if not container_name:
                logger.error("No container name provided")
                return False, "No container name provided", None

            # # Create blob service client
            # log.debug("Creating blob service client")
            # blob_service_client = self.blob_service_client

            # # Get container client
            # log.debug(f"Getting container client for: {container_name}")
            # container_client = blob_service_client.get_container_client(container_name)

            # # Check if container exists, create if not
            # try:
            #     log.debug(f"Checking if container {container_name} exists")
            #     await container_client.get_container_properties()
            # except ResourceNotFoundError:
            #     log.info(f"Container {container_name} does not exist, creating it")
            #     await container_client.create_container()

            # Get blob client
            blob_client = self.blob_service_client.get_blob_client(
                container=container_name, blob=blob_name
            )
            # Upload data
            await blob_client.upload_blob(
                image_bytes,
                overwrite=True,
                metadata=metadata,
                connection_timeout=connection_timeout,
            )

            # Get blob URL
            blob_url = blob_client.url
            logger.info(f"Successfully uploaded blob. URL: {blob_url}")

        except ClientAuthenticationError as e:
            logger.error(f"Authentication error: {str(e)}")
            return False, f"Authentication error: {str(e)}", None

        except ResourceExistsError as e:
            logger.error(f"Resource already exists: {str(e)}")
            return False, f"Resource already exists: {str(e)}", None

        except ResourceNotFoundError as e:
            logger.error(f"Resource not found: {str(e)}")
            return False, f"Resource not found: {str(e)}", None

        except ServiceRequestError as e:
            logger.error(f"Service request error: {str(e)}")
            return False, f"Service request error: {str(e)}", None

        except AzureError as e:
            logger.error(f"Azure error: {str(e)}")
            return False, f"Azure error: {str(e)}", None

        except Exception as e:
            logger.error(f"Unexpected error: {str(e)}", exc_info=True)
            return False, f"Unexpected error: {str(e)}", None

        finally:
            if blob_service_client:
                logger.debug("Closing blob service client")
                await blob_service_client.close()

            execution_time = (
                datetime.now() - function_start_time
            ).total_seconds()
            logger.info(
                f"Upload operation completed in {execution_time:.2f} seconds"
            )

    async def list_blobs_in_container_paginated(
        self,
        container_name: str,
        search_value: str = "",
        page_number: int = 1,
        page_size: int = 10,
    ):
        """Asynchronously list blobs in a container with pagination and optional
        search filtering.

        Parameters
        ----------
        container_name : str
            The name of the container to list blobs from.
        search_value : str, optional
            A string to filter blobs by name. Defaults to ''.
        page_number : int, optional
            The page number to retrieve. Defaults to 1.
        page_size : int, optional
            The number of blobs per page. Defaults to 10.

        Returns
        -------
        dict
            A dictionary containing:
                - 'blobs' (list): A list of blob names for the specified page.
                - 'total_pages' (int): The total number of pages available.

        """
        container_client = self.blob_service_client.get_container_client(
            container_name
        )
        blobs_list = []
        # List all blobs in the container
        blob_list = container_client.list_blobs()
        async for blob in blob_list:
            blobs_list.append(blob.name)

        # Filter blobs based on search value
        if search_value and search_value != "":
            blobs_list = [blob for blob in blobs_list if search_value in blob]

        # Sort blobs alphabetically
        blobs_list.sort()

        # Paginate the sorted list
        total_blobs = len(blobs_list)
        total_pages = (
            total_blobs + page_size - 1
        ) // page_size  # Calculate total pages
        start_index = (page_number - 1) * page_size
        end_index = start_index + page_size
        paginated_blobs = blobs_list[start_index:end_index]

        return {"blobs": paginated_blobs, "total_pages": total_pages}

    async def delete_blobs(
        self, container_name: str, blob_names: list
    ) -> None:
        """Asynchronously deletes multiple blobs from a specified container.

        Parameters
        ----------
        container_name : str
            The name of the container from which to delete blobs.
        blob_names : list
            A list of blob names to delete.

        """
        try:
            container_client = self.blob_service_client.get_container_client(
                container_name
            )
            for blob_name in blob_names:
                blob_client = container_client.get_blob_client(blob_name)
                await blob_client.delete_blob()
                logger.info(
                    f"Successfully deleted blob: {blob_name} from container: "
                    f"{container_name}"
                )
        except Exception as e:
            logger.error(
                "Error deleting blobs",
                exc_info=e,
            )

    async def blob_exists(self, container_name: str, blob_name: str) -> bool:
        """Asynchronously checks if a blob exists in the specified container.

        Parameters
        ----------
        container_name : str
            The name of the container to check.
        blob_name : str
            The name of the blob to check.

        Returns
        -------
        bool
            True if the blob exists, False otherwise.

        """
        try:
            blob_client = self.blob_service_client.get_blob_client(
                container=container_name, blob=blob_name
            )
            return await blob_client.exists()
        except Exception as e:
            logger.error(
                "Error checking blob existence ",
                exc_info=e,
            )
            return False

    async def get_blob_properties(self, container_name: str, blob_name: str):
        """Asynchronously retrieves properties of a blob in the specified
        container.

        Parameters
        ----------
        container_name : str
            The name of the container containing the blob.
        blob_name : str
            The name of the blob to retrieve properties for.

        Returns
        -------
        dict
            A dictionary containing the properties of the blob.

        """
        try:
            blob_client = self.blob_service_client.get_blob_client(
                container=container_name, blob=blob_name
            )
            properties = await blob_client.get_blob_properties()
            logger.info(
                f"Successfully retrieved properties for blob: {blob_name} "
                f"in container: {container_name}"
            )
            return properties
        except Exception as e:
            logger.error(
                "Error retrieving blob properties",
                exc_info=e,
            )
            return None

    async def list_containers(self) -> list[str]:
        """Asynchronously lists all containers in the storage account.

        Returns
        -------
        list
            A list of container names in the storage account.

        """
        try:
            containers = self.blob_service_client.list_containers()
            container_names = [
                container.name async for container in containers
            ]
            logger.info(
                "Successfully listed all containers in the storage account."
            )
            return container_names
        except Exception as e:
            logger.error(
                "Error listing containers",
                exc_info=e,
            )
            return []

    async def create_container(self, container_name: str) -> None:
        """Asynchronously creates a new container in the storage account.

        Parameters
        ----------
        container_name : str
            The name of the container to create.

        """
        try:
            await self.blob_service_client.create_container(container_name)
            logger.info(f"Successfully created container: {container_name}")
        except Exception as e:
            logger.error(
                "Error creating container",
                exc_info=e,
            )
            raise e

    async def delete_container(self, container_name: str) -> None:
        """Asynchronously deletes a container in the storage account.

        Parameters
        ----------
        container_name : str
            The name of the container to delete.

        """
        try:
            container_client = self.blob_service_client.get_container_client(
                container_name
            )
            await container_client.delete_container()
            logger.info(f"Successfully deleted container: {container_name}")
        except Exception as e:
            logger.error(
                "Error deleting container",
                exc_info=e,
            )
            raise e

    async def container_exists(self, container_name: str) -> bool:
        """Asynchronously checks if a container exists in the storage account.

        Parameters
        ----------
        container_name : str
            The name of the container to check.

        Returns
        -------
        bool
            True if the container exists, False otherwise.

        """
        try:
            container_client = self.blob_service_client.get_container_client(
                container_name
            )
            exists = await container_client.exists()
            logger.info(f"Container '{container_name}' exists: {exists}")
            return exists
        except Exception as e:
            logger.error(
                f"Error checking if container '{container_name}' exists",
                exc_info=e,
            )
            return False

    async def create_container_if_not_exists(
        self, container_name: str
    ) -> None:
        """Asynchronously creates a container in the storage account if the container does not exist.

        Parameters
        ----------
        container_name : str
            The name of the container to check.

        """
        if not await self.container_exists(container_name):
            await self.create_container(container_name)
        return


class AzureContainerManager(
    SyncAsyncPairedClients[
        SyncAzureContainerManager, AsyncAzureContainerManager
    ]
):

    def __init__(
        self, io: SyncAzureContainerManager, aio: AsyncAzureContainerManager
    ):
        """Initializes the paired sync and async clients.

        :param io: Synchronous client instance
        :param aio: Asynchronous client instance
        """
        super().__init__(io=io, aio=aio)
