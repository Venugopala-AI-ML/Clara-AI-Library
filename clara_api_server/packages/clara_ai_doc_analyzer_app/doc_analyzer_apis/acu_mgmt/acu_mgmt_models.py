from dataclasses import dataclass
from typing import Optional

from doc_analyzer_apis.common_data_models.models import (
    AcuConnectionConfig,
    AzureServiceBusConnectionConfig,
)
from doc_analyzer_apis.configs.env_config import MAX_ANALYZER_IDS

from clara_ai.api_utils.custom_exceptions import InvalidRequestException


@dataclass
class AcuModelCreationDTO:
    acu_config: AcuConnectionConfig
    training_storage_container_sas_url: str
    analyzer_template_blob_path: str
    training_data_path_prefix: str
    overwrite: bool = False
    send_status_update: Optional[bool] = False
    service_bus_config: Optional[AzureServiceBusConnectionConfig] = None

    def __post_init__(self):
        if (
            self.send_status_update
            and not self.service_bus_config
        ):
            raise InvalidRequestException(
                "Service bus config required for status update"
            )
        if not self.acu_config.analyzer_id:
            raise InvalidRequestException("Analyzer Id is required")


@dataclass
class AnalyzerDataConfig:
    analyzer_id: str
    analyzer_template_blob_path: str
    training_data_path_prefix: str


@dataclass
class AcuBulkModelCreationDTO:
    acu_config: AcuConnectionConfig
    training_storage_container_sas_url: str
    analyzer_data_configs: list[AnalyzerDataConfig]
    overwrite: bool = False
    send_status_update: Optional[bool] = False
    service_bus_config: Optional[AzureServiceBusConnectionConfig] = None

    def __post_init__(self):
        if len(self.analyzer_data_configs) > MAX_ANALYZER_IDS:
            raise InvalidRequestException(
                f"Maximum {MAX_ANALYZER_IDS} analyzer ids are allowed"
            )
        if (
            self.send_status_update
            and not self.service_bus_config
        ):
            raise InvalidRequestException(
                "Service bus config required for status update"
            )


@dataclass
class AcuModelDeloymentStatus:
    analyzer_id: str
    success: bool
    error: Optional[str] = None


@dataclass
class AcuBulkModelStatus:
    status_list: list[AcuModelDeloymentStatus]


@dataclass
class AcuMultiModelDeletionConfig:
    acu_config: AcuConnectionConfig
    analyzer_ids: list[str]


@dataclass
class ReadSvcBusMessageDTO:
    service_bus_config: AzureServiceBusConnectionConfig
    subscription: str


@dataclass
class ManifestCreationDTO:
    acu_config: AcuConnectionConfig
    training_storage_container_sas_url: str
    overwrite: bool = False
    send_status_update: Optional[bool] = False
    service_bus_config: Optional[AzureServiceBusConnectionConfig] = None