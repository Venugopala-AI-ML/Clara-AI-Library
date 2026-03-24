from dataclasses import dataclass
from typing import Optional

from clara_ai.azure.document_intelligence import Coordinates


@dataclass
class AzureBlobStorageConfig:
    endpoint: str
    source_blob_container: str
    source_blob_path: str
    output_blob_container: str

@dataclass
class LlmConfig:
    endpoint: Optional[str] = None
    model: Optional[str] = None

@dataclass
class AcuConfig:
    endpoint: Optional[str] = None
    analyzer_id: Optional[str] = None

@dataclass
class AzureServiceBusConfig:
    fully_qualified_namespace: str
    topic_name: str

@dataclass
class CustomRde:
    name: str
    description: str

@dataclass
class DocTypeInputRdes:
    doc_type_id: int
    selected_rdes: list[int] | None = None
    custom_rdes: list[CustomRde] | None = None

@dataclass
class RdeExtractionRequestDTO:
    doc_type_input_rdes: DocTypeInputRdes
    blob_config: AzureBlobStorageConfig
    send_status_update: Optional[bool] = False
    status_message_data: Optional[dict] = None
    service_bus_config: Optional[AzureServiceBusConfig] = None
    llm_config: Optional[LlmConfig] = None
    acu_config: Optional[AcuConfig] = None

@dataclass
class ElementMasterData:
    id: int
    name: str
    description: str
    extraction_key: str | None = None

@dataclass
class DocTypeElementsMasterData:
    id: int
    name: str
    description: str
    elements: list[ElementMasterData]
    extraction_model_id: str | None = None
    
# @dataclass
# class PageParasTables:
#     page_number: int
#     paragraphs: list[DocumentParagraph]
#     tables: list[DocumentTable]

# @dataclass(frozen=True)
# class Coordinates:
#     x: float
#     y: float
#     height: float
#     width: float
#     page: int

@dataclass
class FieldRde:
    id: int
    name: str
    value: str
    coords: Coordinates | None = None
    confidence: float | None = None

@dataclass
class TableHeaderCellDTO:
    id: int
    name: str

@dataclass
class TableBodyCellDTO:
    value: str
    coords: Coordinates | None = None
    confidence: float | None = None

@dataclass
class TableRde:
    table_name: str
    cols: list[TableHeaderCellDTO]
    rows: list[list[TableBodyCellDTO]]

@dataclass
class ExtractedRdeResponseDTO:
    doc_rdes: list[FieldRde]
    table_rdes: list[TableRde]


@dataclass
class StatusUpdateDTO:
    """
    Data Transfer Object (DTO) for status updates.
    Attributes:
        on_step (int): The current step number in the process.
        total_steps (int): The total number of steps in the process.
        is_error (bool): Indicates if there is an error. Defaults to False.
        is_completed (bool): Indicates if the process is completed. Defaults to False.
        error_message (str): The error message if an error occurred. Defaults to None.
        data (dict): Generic data that can be set at ingestion and will be present in all status updates. Defaults to None.
    """

    on_step: int
    total_steps: int
    is_error: bool = False
    is_completed: bool = False
    error_message: str | None = None
    data: dict | None = None

@dataclass
class WorkpaperRequestDTO:
    blob_config: AzureBlobStorageConfig
    
@dataclass
class DocTypeExtratedRdes:
    doc_type_id: int
    doc_name: str
    rdes: ExtractedRdeResponseDTO

@dataclass
class DocumentExtractedRdeDTO:
    author: str
    doctype_rde_list: list[DocTypeExtratedRdes]
