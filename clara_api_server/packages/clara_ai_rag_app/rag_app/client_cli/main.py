import sys
from pathlib import Path

import click
from azure.identity import ClientSecretCredential
from azure.storage.blob import BlobServiceClient
from beartype.typing import (
    Optional,
)
from pydanclick import from_pydantic
from urlpath import URL

from clara_ai.api_utils.cli_utils.click_param_types import (
    DictAnyAnyParamType,
    DictOptionParam,
    PathlibPath,
)
from clara_ai.datamodels.requests.configs import (
    AzureAISearchConfig,
    AzureBlobStorageConfig,
    AzureOpenAiCompletionConfig,
    AzureServiceBusConfig,
    ChunkingConfig,
    DocumentIntelligenceConfig,
    EmbeddingServiceConfig,
    ManifestAction,
    ManifestStructure,
)
from rag_app.client_cli.cli_datamodels import (
    DeleteDocumentExtraCLI,
    ExtractionRequestExtraCLI,
    IngestionRequestExtraCLI,
    RetrievalRequestExtraCLI,
)
from rag_app.rag.models.request_dto import (
    DeleteDocumentDTO,
    IngestionRequestDTO,
    ManifestRequestDTO,
    RetrievalRequestDTO,
)


@click.group(no_args_is_help=True)
def cli() -> None:
    """CLI for managing the knowledge base index."""
    # Set up Azure credentials
    ...


endpoint_url: Optional[URL] = None


@cli.group(name='api', no_args_is_help=True)
@click.option(
    "--endpoint",
    type=str,
    required=True,
    help="Endpoint for the Rag API service.",
)
def api(endpoint: str) -> None:
    """Work with Rag API."""
    global endpoint_url
    if not (endpoint.startswith("http://") or endpoint.startswith("https://")):
        endpoint_url = URL(f"http://{endpoint}")
    else:
        endpoint_url = URL(endpoint)


@api.group(no_args_is_help=True)
def status() -> None:
    """Check the health of the Rag API service."""
    global endpoint_url
    endpoint_url = endpoint_url / 'status' / 'api'


@status.command()
@click.option(
    "--use-worker",
    is_flag=True,
    default=False,
    help="Use the worker pool for the status check.",
)
def health(use_worker: bool) -> None:
    """Check the health of the Rag API service."""
    global endpoint_url
    endpoint_url = endpoint_url / 'health-check'
    payload = {
        "test_with_remote_worker": use_worker,
    }
    r = endpoint_url.post(json=payload)
    print(f"Status code: {r.status_code}")
    print(f"Response: {r.json()}")
    if r.status_code != 200:
        sys.exit(1)


@status.command()
def process_list() -> None:
    """Get a list of processes running in the Rag API service."""
    global endpoint_url
    endpoint_url = endpoint_url / 'process-list'
    r = endpoint_url.get()
    print(f"Status code: {r.status_code}")
    print(f"Response: {r.json()}")
    if r.status_code != 200:
        sys.exit(1)


@status.command()
def disk_usage() -> None:
    """Get disk usage information for the Rag API service."""
    global endpoint_url
    endpoint_url = endpoint_url / 'storage-used'
    r = endpoint_url.get()
    print(f"Status code: {r.status_code}")
    print(f"Response: {r.json()}")
    if r.status_code != 200:
        sys.exit(1)


@status.command()
def threadpool_stats() -> None:
    """Get thread pool statistics for the Rag API service."""
    global endpoint_url
    endpoint_url = endpoint_url / 'threadpool-stats'
    r = endpoint_url.get()
    print(f"Status code: {r.status_code}")
    print(f"Response: {r.json()}")
    if r.status_code != 200:
        sys.exit(1)


@status.command()
def workerpool_stats() -> None:
    """Get worker pool statistics for the Rag API service."""
    global endpoint_url
    endpoint_url = endpoint_url / 'workerpool-stats'
    r = endpoint_url.get()
    print(f"Status code: {r.status_code}")
    print(f"Response: {r.json()}")
    if r.status_code != 200:
        sys.exit(1)


@api.group(no_args_is_help=True)
def rag() -> None:
    """Work with Rag API."""
    global endpoint_url
    endpoint_url = endpoint_url / 'rag' / 'api'


@rag.group(no_args_is_help=True)
def ingestion() -> None:
    """Work with ingestion."""
    global endpoint_url
    endpoint_url = endpoint_url / 'ingestion'


