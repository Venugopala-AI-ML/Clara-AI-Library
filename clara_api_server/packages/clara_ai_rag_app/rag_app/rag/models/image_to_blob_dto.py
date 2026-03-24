from dataclasses import dataclass


@dataclass
class UploadImageDTO:
    """Data transfer object for uploading an image.

    Attributes:
        data (str): Base64 encoded image.
        filename (str): Name of the image file.
        unique_id (str): Unique identifier for the image.

    """

    data: str
    filename: str
    unique_id: str
