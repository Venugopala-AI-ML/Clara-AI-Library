import base64
from dataclasses import dataclass
from typing import Optional

from agents_apis.common_dto import (
    BlobConfig,
    DocumentIntelligenceConfig,
    OpenAIConfig,
    PromptConfig,
    ServiceBusConfig,
)


@dataclass
class DocumentSummarizationRequestDTO:
    id: str
    document_intelligence_config: DocumentIntelligenceConfig
    blob_config: BlobConfig
    send_status_update: bool
    status_message_data: dict
    service_bus_config: ServiceBusConfig
    llm_config: OpenAIConfig
    prompt_config: Optional[list[PromptConfig]] = None
    status_message_application_properties: Optional[dict] = None
    def __post_init__(self):
        prompt_configs = self.prompt_config or []
        for prompt_config in prompt_configs:
            try:
                # Attempt to decode the system message
                base64.b64decode(prompt_config.system_msg).decode("utf-8")
                
                # If user message exists, attempt to decode it
                if prompt_config.user_msg:
                    base64.b64decode(prompt_config.user_msg).decode("utf-8")
            except Exception as e:
                # Raise a ValueError with the prompt name and error details
                raise ValueError(
                    f"Error in prompt '{prompt_config.prompt_name}': "
                    f"Message is not encoded properly. Error details: {str(e)}"
                )