@ingestion.command(no_args_is_help=True)
@click.option(
    "--action",
    type=click.Choice(
        [action.value for action in ManifestAction], 
        case_sensitive=False
    ),
    required=True,
    help=(
        "Action to perform on the manifest. "
        "Options: add_documents, "
        "remove_documents, "
        "delete_manifest."
    ),
)
@from_pydantic(
    "blob_storage_config", 
    AzureBlobStorageConfig, 
    prefix="blob-"
)
@from_pydantic(
    "document_specific_configs", 
    ManifestStructure, 
    # prefix="doc-", 
    unpack_list=True,
    # extra_options={"multiple": True}
)
def manifest(
    action: str,
    blob_storage_config: AzureBlobStorageConfig,
    document_specific_configs: ManifestStructure,
) -> None:
    """Work with a manifest for the knowledge base index."""

    from clara_ai.datamodels import json
    global endpoint_url
    endpoint_url = endpoint_url / 'manifest'
    action_enum = ManifestAction(action)
    # print("\n\nInferrred Type:", infer_hint(document_specific_configs), type(document_specific_configs))
    # exit(-1)
    dto = ManifestRequestDTO(
        action=action_enum,
        manifest_blob_config=blob_storage_config,
        document_configs=document_specific_configs.document_configs,
    )
    json_str = json.dumps(dto)
    r = endpoint_url.post(data=json_str)
    print(f"Status code: {r.status_code}")
    print(f"Response: {r.json()}")
    if r.status_code != 200:
        sys.exit(1)

@ingestion.command(no_args_is_help=True)
@from_pydantic("document_intelligence_config", DocumentIntelligenceConfig, prefix="doc-int-")
@from_pydantic("azure_search_config", AzureAISearchConfig, prefix="search-")
@from_pydantic("embedding_service_config", EmbeddingServiceConfig, prefix="embed-")
@from_pydantic("chunking_settings", ChunkingConfig, prefix="chunk-")
@from_pydantic("ingestion_extra_values", IngestionRequestExtraCLI, prefix="ingestion-")
@from_pydantic("blob_storage_config", AzureBlobStorageConfig, prefix="blob_")
@from_pydantic(
    "service_bus_config", 
    AzureServiceBusConfig, 
    prefix="servicebus-", 
    extra_options={
        "default": None,
        'fully_qualified_namespace': {
                "required": False,
                "default": ""
            },
        'topic_name': {
                "required": False,
                "default": ""
            },
        "transport_type": {
                "required": False,
                "default": '"amqp"'
            },
        }
)
@from_pydantic(
    "completion_config", 
    AzureOpenAiCompletionConfig, 
    prefix="completion-", 
    extra_options={
        "default": None,
        'endpoint': {
                "required": False,
                "default": ""
            },
        'deployment_name': {
                "required": False,
                "default": ""
            }
        }
)
@click.option(
    "--filterable_metadata",
    type=DictOptionParam(),
    multiple=True,
    required=False,
    default=None,
    help="Filterable metadata for the document.",
)
def document(
    completion_config: AzureOpenAiCompletionConfig,
    embedding_service_config: EmbeddingServiceConfig,
    chunking_settings: ChunkingConfig,
    document_intelligence_config: DocumentIntelligenceConfig,
    azure_search_config: AzureAISearchConfig,
    filterable_metadata: DictOptionParam,
    blob_storage_config: AzureBlobStorageConfig,
    ingestion_extra_values: IngestionRequestExtraCLI,
    service_bus_config: AzureServiceBusConfig,
) -> None:
    """Ingest document for the knowledge base index."""
    from clara_ai.datamodels import json
    from rag_app.rag.models.request_dto import (
        IngestionRequestDTO,
    )

    global endpoint_url
    dto = IngestionRequestDTO( 
        blob_config=AzureBlobStorageConfig(blob_storage_config),
        chunking_config=ChunkingConfig(chunking_settings),
        embedding_config=EmbeddingServiceConfig(embedding_service_config),
        search_config=AzureAISearchConfig(azure_search_config),
        document_intelligence_config=DocumentIntelligenceConfig(
            document_intelligence_config,
        ),
        filterable_metadata=filterable_metadata,
        upload_output_artifacts=ingestion_extra_values.upload_output_artifacts,
        save_analyze_result_to_json=ingestion_extra_values.save_analyze_result_to_json,
        interpret_images_llm_vision=ingestion_extra_values.interpret_images_llm_vision,
        embed_images_directly=ingestion_extra_values.embed_images_directly,
        send_status_update=ingestion_extra_values.send_status_update,
        completion_config=AzureOpenAiCompletionConfig(completion_config),
        status_message_body_metadata=ingestion_extra_values.status_message_body_metadata,
        status_message_application_properties=ingestion_extra_values.status_message_application_properties,
        service_bus_config=AzureServiceBusConfig(service_bus_config),
    )
    json_str = json.dumps(dto)
    r = endpoint_url.post(data=json_str)
    print(f"Status code: {r.status_code}")
    print(f"Response: {r.json()}")
    if r.status_code != 200:
        sys.exit(1)


