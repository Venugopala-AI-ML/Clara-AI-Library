import datetime
import logging
import os
import zipfile
from io import BytesIO

import pandas as pd
from pypdf import PdfReader

from agents_apis.doc_ops.extractor.comment.pdf_comment_extractor import (
    PdfCommentExtractor,
)
from agents_apis.errors import AgentErrors
from agents_apis.utilities.custom_exceptions import (
    BlankDocumentException,
    CommentExtractionException,
    ZipFileGenerationException,
)
from clara_ai.azure.blob_storage import SyncAzureContainerManager


class CommentExtractor:

    async def extract_comments(
        self,
        logger: logging.Logger,
        file_bytes: bytes,
        filename: str,
        doc_intelligence_endpoint: str,
        doc_intelligence_api_key: str,
        di_output_container: str,
        di_output_blob: str,
        blob_storage: SyncAzureContainerManager,
        open_ai_url: str,
        open_ai_key: str,
        fetch_data_snipper_coordinates: bool = False,
    ):
        """
        Asynchronously extracts comments from a PDF document and returns the results as an Excel file.
        Args:
            logger (logging.Logger): Logger instance for logging information and errors.
            file_bytes (bytes): The bytes of the file to extract comments from.
            filename (str): The name of the file being processed.
            doc_intelligence_endpoint (str): Endpoint URL for the document intelligence service.
            doc_intelligence_api_key (str): API key for the document intelligence service.
            open_ai_url (str): URL for the OpenAI service.
            open_ai_key (str): API key for the OpenAI service.
            fetch_data_snipper_coordinates (bool): Whether to fetch data snipper coordinates.
        Returns:
            Tuple[bytes, str]: A tuple containing the Excel file bytes with extracted comments and the generated filename.
        Raises:
            BlankDocumentException: If the document is blank.
            CommentExtractionException: If an error occurs during comment extraction.
            ExcelFileGenerationException: If an error occurs during Excel file generation.
        """
        _, file_extension = os.path.splitext(filename)
        file_extension = file_extension.lower()
        document = PdfReader(BytesIO(file_bytes))
        pdf_comment_extractor = PdfCommentExtractor()
        try:
            result = await pdf_comment_extractor.extract_comments(
                logger,
                document,
                file_bytes,
                doc_intelligence_endpoint,
                doc_intelligence_api_key,
                di_output_container,
                di_output_blob,
                blob_storage,
                open_ai_url,
                open_ai_key,
                filename,
                fetch_data_snipper_coordinates
            )
        except BlankDocumentException as e:
            raise
        except Exception as e:
            raise CommentExtractionException(
                f"{AgentErrors.COMMENT_EXTRACTION_FAILURE.value}: {str(e)}", e, str(e)
            )
        try:
            excel_buffer = BytesIO()
            with pd.ExcelWriter(excel_buffer) as writer:
                sheet_name = filename[:25]
                result.to_excel(writer, sheet_name=sheet_name, index=False)

            zip_buffer = BytesIO()
            with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zip_file:
                zip_file.writestr(
                    "extracted_comments_output(DS).xlsx", excel_buffer.getvalue()
                )
                zip_file.writestr(filename, file_bytes)

            return (
                zip_buffer.getvalue(),
                f"extracted_comments_output_{datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%d_%H%M%S')}.zip",
            )
        except Exception as e:
            raise ZipFileGenerationException(
                f"{AgentErrors.ZIP_FILE_GENERATION_FAILURE.value}: {str(e)}",
                e,
                str(e),
            )
