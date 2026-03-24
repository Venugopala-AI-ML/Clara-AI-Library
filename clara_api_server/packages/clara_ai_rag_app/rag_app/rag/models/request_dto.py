from enum import StrEnum

from beartype.typing import List, Optional
from pydantic import model_validator
from pydantic.dataclasses import dataclass


@dataclass
class AzureBlobStorageConfig:
    endpoint: str
    source_blob_container: str
    source_blob_path: str
    image_blob_container: Optional[str] = None
    output_blob_container: Optional[str] = None
    save_image_to_blob: Optional[bool] = False

    @model_validator(mode="before")
    def check_image_blob_container_required_if_upload_image_to_blob_is_true(
        cls, values
    ):
        save_image_to_blob = values.get("save_image_to_blob")
        image_blob_container = values.get("image_blob_container")
        if save_image_to_blob and image_blob_container is None:
            raise ValueError(
                "image_blob_container is required when upload_image_to_blob is True."
            )
        return values


@dataclass
class AzureAISearchConfig:
    endpoint: str
    index_name: str


class EmbeddingServiceType(StrEnum):
    AZURE_OPENAI = "azure_openai"
    AZURE_INFERENCE = "azure_inference"


@dataclass
class EmbeddingServiceConfig:
    endpoint: str
    embedding_model_name: str
    vectorstore_dimensions: int
    service_type: EmbeddingServiceType = EmbeddingServiceType.AZURE_OPENAI
    deployment_name: Optional[str] = None

    @model_validator(mode="before")
    def check_deployment_name_required_if_service_type_is_azure_openai(
        cls, values
    ):
        service_type = values.get("service_type")
        deployment_name = values.get("deployment_name")
        if (service_type == EmbeddingServiceType.AZURE_OPENAI) and (
            deployment_name is None
        ):
            raise ValueError(
                "deployment_name is required when service_type is AZURE_OPENAI."
            )
        return values


@dataclass
class AzureServiceBusConfig:
    fully_qualified_namespace: str
    topic_name: str


@dataclass
class DocumentIntelligenceConfig:
    endpoint: str
    model_id: str


class ChunkBy(StrEnum):
    SECTION = "section"
    PARAGRAPH = "paragraph"


@dataclass
class ChunkingSettings:
    chunk_by: ChunkBy = ChunkBy.SECTION
    target_section_chunk_size: Optional[int] = 850
    target_section_chunk_overlap_size: Optional[int] = 100
    apply_text_analytics_enrichment: Optional[bool] = False
    text_analytics_endpoint: Optional[str] = None

    @model_validator(mode="before")
    def check_text_analytics_endpoint_required_if_apply_text_analytics_enrichment_is_true(
        cls, values
    ):
        apply_text_analytics_enrichment = values.get(
            "apply_text_analytics_enrichment"
        )
        text_analytics_endpoint = values.get("text_analytics_endpoint")
        if apply_text_analytics_enrichment and text_analytics_endpoint is None:
            raise ValueError(
                "text_analytics_endpoint is required when apply_text_analytics_enrichment is True."
            )
        return values


@dataclass
class AzureOpenAiCompletionConfig:
    endpoint: str
    deployment_name: str


@dataclass
class IngestionRequestDTO:
    blob_config: AzureBlobStorageConfig
    chunking_config: ChunkingSettings
    embedding_config: EmbeddingServiceConfig
    search_config: AzureAISearchConfig
    document_intelligence_config: DocumentIntelligenceConfig
    filterable_metadata: Optional[dict[str, str]] = None
    upload_output_artifacts: Optional[bool] = False
    save_analyze_result_to_json: Optional[bool] = False
    interpret_images_llm_vision: Optional[bool] = False
    embed_images_directly: Optional[bool] = False
    send_status_update: Optional[bool] = False
    completion_config: Optional[AzureOpenAiCompletionConfig] = None
    status_message_data: Optional[dict] = None
    service_bus_config: Optional[AzureServiceBusConfig] = None

    @model_validator(mode="before")
    def check_service_bus_config_required_if_update_status_is_true(
        cls, values
    ):
        update_status = values.get("send_status_update")
        service_bus_config = values.get("service_bus_config")
        if update_status and service_bus_config is None:
            raise ValueError(
                "service_bus_config is required when send_status_update is True."
            )
        return values

    @model_validator(mode="before")
    def check_completion_config_required_if_llm_vision_is_true(cls, values):
        llm_vision = values.get("interpret_images_llm_vision")
        completion_config = values.get("completion_config")
        if llm_vision and completion_config is None:
            raise ValueError(
                "completion_config is required when interpret_images_llm_vision is True."
            )
        return values

    @model_validator(mode="before")
    def check_document_intelligence_config_required_if_llm_vision_is_true(
        cls, values
    ):
        llm_vision = values.get("interpret_images_llm_vision")
        document_intelligence_config = values.get(
            "document_intelligence_config"
        )
        if llm_vision and document_intelligence_config is None:
            raise ValueError(
                "document_intelligence_config is required when interpret_images_llm_vision is True."
            )
        return values

    @model_validator(mode="before")
    def check_blob_config_output_required_if_upload_output_artifacts_is_true(
        cls, values
    ):
        upload_output_artifacts = values.get("upload_output_artifacts")
        blob_config = values.get("blob_config")
        if (
            upload_output_artifacts
            and blob_config.get("output_blob_container") is None
        ):
            raise ValueError(
                "output_blob_container is required in blob_config when upload_output_artifacts is True."
            )
        return values

    @model_validator(mode="before")
    def check_blob_config_output_required_if_save_analyze_result_to_json_is_true(
        cls, values
    ):
        save_analyze_result_to_json = values.get("save_analyze_result_to_json")
        blob_config = values.get("blob_config")
        if (
            save_analyze_result_to_json
            and blob_config.get("output_blob_container") is None
        ):
            raise ValueError(
                "output_blob_container is required in blob_config when save_analyze_result_to_json is True."
            )
        return values

    @model_validator(mode="before")
    def check_embedding_config_required_if_embed_images_directly_is_true(
        cls, values
    ):
        embed_images_directly = values.get("embed_images_directly")
        embedding_config = values.get("embedding_config")
        if (
            embed_images_directly
            and embedding_config.get("service_type")
            != EmbeddingServiceType.AZURE_INFERENCE
        ):
            raise ValueError(
                "embedding_config must be of type AZURE_INFERENCE when embed_images_directly is True."
            )
        return values


@dataclass
class ExtractionRequestDTO:
    blob_config: AzureBlobStorageConfig
    document_intelligence_config: DocumentIntelligenceConfig


@dataclass
class RetrievalRequestDTO:
    query: str
    search_config: AzureAISearchConfig
    embedding_config: EmbeddingServiceConfig
    filter: Optional[str] = None


@dataclass
class DeleteDocumentDTO:
    filter: str
    search_config: AzureAISearchConfig
