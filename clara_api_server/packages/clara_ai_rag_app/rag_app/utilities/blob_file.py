import io
import os

from pypdf import PdfReader, PdfWriter


class BlobFile:
    """A representation of a file stored in a blob storage system.
    
    This class encapsulates file metadata and content, allowing operations 
    such as extracting raw bytes and modifying the file contents (e.g., unwrapping PDFs).
    
    Attributes:
        bytes (bytes): The raw binary data of the file.
        filename (str): The name of the file extracted from the blob path.
        base_filename (str): The filename without the extension.
        extension (str): The file extension in lowercase, including the leading dot.
        size (int): The size of the file in bytes.

    """

    def __init__(self, data: bytes, blob_path: str):
        """Initializes a BlobFile instance.

        Args:
            data (bytes): The raw binary content of the file.
            blob_path (str): The full path of the file in the blob storage.

        """
        self.bytes = data
        self.filename = os.path.basename(blob_path)
        self.base_filename, self.extension = os.path.splitext(self.filename)
        self.extension = self.extension.lower()
        self.size = len(data)

    def unwrap_pdf(self):
        """Removes any encryption or security restrictions from a PDF file.

        This method reads the current PDF file content, extracts its pages, and 
        rewrites them into a new PDF without encryption. The resulting PDF is 
        stored back into the `bytes` attribute.

        Raises:
            ValueError: If the file is not a PDF.

        """
        if self.extension != ".pdf":
            raise ValueError("unwrap_pdf() can only be used on PDF files.")

        reader = PdfReader(io.BytesIO(self.bytes))
        writer = PdfWriter()

        for page in reader.pages:
            writer.add_page(page)

        buffer = io.BytesIO()
        writer.write(buffer)
        self.bytes = buffer.getvalue()

    def __repr__(self):
        """Returns a string representation of the BlobFile instance.
        """
        return f"BlobFile(filename='{self.filename}', size={self.size} bytes)"
