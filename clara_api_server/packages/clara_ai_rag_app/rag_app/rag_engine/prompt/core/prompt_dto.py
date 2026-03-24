from dataclasses import dataclass


@dataclass(frozen=True)
class PromptDTO:
    prompt_id: int
    application_id: int
    prompt_name: str
    prompt_detail: str
    prompt_parameters: str
