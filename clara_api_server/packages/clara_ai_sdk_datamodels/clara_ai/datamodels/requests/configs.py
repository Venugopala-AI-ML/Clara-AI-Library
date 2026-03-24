from enum import StrEnum

from beartype.typing import Any, Dict, List, Optional, Union
from pydantic import model_validator

from clara_ai.datamodels.pydantic.data_model import BaseClaraAiDataModel


class AzureBlobStorageConfig(BaseClaraAiDataModel):
    endpoint: str
    source_blob_container: str
    source_blob_path: str
    api_key: Optional[str] = None
    image_blob_container: Optional[str] = None
    output_blob_container: Optional[str] = None
    save_image_to_blob: Optional[bool] = False

    @model_validator(mode="before")
    def check_image_blob_container_required_if_upload_image_to_blob_is_true(
        cls, values
    ):
        if hasattr(values, "kwargs"):
            kwargs = values.kwargs
        else:
            kwargs = values
        save_image_to_blob = kwargs.get("save_image_to_blob")
        image_blob_container = kwargs.get("image_blob_container")
        if save_image_to_blob and image_blob_container is None:
            raise ValueError(
                "image_blob_container is required when upload_image_to_blob is True."
            )
        return values


class OutputArtifacts(StrEnum):
    DOCUMENT_INTELLIGENCE = "document_intelligence"
    MARKDOWN_PAGES = "markdown_pages"
    RAW_CHUNKS = "raw_chunks"
    EMBEDDED_CHUNKS = "embedded_chunks"


class AzureAISearchConfig(BaseClaraAiDataModel):
    endpoint: str
    index_name: str
    api_key: Optional[str] = None


class EmbeddingServiceType(StrEnum):
    AZURE_OPENAI = "azure_openai"
    AZURE_INFERENCE = "azure_inference"


class EmbeddingServiceConfig(BaseClaraAiDataModel):
    endpoint: str
    embedding_model_name: str
    vectorstore_dimensions: int
    api_key: Optional[str] = None
    service_type: EmbeddingServiceType = EmbeddingServiceType.AZURE_OPENAI
    deployment_name: Optional[str] = None

    @model_validator(mode="before")
    def check_deployment_name_required_if_service_type_is_azure_openai(
        cls, values
    ):
        if hasattr(values, "kwargs"):
            kwargs = values.kwargs
        else:
            kwargs = values
        service_type = kwargs.get("service_type")
        deployment_name = kwargs.get("deployment_name")
        if (service_type == EmbeddingServiceType.AZURE_OPENAI) and (
            deployment_name is None
        ):
            raise ValueError(
                "deployment_name is required when service_type is AZURE_OPENAI."
            )
        return values


class BusTransportType(StrEnum):
    AMQP = "amqp"
    WEBSOCKET = "amqp_over_websockets"


class AzureServiceBusConfig(BaseClaraAiDataModel):
    fully_qualified_namespace: str
    topic_name: str
    transport_type: BusTransportType = BusTransportType.AMQP


class DocumentIntelligenceConfig(BaseClaraAiDataModel):
    endpoint: str
    model_id: str
    api_key: Optional[str] = None


class ChunkBy(StrEnum):
    SECTION = "section"
    PARAGRAPH = "paragraph"


class ChunkingConfig(BaseClaraAiDataModel):
    chunk_by: ChunkBy = ChunkBy.SECTION
    target_section_chunk_size: Optional[int] = 850
    target_section_chunk_overlap_size: Optional[int] = None
    apply_text_analytics_enrichment: Optional[bool] = False
    text_analytics_endpoint: Optional[str] = None

    @model_validator(mode="before")
    def check_text_analytics_endpoint_required_if_apply_text_analytics_enrichment_is_true(
        cls, values
    ):
        if hasattr(values, "kwargs"):
            kwargs = values.kwargs
        else:
            kwargs = values
        apply_text_analytics_enrichment = kwargs.get(
            "apply_text_analytics_enrichment"
        )
        text_analytics_endpoint = kwargs.get("text_analytics_endpoint")
        if apply_text_analytics_enrichment and text_analytics_endpoint is None:
            raise ValueError(
                "text_analytics_endpoint is required when apply_text_analytics_enrichment is True."
            )
        return values


class AzureOpenAiCompletionConfig(BaseClaraAiDataModel):
    endpoint: str
    deployment_name: str
    api_key: Optional[str] = None


class ManifestAction(StrEnum):
    ADD = "add_documents"
    REMOVE = "remove_documents"
    DELETE = "delete_manifest"
    LIST = "list_documents"


class DocumentSpecificConfig(BaseClaraAiDataModel):
    source_blob_path: str
    is_sensitive: Optional[bool] = False
    filterable_metadata: Optional[dict[str, Union[str, List[str], None]]] = (
        None
    )
    status_message_body_metadata: Optional[Dict[Any, Any]] = None


class ManifestStructure(BaseClaraAiDataModel):
    document_configs: List[DocumentSpecificConfig]