@ingestion.command(no_args_is_help=True)
@from_pydantic(
    "completion_config",
    AzureOpenAiCompletionConfig, 
    prefix="completion-", 
    extra_options={
        "default": None,
        'endpoint': {
                "required": False,
                "default": ""
            },
        'deployment_name': {
                "required": False,
                "default": ""
            }
        }
)
@from_pydantic("document_intelligence_config", DocumentIntelligenceConfig, prefix="doc-int-")
@from_pydantic("azure_search_config", AzureAISearchConfig, prefix="search-")
@from_pydantic("embedding_service_config", EmbeddingServiceConfig, prefix="embed-")
@from_pydantic("chunking_settings", ChunkingConfig, prefix="chunk-")
@from_pydantic("ingestion_extra_values", IngestionRequestExtraCLI, prefix="ingestion-")
@from_pydantic("blob_storage_config", AzureBlobStorageConfig, prefix="blob-")
@from_pydantic(
    "service_bus_config",
    AzureServiceBusConfig, 
    prefix="servicebus-", 
    extra_options={
        "default": None,
        'fully_qualified_namespace': {
                "required": False,
                "default": ""
            },
        'topic_name': {
                "required": False,
                "default": ""
            },
        "transport_type": {
                "required": False,
                "default": '"amqp"'
            },
        }
)
@click.option(
    "--filterable_metadata",
    type=DictOptionParam(),
    multiple=True,
    required=False,
    default=None,
    help="Filterable metadata for the document.",
)
def batch(
    completion_config: AzureOpenAiCompletionConfig,
    embedding_service_config: EmbeddingServiceConfig,
    chunking_settings: ChunkingConfig,
    document_intelligence_config: DocumentIntelligenceConfig,
    azure_search_config: AzureAISearchConfig,
    filterable_metadata: DictOptionParam,
    blob_storage_config: AzureBlobStorageConfig,
    ingestion_extra_values: IngestionRequestExtraCLI,
    service_bus_config: AzureServiceBusConfig,
) -> None:
    """Ingest multiple documents for the knowledge base index."""
    from clara_ai.datamodels import json
    global endpoint_url
    endpoint_url = endpoint_url / 'batch'
    if completion_config.endpoint == "":
        completion_config = None
    if service_bus_config.fully_qualified_namespace == "":
        service_bus_config = None
    if filterable_metadata is not None and len(filterable_metadata) == 0:
        filterable_metadata = None
    print(filterable_metadata)
    dto = IngestionRequestDTO(
        blob_config=blob_storage_config,
        chunking_config=chunking_settings,
        embedding_config=embedding_service_config,
        search_config=azure_search_config,
        document_intelligence_config=document_intelligence_config,
        filterable_metadata=filterable_metadata,
        upload_output_artifacts=ingestion_extra_values.upload_output_artifacts,
        save_analyze_result_to_json=ingestion_extra_values.save_analyze_result_to_json,
        interpret_images_llm_vision=ingestion_extra_values.interpret_images_llm_vision,
        embed_images_directly=ingestion_extra_values.embed_images_directly,
        send_status_update=ingestion_extra_values.send_status_update,
        completion_config=completion_config,
        status_message_body_metadata=ingestion_extra_values.status_message_body_metadata,
        status_message_application_properties=ingestion_extra_values.status_message_application_properties,
        service_bus_config=service_bus_config,
    )
    json_str = json.dumps(dto)
    r = endpoint_url.post(data=json_str)
    print(f"Status code: {r.status_code}")
    print(f"Response: {r.json()}")
    if r.status_code != 200:
        sys.exit(1)


