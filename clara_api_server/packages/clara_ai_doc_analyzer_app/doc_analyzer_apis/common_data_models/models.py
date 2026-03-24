from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, Optional

from azure.ai.documentintelligence.models import AnalyzeResult

from clara_ai.azure.service_bus_status import NamedKey


class BusTransportType(StrEnum):
    AMQP = "amqp"
    WEBSOCKET = "amqp_over_websockets"


@dataclass
class AzureBlobStorageConnectionConfig:
    endpoint: str
    access_key: Optional[str] = None


@dataclass
class AzureBlobStorageDataConfig:
    blob_container: str
    blob_path: str


@dataclass
class AzureBlobStorageMultiDataConfig:
    blob_container: str
    blob_paths: list[str]


@dataclass
class LLMApiVersions:
    inference: str = "2024-12-01-preview"
    authoring: str = "2024-10-01-preview"
    control: str = "2024-06-01-preview"


@dataclass
class LlmConnectionConfig:
    endpoint: str
    model: str
    api_versions: LLMApiVersions = field(
        default_factory=lambda: LLMApiVersions()
    )
    access_key: Optional[str] = None


@dataclass
class AcuConnectionConfig:
    endpoint: str
    api_version: str = "2024-12-01-preview"
    analyzer_id: Optional[str] = None
    access_key: Optional[str] = None


@dataclass
class AzureServiceBusConnectionConfig:
    fully_qualified_namespace: str
    topic_name: str
    named_access_key: Optional[NamedKey] = None
    transport_type: BusTransportType = BusTransportType.AMQP


@dataclass
class AzureCosmosConnectionConfig:
    endpoint: str
    access_key: Optional[str] = None


@dataclass
class AzureCosmosDataConfig:
    cosmos_db_name: str
    cosmos_container: str
    document_id: str
    partition_key: Optional[str] = (
        None  # # Optional but better to provide to make data fetching performant, otherwise document_id will be searched in all the partitions.
    )


@dataclass
class AzureCosmosMultiDataConfig:
    cosmos_db_name: str
    cosmos_container: str
    document_ids: list[str]


@dataclass
class PromptConfig:
    prompt_name: str
    system_msg: str
    user_msg: Optional[str] = None
    prompt_parameters: Optional[dict[str, Any]] = None


@dataclass
class AnalyzedResultChunk:
    page_offset: int
    analyze_result: AnalyzeResult
