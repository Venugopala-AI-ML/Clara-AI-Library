from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, List, Optional, Literal, Union

from azure.ai.documentintelligence.models import (
    AnalyzeResult,
)
from pydantic import BaseModel

from clara_ai.datamodels.requests.dto import LlmUsageSvcBusMsgDTO


@dataclass
class DocumentIntelligenceConfig:
    endpoint: str = ""
    api_key: Optional[str] = None
    source_blob_container: str = ""
    source_blob_path: str = ""

    def __post_init__(self):
        if not (
            (self.source_blob_container and self.source_blob_path)
            or self.endpoint
        ):
            raise ValueError(
                "Either 'source_blob_container' and 'source_blob_path' must be provided, "
                "or 'endpoint' (and optionally 'api_key') must be provided."
            )
        if self.endpoint:
            if not self.endpoint.startswith("https://"):
                raise ValueError(
                    "515: The 'endpoint' must start with 'https://'."
                )
            # if ".cognitiveservices.azure.com" not in self.endpoint:
            #     raise ValueError(
            #         "404: The 'endpoint' must contain '.cognitiveservices.azure.com'."
            #     )

@dataclass
class DocIntelligenceConfig:
    endpoint: str = ""
    api_key: Optional[str] = None
    model_id: str = "prebuilt-layout"

    
@dataclass
class BlobConfig:
    endpoint: str
    source_blob_container: str
    source_blob_path: str
    output_blob_container: str
    api_key: Optional[str] = None

    def __post_init__(self):
        if not self.endpoint:
            raise ValueError("The 'endpoint' must be provided.")
        if not self.endpoint.startswith("https://"):
            raise ValueError("515: The 'endpoint' must start with 'https://'.")
        if ".blob.core.windows.net" not in self.endpoint:
            raise ValueError(
                "404: The 'endpoint' must contain '.blob.core.windows.net'."
            )
        if self.api_key is not None and not self.endpoint:
            raise ValueError(
                "Both 'endpoint' and 'api_key' must be provided together."
            )


@dataclass
class MultiBlobConfig:
    endpoint: str
    source_blob_container: str
    output_blob_container: str
    source_blob_path: Union[str, List[str]] = field(default="")
    api_key: Optional[str] = None

    def __post_init__(self):
        if not self.endpoint:
            raise ValueError("The 'endpoint' must be provided.")
        if not self.endpoint.startswith("https://"):
            raise ValueError("515: The 'endpoint' must start with 'https://'.")
        if ".blob.core.windows.net" not in self.endpoint:
            raise ValueError(
                "404: The 'endpoint' must contain '.blob.core.windows.net'."
            )
        if self.api_key is not None and not self.endpoint:
            raise ValueError(
                "Both 'endpoint' and 'api_key' must be provided together."
            )


@dataclass
class StatusMessageData:
    rest_id: str
    on_step: float
    total_steps: int
    is_error: bool = False
    is_completed: bool = False
    error_message: str = None
    data: dict = None
    monitoring: Optional[list[LlmUsageSvcBusMsgDTO]] = None
    output_type: str = ""
    output: str = ""


class BusTransportType(StrEnum):
    AMQP = "amqp"
    WEBSOCKET = "amqp_over_websockets"


@dataclass
class ServiceBusConfig:
    fully_qualified_namespace: str
    topic_name: str
    transport_type: BusTransportType = BusTransportType.AMQP

    def __post_init__(self):
        if not self.fully_qualified_namespace:
            raise ValueError(
                "The 'fully_qualified_namespace' must be provided."
            )
        if ".servicebus.windows.net" not in self.fully_qualified_namespace:
            raise ValueError(
                "404: The 'fully_qualified_namespace' must contain '.servicebus.windows.net'."
            )

@dataclass
class ContentExtractionDTO:
    blob_config: BlobConfig
    document_intelligence_config: DocIntelligenceConfig
    service_bus_config: ServiceBusConfig
    send_status_update: bool

    
@dataclass
class OpenAIConfig:
    endpoint: str
    model: str
    api_key: str | None = None

    def __post_init__(self):
        if not self.endpoint:
            raise ValueError("The 'endpoint' must be provided.")
        if not self.endpoint.startswith("https://"):
            raise ValueError("515: The 'endpoint' must start with 'https://'.")
        if self.api_key is not None and not self.endpoint:
            raise ValueError(
                "Both 'endpoint' and 'api_key' must be provided together."
            )


@dataclass
class AnalyzedChunk:
    page_mapping: dict
    analyzed_result: AnalyzeResult
    figures_content: list


@dataclass
class AnalyzedResultChunk:
    page_offset: int
    analyze_result: AnalyzeResult


@dataclass
class PromptConfig:
    prompt_name: str
    system_msg: str
    user_msg: Optional[str] = None
    prompt_parameters: Optional[dict[str, Any]] = None


@dataclass
class ReadSvcBusMessageDTO:
    service_bus_config: ServiceBusConfig
    subscription: str
    message_count: int


@dataclass
class BlobUploadConfig(BaseModel):
    endpoint: str
    container: str
    overwrite: bool = False
    api_key: Optional[str] = None

    def __post_init__(self):
        if not self.endpoint:
            raise ValueError("The 'endpoint' must be provided.")
        if not self.endpoint.startswith("https://"):
            raise ValueError("515: The 'endpoint' must start with 'https://'.")
        if ".blob.core.windows.net" not in self.endpoint:
            raise ValueError(
                "404: The 'endpoint' must contain '.blob.core.windows.net'."
            )
        if self.api_key is not None and not self.endpoint:
            raise ValueError(
                "Both 'endpoint' and 'api_key' must be provided together."
            )


@dataclass
class BlobDownloadConfig:
    endpoint: str
    container: str
    filename: str
    api_key: Optional[str] = None

    def __post_init__(self):
        if not self.endpoint:
            raise ValueError("The 'endpoint' must be provided.")
        if not self.endpoint.startswith("https://"):
            raise ValueError("515: The 'endpoint' must start with 'https://'.")
        if ".blob.core.windows.net" not in self.endpoint:
            raise ValueError(
                "404: The 'endpoint' must contain '.blob.core.windows.net'."
            )
        if self.api_key is not None and not self.endpoint:
            raise ValueError(
                "Both 'endpoint' and 'api_key' must be provided together."
            )
