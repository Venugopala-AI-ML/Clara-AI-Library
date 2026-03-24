from abc import ABC, abstractmethod
from io import BytesIO

from docx import Document
from openpyxl import load_workbook
from pypdf import PdfReader


class FileHandler(ABC):
    """Abstract base class for handling file operations.

    Attributes:
        file_bytes (bytes): The bytes of the file to be handled.

    Methods:
        has_tag(tag):
            Abstract method to check if a specific tag is present in the file.

    Args:
                tag (str): The tag to check for in the file.

    Returns:
                bool: True if the tag is present, False otherwise.

    """

    def __init__(self, file_bytes):
        self.file_bytes = file_bytes

    @abstractmethod
    def has_tag(self, tag):
        """Check if the specified tag exists.

        Args:
            tag (str): The tag to check for.

        Returns:
            bool: True if the tag exists, False otherwise.

        """
        pass


class PDFHandler(FileHandler):
    def has_tag(self, tag):
        """Checks if the PDF file contains a specific metadata tag.

        Args:
            tag (str): The metadata tag to search for in the PDF file.

        Returns:
            bool: True if the tag is found in the PDF metadata, False otherwise.

        """
        reader = PdfReader(BytesIO(self.file_bytes))
        metadata = reader.metadata
        if metadata and f"/{tag}" in metadata:
            return True
        else:
            return False


class DOCXHandler(FileHandler):
    def has_tag(self, tag):
        """Check if the document contains the specified tag in its core properties.

        Args:
            tag (str): The tag to search for in the document's core properties.

        Returns:
            bool: True if the tag is found in the document's core properties keywords, False otherwise.

        """
        doc = Document(BytesIO(self.file_bytes))
        core_properties = doc.core_properties
        return tag in core_properties.keywords


class XLSXHandler(FileHandler):
    def has_tag(self, tag):
        """Check if the given tag is present in the keywords of the workbook's core properties.

        Args:
            tag (str): The tag to check for in the workbook's core properties.

        Returns:
            bool: True if the tag is present in the core properties' keywords, False otherwise.

        """
        wb = load_workbook(filename=BytesIO(self.file_bytes), read_only=True)
        core_properties = wb.properties
        return tag in core_properties.keywords if core_properties.keywords is not None else False


class FileHandlerFactory:
    @staticmethod
    def get_handler(file_name, file_bytes):
        """Returns an appropriate handler based on the file extension.

        Args:
            file_name (str): The name of the file.
            file_bytes (bytes): The content of the file in bytes.

        Returns:
            object: An instance of the appropriate handler class (PDFHandler, DOCXHandler, or XLSXHandler).

        Raises:
            ValueError: If the file type is unsupported.

        """
        if file_name.endswith(".pdf"):
            return PDFHandler(file_bytes)
        elif file_name.endswith(".docx"):
            return DOCXHandler(file_bytes)
        elif file_name.endswith(".xlsx"):
            return XLSXHandler(file_bytes)
        else:
            raise ValueError("Unsupported file type")


class TagValidator:
    @staticmethod
    def validate(file_name, file_bytes, tag):
        """Validates if the given file contains the specified tag.

        Args:
            file_name (str): The name of the file to be validated.
            file_bytes (bytes): The content of the file in bytes.
            tag (str): The tag to be checked within the file.

        Returns:
            bool: True if the file contains the specified tag, False otherwise.

        """
        handler = FileHandlerFactory.get_handler(file_name, file_bytes)
        return handler.has_tag(tag)
