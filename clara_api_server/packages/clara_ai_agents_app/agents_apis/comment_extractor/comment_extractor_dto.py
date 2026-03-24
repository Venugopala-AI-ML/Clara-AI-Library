from dataclasses import dataclass
from typing import Optional

from agents_apis.common_dto import (
    BlobConfig,
    DocumentIntelligenceConfig,
    OpenAIConfig,
    ServiceBusConfig,
)


@dataclass
class CommentExtractorRequestDTO:
    id: str
    blob_config: BlobConfig
    send_status_update: bool
    status_message_data: dict
    service_bus_config: ServiceBusConfig
    document_intelligence_config: DocumentIntelligenceConfig
    llm_config: OpenAIConfig
    status_message_application_properties: Optional[dict] = None
    fetch_data_snipper_coordinates: Optional[bool] = False
