
from beartype.typing import Any, Dict, Optional
from pydantic import BaseModel

from clara_ai.datamodels.pydantic.config import model_config

__all__ = [
    "DeleteDocumentExtraCLI",
    "ExtractionRequestExtraCLI",
    "IngestionRequestExtraCLI",
    "RetrievalRequestExtraCLI",
    "csv_callback",
    "RetrievalRequestExtraCLI",
]


class DeleteDocumentExtraCLI(BaseModel):
    model_config = model_config
    filter: str


class ExtractionRequestExtraCLI(BaseModel):
    model_config = model_config
    status_message_body_metadata: Optional[Dict[Any, Any]] = None
    send_status_update: Optional[bool] = False
    status_message_application_properties: Optional[dict] = None


# TODO: these fields need to be accounted for:
# status_message_body_metadata: Optional[Dict[Any, Any]] = None
# status_message_application_properties: Optional[dict] = None
class IngestionRequestExtraCLI(BaseModel):
    model_config = model_config
    upload_output_artifacts: Optional[bool] = False
    save_analyze_result_to_json: Optional[bool] = False
    interpret_images_llm_vision: Optional[bool] = False
    embed_images_directly: Optional[bool] = False
    send_status_update: Optional[bool] = False
    status_message_body_metadata: Optional[Dict[Any, Any]] = None
    status_message_application_properties: Optional[dict] = None


# document_configs: Optional[List[DocumentSpecificConfig]]
def csv_callback(ctx, param, value):
    if not value:
        return None
    parts = value.split(',')
    return parts if len(parts) > 1 else parts[0]


class RetrievalRequestExtraCLI(BaseModel):
    model_config = model_config

    query: str
    filter: Optional[str] = None
