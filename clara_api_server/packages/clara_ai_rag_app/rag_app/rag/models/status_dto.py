from dataclasses import dataclass


@dataclass
class StatusUpdateDTO:
    """Data Transfer Object (DTO) for status updates.

    Attributes:
        on_step (int): The current step number in the process.
        total_steps (int): The total number of steps in the process.
        is_error (bool): Indicates if there is an error. Defaults to False.
        is_completed (bool): Indicates if the process is completed. Defaults to False.
        error_message (str): The error message if an error occurred. Defaults to None.
        data (dict): Generic data that can be set at ingestion and will be present in all status updates. Defaults to None.
        is_recoverable (bool): Indicates if the error is recoverable. Defaults to False.
    """

    on_step: int
    total_steps: int
    is_error: bool = False
    is_completed: bool = False
    is_recoverable: bool = False
    error_message: str = None
    data: dict = None