@ingestion.command(no_args_is_help=True)
@from_pydantic("service_bus_config", AzureServiceBusConfig, prefix="servicebus-")
@from_pydantic("document_intelligence_config", DocumentIntelligenceConfig, prefix="doc-int-")
@from_pydantic("blob_storage_config", AzureBlobStorageConfig, prefix="blob-")
@from_pydantic("extraction_request_extra_values", ExtractionRequestExtraCLI, prefix="extraction-")
@click.option(
    "--status_body_metadata",
    type=DictAnyAnyParamType(),
    default=None,
    required=False,
    help="Metadata to be included in the status body.",
)
@click.option(
    "--status-message-app-properties",
    type=DictAnyAnyParamType(),
    default=None,
    required=False,
    help="Application properties to be included in the status message.",
)
def extraction(
    service_bus_config: AzureServiceBusConfig,
    document_intelligence_config: DocumentIntelligenceConfig,
    blob_storage_config: AzureBlobStorageConfig,
    extraction_request_extra_values: ExtractionRequestExtraCLI,
) -> None:
    """Perform document extraction only."""
    from clara_ai.datamodels import json
    from rag_app.rag.models.request_dto import (
        ExtractionRequestDTO,
    )
    global endpoint_url
    endpoint_url=endpoint_url / 'content-extraction'
    dto = ExtractionRequestDTO(
        blob_config=AzureBlobStorageConfig(blob_storage_config),
        document_intelligence_config=DocumentIntelligenceConfig(
            document_intelligence_config,
        ),
        service_bus_config=AzureServiceBusConfig(service_bus_config),
        send_status_update=extraction_request_extra_values.send_status_update,
        status_message_body_metadata=extraction_request_extra_values.status_message_body_metadata,
        status_message_application_properties=extraction_request_extra_values.status_message_application_properties,
    )
    json_str = json.dumps(dto)
    r = endpoint_url.post(data=json_str)
    print(f"Status code: {r.status_code}")
    print(f"Response: {r.json()}")
    if r.status_code != 200:
        sys.exit(1)


@rag.command(name="delete", no_args_is_help=True)
@from_pydantic("delete_document_extra_values", DeleteDocumentExtraCLI, prefix="delete-")
@from_pydantic("azure_search_config", AzureAISearchConfig, prefix="search-")
def delete_document(
    azure_search_config: AzureAISearchConfig,
    delete_document_extra_values: DeleteDocumentExtraCLI,
) -> None:
    """Delete a document from the knowledge base index."""
    from clara_ai.datamodels import json
    global endpoint_url
    endpoint_url = endpoint_url / 'documents'
    dto = DeleteDocumentDTO(
        azure_search_config=azure_search_config,
        filter=delete_document_extra_values.filter,
    )
    json_str = json.dumps(dto)
    r = endpoint_url.post(data=json_str)
    print(f"Status code: {r.status_code}")
    print(f"Response: {r.json()}")
    if r.status_code != 200:
        sys.exit(1)

# search / retrieval: testing the index
@rag.command(no_args_is_help=True)
@from_pydantic("azure_search_config", AzureAISearchConfig, prefix="search-")
@from_pydantic("embedding_service_config", EmbeddingServiceConfig, prefix="embed-")
@from_pydantic(
    "retrieval_request",
    RetrievalRequestExtraCLI, 
    prefix="retrieval-"
)
def search(
    azure_search_config: AzureAISearchConfig,
    embedding_service_config: EmbeddingServiceConfig,
    retrieval_request: RetrievalRequestExtraCLI
) -> None:
    """Search the knowledge base index."""
    from clara_ai.datamodels import json
    global endpoint_url
    endpoint_url = endpoint_url / 'retrieval'
    dto = RetrievalRequestDTO(
        search_config=azure_search_config,
        embedding_config=embedding_service_config,
        query=retrieval_request.query,
        filter=retrieval_request.filter,
    )
    json_str = json.dumps(dto)
    r = endpoint_url.post(data=json_str)
    print(f"Status code: {r.status_code}")
    print(f"Response: {r.json()}")
    if r.status_code != 200:
        sys.exit(1)


