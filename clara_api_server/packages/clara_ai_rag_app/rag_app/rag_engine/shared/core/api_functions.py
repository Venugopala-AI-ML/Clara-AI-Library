import io
import pickle

from azure.core.exceptions import ResourceNotFoundError
from beartype import beartype
from beartype.typing import List

from clara_ai_sdk_api_utils.clara_ai.api_utils.custom_exceptions import DataNotFoundException
from clara_ai_sdk_azure.clara_ai.azure.blob_storage import AsyncAzureContainerManager
from clara_ai_sdk_datamodels.clara_ai.datamodels.document_types.chat_document import (
    SearchIndexFileContentChunkDocument,
)
from rag_app.rag.models.image_to_blob_dto import UploadImageDTO
from rag_app.rag.models.request_dto import AzureBlobStorageConfig
from rag_app.utilities.blob_file import BlobFile
from rag_app.utilities.utils import async_upload_image_files


@beartype
async def pull_and_initialize_file_from_blob(
    azure_blob_config: AzureBlobStorageConfig, process_secured_pdf: bool = True
) -> BlobFile:

    # Pull Blob from Azure Blob StorageS
    container_manager = AsyncAzureContainerManager(
        account_url=azure_blob_config.endpoint
    )
    try:
        file_bytes = await container_manager.read_blob(
            container_name=azure_blob_config.source_blob_container,
            blob_name=azure_blob_config.source_blob_path,
        )
    except ResourceNotFoundError as e:
        raise DataNotFoundException("Input blob not found", e)
    blob = BlobFile(
        data=file_bytes, blob_path=azure_blob_config.source_blob_path
    )
    # Unwrap PDF if necessary
    if process_secured_pdf and blob.extension == ".pdf":
        blob.unwrap_pdf()
    return blob


@beartype
async def upload_data_artifacts_to_blob(
    blob_config: AzureBlobStorageConfig,
    output_dir: str,
    data_artifacts,
):
    if not output_dir:
        raise ValueError("Output container not specified")
    output_path = output_dir + blob_config.source_blob_path + ".pkl"
    pickle_buffer = io.BytesIO()
    pickle.dump(data_artifacts, pickle_buffer)

    file = BlobFile(data=pickle_buffer.getvalue(), blob_path=output_path)

    container_manager = AsyncAzureContainerManager(
        account_url=blob_config.endpoint
    )
    await container_manager.create_container_if_not_exists(
        container_name=blob_config.output_blob_container
    )
    await container_manager.upload_blob(
        container_name=blob_config.output_blob_container,
        blob_name=output_path,
        data=file.bytes,
    )


@beartype
async def upload_json_string_to_blob(
    blob_config: AzureBlobStorageConfig,
    output_dir: str,
    json_string: str,
):
    if not output_dir:
        raise ValueError("Output container not specified")
    output_path = output_dir + blob_config.source_blob_path + ".json"
    json_buffer = io.BytesIO(json_string.encode())

    file = BlobFile(data=json_buffer.getvalue(), blob_path=output_path)

    container_manager = AsyncAzureContainerManager(
        account_url=blob_config.endpoint
    )
    await container_manager.create_container_if_not_exists(
        container_name=blob_config.output_blob_container
    )
    await container_manager.upload_blob(
        container_name=blob_config.output_blob_container,
        blob_name=output_path,
        data=file.bytes,
    )


@beartype
async def upload_image_artifacts_to_blob(
    blob_config: AzureBlobStorageConfig,
    data_artifacts: List[SearchIndexFileContentChunkDocument],
):
    try:

        # Prepare the list of image files to upload
        files_to_upload = [
            UploadImageDTO(
                data=chunk[chunk.get_content_as_base64_string()],
                filename=chunk.filename,
                unique_id=str(chunk.uuid),
            )
            for chunk in data_artifacts
        ]

        # Upload image files to blob storage
        await async_upload_image_files(
            blob_config=blob_config,
            files=files_to_upload,
        )
    except Exception as e:
        raise ValueError(
            f"Failed to upload image artifacts to blob storage: {e}"
        )
