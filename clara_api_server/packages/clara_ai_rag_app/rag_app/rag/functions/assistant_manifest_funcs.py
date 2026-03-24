import json
from pathlib import PurePath
from typing import Optional

from beartype import beartype
from beartype.typing import List

from clara_ai.api_utils.logging.app_logging import LoggerType
from clara_ai.azure.blob_storage import (
    AsyncAzureContainerManager,
)
from clara_ai.datamodels.requests.configs import (
    DocumentSpecificConfig,
    ManifestStructure,
)
from rag_app.rag.models.request_dto import (
    IngestionRequestDTO,
)


@beartype
class ManifestHandler:
    """Class to handle manifest operations for Azure Blob Storage.

    This class provides methods to create, read, update, and delete manifests
    in Azure Blob Storage. It uses the Azure SDK for Python to interact with
    the blob storage service.

    Attributes:
        container_manager (AzureContainerManager): Instance of AzureContainerManager.
        blob_service_client (BlobServiceClient): Instance of BlobServiceClient.

    """

    def __init__(
        self,
        endpoint: str,
        container_name: str,
        manifest_path: str,
        logger: LoggerType,
        api_key: Optional[str] = None
    ) -> None:
        """Initialize the ManifestHandler with the provided payload.

        Args:
            payload (IngestionRequestDTO): Ingestion request payload.
            logger (LoggerType): Logger instance.

        """
        self.container_manager = AsyncAzureContainerManager(
            account_url=endpoint,
            account_key=api_key
        )
        self.container_name = container_name
        self.manifest_path = manifest_path
        self.logger = logger

    async def __aenter__(self) -> "ManifestHandler":
        """Enter the runtime context related to this object.

        Returns:
            ManifestHandler: The instance of the class.

        """
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        """Exit the runtime context related to this object.

        Args:
            exc_type (type): The exception type.
            exc_val (Exception): The exception value.
            exc_tb (TracebackType): The traceback object.

        """
        if exc_type is not None:
            self.logger.error(
                "Error occurred in ManifestHandler context manager",
                exc_info=(exc_type, exc_val, exc_tb),
            )
        await self.container_manager.close()

    async def container_exists(
        self,
    ) -> bool:
        """Check if the container exists in Azure Blob Storage.

        Returns:
            bool: True if the container exists, False otherwise.

        """
        self.logger.info(f"Checking if container {self.container_name} exists")
        return await self.container_manager.container_exists(
            container_name=self.container_name
        )

    async def manifest_exists(
        self,
    ) -> bool:
        """Check if the manifest exists in Azure Blob Storage.

        Returns:
            bool: True if the manifest exists, False otherwise.

        """
        self.logger.info(
            "Checking if manifest exists in "
            f"container: {self.container_name} "
            f"with path: {self.manifest_path}"
        )
        if not await self.container_exists():
            return False
        return await self.container_manager.blob_exists(
            container_name=self.container_name,
            blob_name=self.manifest_path,
        )

    async def load_from_blob(
        self,
    ) -> ManifestStructure:
        """Get the index manifest from Azure Blob Storage.

        Returns:
            ManifestType: Index manifest.

        """
        try:
            self.logger.info(
                "Retrieving index manifest from "
                f"container: {self.container_name} "
                f"with path: {self.manifest_path}"
            )
            data = await self.container_manager.read_blob(
                container_name=self.container_name,
                blob_name=self.manifest_path,
            )
            self.logger.info("Index manifest retrieved successfully from blob")
            manifest_json_dict = json.loads(data.decode("utf-8"))
            self.logger.info("Index manifest JSON loaded successfully")
            manifest = ManifestStructure.model_validate(manifest_json_dict)
            self.logger.info(
                "Model Validated. Index manifest loaded successfully from blob"
            )
            return manifest
        except Exception as e:
            self.logger.error("Error loading manifest from blob", exc_info=e)
            raise

    async def save_to_blob(
        self,
        manifest: ManifestStructure,
    ) -> bool:
        """Save the index manifest to Azure Blob Storage.

        Args:
            manifest (ManifestStructure): Index manifest.

        Returns:
            bool: True if the manifest was saved successfully, False otherwise.

        """
        import rich
        import rich.pretty

        try:
            self.logger.info(
                "Saving index manifest to "
                f"container: {self.container_name} "
                f"with path: {self.manifest_path}"
            )
            model_dict = manifest.model_dump(mode="json")
            data = json.dumps(model_dict).encode("utf-8")
            rich.pretty.pprint("Manifest saving from blob")
            rich.pretty.pprint(manifest)
            await self.container_manager.upload_blob(
                container_name=self.container_name,
                blob_name=self.manifest_path,
                data=data,
                overwrite=True,
            )
            return True
        except Exception as e:
            self.logger.error("Error saving manifest to blob:", exc_info=e)
            return False

    async def add_blobs_to_manifest(
        self,
        document_specific_configs: List[DocumentSpecificConfig],
    ) -> None:
        """Add multiple blobs to the index manifest.

        If the defined manifest does not yet exist, it will be created.

        Args:
            doc_blob_paths (List[PurePath]): List of paths to the blobs in the container.
            filterable_metadatas (List[OptionalFilterableMetaData]): List of metadata for the blobs.

        Returns:
            bool: True if the blobs were added successfully, False otherwise.

        """
        try:
            self.logger.info(
                "Adding item to manifest in "
                f"container: {self.container_name} "
                f"with path: {self.manifest_path}"
            )
            if not await self.manifest_exists():
                manifest = ManifestStructure(document_configs=[])
            else:
                manifest: ManifestStructure = await self.load_from_blob()
            manifest.document_configs.extend(document_specific_configs)
            await self.save_to_blob(manifest)
            return
        except Exception as e:
            self.logger.error("Error adding blob to manifest", exc_info=e)
            raise

    async def remove_blob_from_manifest(
        self,
        document_specific_configs: List[DocumentSpecificConfig],
    ) -> None:
        """Remove a blob from the index manifest.

        If the defined manifest becomes empty, it will be deleted.

        Args:
            doc_blob_path (PurePath): Path to the blob in the container.
            filterable_metadata (OptionalFilterableMetaData): Metadata for the blob.

        Returns:
            bool: True if the blob was removed successfully, False otherwise.

        """
        try:
            self.logger.info(
                "Removing item from manifest in "
                f"container: {self.container_name} "
                f"with path: {self.manifest_path}"
            )
            if not await self.manifest_exists():
                self.logger.info("Manifest does not exist. Nothing to remove.")
                return
            manifest: ManifestStructure = await self.load_from_blob()

            for document_config in document_specific_configs:
                manifest.document_configs.remove(document_config)

            if len(manifest.document_configs) > 0:
                await self.save_to_blob(manifest)
            else:
                await self.container_manager.delete_blobs(
                    self.container_name,
                    [self.manifest_path],
                )
            return
        except Exception as e:
            self.logger.error("Error adding blob to manifest", exc_info=e)
            raise

    async def delete_manifest(
        self,
    ) -> None:
        """Delete the manifest from Azure Blob Storage.

        Returns:
            bool: True if the manifest was deleted successfully, False otherwise.

        """
        if not await self.manifest_exists():
            self.logger.info(f"Manifest {self.manifest_path} does not exist.")
            raise ValueError(
                f"Container {self.container_name} does not exist."
            )
        try:
            await self.container_manager.delete_blobs(
                self.container_name,
                [self.manifest_path],
            )
            return None
        except Exception as e:
            self.logger.error("Error deleting manifest", exc_info=e)
            raise

    async def list_documents_in_manifest(self) -> List[str]:
        """List all documents in the index manifest.

        Returns:
            List[str]: List of document paths in the manifest.

        """
        if not await self.manifest_exists():
            self.logger.info(f"Manifest {self.manifest_path} does not exist.")
            raise ValueError(f"Manifest {self.manifest_path} does not exist.")
        try:
            manifest: ManifestStructure = await self.load_from_blob()
            document_paths = [
                config.source_blob_path for config in manifest.document_configs
            ]
            return document_paths
        except Exception as e:
            self.logger.error("Error listing manifest documents", exc_info=e)
            raise


async def get_list_of_docs_from_blob(
    payload: IngestionRequestDTO, logger: LoggerType
) -> List[PurePath]:
    """Get list of documents from Azure Blob Storage.

    Args:
        payload (IngestionRequestDTO): Ingestion request payload.
        logger (LoggerType): Logger instance.

    Returns:
        List[PurePath]: List of document paths.

    """
    # TODO: Change this to read a manifest file. The format is a
    # json object Dict[str, Optional[Dict[str, str]]]
    # the first key is the blob path from the continer root, and the
    # inner keys and values are the metadata fields/values for each file
    container_manager = AsyncAzureContainerManager(
        account_url=payload.blob_config.endpoint
    )
    logger.info(
        "Listing blobs in "
        f"container: {payload.blob_config.source_blob_container}"
    )
    names: list[str] = await container_manager.get_blob_names(
        container_name=payload.blob_config.source_blob_container,
        blob_prefix="",
    )
    results = []
    name: str
    for name in names:
        purepath_name = PurePath(name)
        if purepath_name.match(payload.blob_config.source_blob_path):
            results.append(purepath_name)
    return results
