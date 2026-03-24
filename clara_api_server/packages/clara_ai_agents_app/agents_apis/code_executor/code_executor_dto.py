from dataclasses import dataclass
from typing import Optional

from agents_apis.common_dto import ServiceBusConfig


@dataclass
class CodeExecutorRequestDTO:
    id: str
    send_status_update: bool
    status_message_data: dict
    service_bus_config: ServiceBusConfig
    code: str
    container_app_session_pool_endpoint: str
    status_message_application_properties: Optional[dict] = None