# Custom actions, which don't use the endpoint/api; 
# Represent actions the user should be taking prior to using the API
@cli.group(no_args_is_help=True)
@click.option(
    "--azure-tenant-id",
    type=str,
    required=True,
)
@click.option(
    "--azure-client-id",
    type=str,
    required=True,
)
@click.option(
    "--azure-client-secret",
    type=str,
    required=True,
)
@click.pass_context
def azure(
    ctx: click.Context,
    azure_tenant_id: str,
    azure_client_id: str,
    azure_client_secret: str,
) -> None:
    """Work with blob storage."""
    ctx.ensure_object(dict)
    azure_credential = ClientSecretCredential(
        tenant_id=azure_tenant_id,
        client_id=azure_client_id,
        client_secret=azure_client_secret,
    )
    ctx.obj["azure_credential"] = azure_credential


@azure.group(name="blob", no_args_is_help=True)
@from_pydantic(
    "blob_storage_config",
    AzureBlobStorageConfig,
    prefix="blob-",
    exclude=(
        "image_blob_container",
        "output_blob_container",
        "save_image_to_blob"
    )
)
@click.pass_context
def blob(
    ctx: click.Context,
    blob_storage_config: AzureBlobStorageConfig,
) -> None:
    """Work with blob storage."""
    ctx.obj["blob_storage_config"] = blob_storage_config


@blob.command(no_args_is_help=True)
@click.option(
    "--local-file",
    type=PathlibPath(
        exists=True,
        file_okay=True,
        dir_okay=False,
        readable=True,
    ),
    required=True,
    help="Path to the file to upload.",
)
@click.pass_context
def upload(
    ctx: click.Context,
    local_file: Path,
) -> None:
    """Upload a file to blob storage.
    
    This command uploads a file to Azure Blob Storage.
    The file is read in binary mode and uploaded to the specified blob container and path.
    
    Args:
        ctx (click.Context): The Click context object.
        local_file (Path): The path to the local file to upload.
        blob_storage_config (AzureBlobStorageConfig): The Azure Blob Storage configuration.
        
    """
    azure_credential = ctx.obj["azure_credential"]
    blob_storage_config: AzureBlobStorageConfig = ctx.obj["blob_storage_config"]
    local_file_path: Path = Path(str(local_file))
    with local_file_path.open('rb') as file:
        file_content: bytes = file.read()

    with BlobServiceClient(
        account_url=blob_storage_config.endpoint,
        credential=azure_credential,
    ) as blob_service_client: 
        blob_client = blob_service_client.get_blob_client(
            container=blob_storage_config.source_blob_container,
            blob=blob_storage_config.source_blob_path,
        )
        blob_client.upload_blob(
            data=file_content,
            overwrite=True,
        )


@blob.command(no_args_is_help=True)
@click.option(
    "--local_file",
    type=PathlibPath(
        exists=True,
        file_okay=True,
        dir_okay=False,
        readable=True,
    ),
    required=True,
    help="Path to the file to upload.",
)
@click.pass_context
def download(
    ctx: click.Context,
    local_file: Path,
) -> None:
    """Download a file from blob storage."""
    azure_credential = ctx.obj["azure_credential"]
    blob_storage_config: AzureBlobStorageConfig = ctx.obj["blob_storage_config"]
    with BlobServiceClient(
        account_url=blob_storage_config.endpoint,
        credential=azure_credential,
    ) as blob_service_client:
        blob_client = blob_service_client.get_blob_client(
            container=blob_storage_config.source_blob_container,
            blob=blob_storage_config.source_blob_path,
        )
        storage_dlder = blob_client.download_blob()
        file_content = storage_dlder.readall()
        local_file_path: Path = Path(str(local_file))
        with local_file_path.open('wb') as file:
            file.write(file_content)


@blob.command(name="delete", no_args_is_help=True)
@click.pass_context
def delete_blob_file(
    ctx: click.Context,
) -> None:
    """Delete a file from blob storage."""
    azure_credential = ctx.obj["azure_credential"]
    blob_storage_config: AzureBlobStorageConfig = ctx.obj["blob_storage_config"]
    with BlobServiceClient(
        account_url=blob_storage_config.endpoint,
        credential=azure_credential,
    ) as blob_service_client:
        blob_client = blob_service_client.get_blob_client(
            container=blob_storage_config.source_blob_container,
            blob=blob_storage_config.source_blob_path,
        )
        blob_client.delete_blob()


if __name__ == "__main__":    
    cli()
