from dataclasses import dataclass
from typing import Literal, Optional

from beartype.typing import Dict

    
@dataclass
class LlmTokenUsage:
    model_name: str
    input_tokens: int
    output_tokens: int
    total_tokens: int

@dataclass
class LlmResponse:
    content: str
    usage: LlmTokenUsage
    error_code: Optional[str] = None


@dataclass
class LlmUsageSvcBusMsgDTO:
    service_type: Literal["azure_open_ai_completion", "azure_open_ai_embedding"]
    model_name: str
    deployment_name: str
    input_tokens: int
    output_tokens: int
    total_tokens: int

@dataclass
class StatusUpdateDTO:
    """Data Transfer Object (DTO) for status updates.

    Attributes:
        rest_id (str): The unique identifier for the request.
        on_step (int): The current step number in the process.
        total_steps (int): The total number of steps in the process.
        is_error (bool): Indicates if there is an error. Defaults to False.
        is_completed (bool): Indicates if the process is completed. Defaults to False.
        error_message (str): The error message if an error occurred. Defaults to None.
        data (dict): Generic data that can be set at payload and will be present in all status updates. Defaults to None.
        is_recoverable (bool): Indicates if the error is recoverable. Defaults to False.
    """

    rest_id: str
    on_step: int
    total_steps: int
    is_error: bool = False
    is_completed: bool = False
    is_recoverable: bool = False
    error_message: Optional[str] = None
    monitoring: Optional[list[LlmUsageSvcBusMsgDTO]] = None
    data: Optional[dict] = None


@dataclass
class IndexStatistics:
    """Data Transfer Object (DTO) for index statistics.

    Attributes:
        total_documents (int): The total number of documents in the index.
        number_of_files (int): The total number of files indexed.
        documents_per_file (Dict[str, int]): A dictionary mapping file names to the number of documents indexed from each file.
    """

    total_documents: int
    number_of_files: int
    documents_per_file: Dict[str, int]
