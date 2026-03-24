import asyncio
import datetime
import io
import random
from dataclasses import dataclass

from azure.ai.documentintelligence.aio import (
    DocumentIntelligenceClient as AsyncDocumentIntelligenceClient,
)
from azure.ai.documentintelligence.models import (
    AnalyzeOutputOption,
)
from azure.core.credentials import AzureKeyCredential
from azure.core.exceptions import HttpResponseError
from azure.identity import DefaultAzureCredential
from pypdf import PdfReader, PdfWriter

from agents_apis.common_dto import AnalyzedChunk
from agents_apis.configs.logging_config import logger as log
from agents_apis.constants.constants import (
    FORMRECOGNIZER_MODEL,
)


@dataclass
class PDFChunk:
    """
    :param page_mapping: it is mapping of new page number to original page number,
    key is page index and value is page number.
    e.g. {0: 1, 1: 2, ...}
    """

    page_mapping: dict
    file_bytes: bytes


class ChunkExtractor:

    def _get_pdf_chunks(
        self, document: PdfReader, num_pages: int = 5
    ) -> list[PDFChunk]:
        """
        Splits a PDF document into smaller chunks of specified number of pages.

        Args:
            document (PdfReader): The PDF document to be chunked.
            num_pages (int, optional): The number of pages per chunk. Defaults to 5.

        Returns:
            list[PDFChunk]: A list of PDFChunk objects,
            each containing a subset of the original document's pages.
        """
        log.info(f"Chunking the document in pages of {num_pages}...")
        chunks = []
        pages_len = len(document.pages)
        for i in range(0, pages_len, num_pages):
            chunk_pages = document.pages[i : i + num_pages]
            new_pdf = PdfWriter()
            for page in chunk_pages:
                new_pdf.add_page(page)
            buffer = io.BytesIO()
            new_pdf.write(buffer)
            buffer.seek(0)
            chunks.append(
                PDFChunk(
                    page_mapping=dict(
                        zip(
                            range(len(new_pdf.pages)),
                            range(i + 1, i + num_pages + 1),
                        )
                    ),
                    file_bytes=buffer.getvalue(),
                )
            )
        return chunks

    async def analyze_document_with_figures(
        self,
        form_recognizer_model: str,
        document_intelligence_client: AsyncDocumentIntelligenceClient,
        file_bytes: bytes,
    ):
        """
        Analyzes a document with figures using the specified form recognizer model.

        Args:
            form_recognizer_model (str): The model ID to use for form recognition.
            document_intelligence_client (AsyncDocumentIntelligenceClient): The client to use for document analysis.
            file_bytes (bytes): The document content in bytes.

        Returns:
            tuple: A tuple containing the analysis result and the operation ID.
        """
        try:
            log.info("begin_analyze_document - START")
            await asyncio.sleep(5)
            current_utc_timestamp = int(datetime.datetime.now(datetime.timezone.utc).timestamp())
            log.info(f"Current DateTime just before DI call - {current_utc_timestamp}")
            poller = await document_intelligence_client.begin_analyze_document(
                form_recognizer_model,
                body=file_bytes,
                output=[AnalyzeOutputOption.FIGURES],
                content_type="application/octet-stream",
            )
            result = await poller.result()
            log.info("begin_analyze_document - END")
            return result, poller.details["operation_id"]
        except Exception as exec:
            log.error(
                f"Exception occured in check_index_exist | {type(exec)} {str(exec)}"
            )


    async def async_analyze_file(
        self,
        form_recognizer_url: str,
        form_recognizer_key: str,
        file_bytes: bytes,
    ):
        """
        Asynchronously analyzes a file using Azure Form Recognizer and extracts figures.

        Args:
            form_recognizer_url (str): The URL endpoint for the Azure Form Recognizer service.
            form_recognizer_key (str): The API key for the Azure Form Recognizer service.
            file_bytes (bytes): The file content in bytes to be analyzed.
            download_figures (bool, optional): Flag indicating whether to download the extracted figures. Defaults to True.

        Returns:
            tuple: A tuple containing the analysis result and the extracted figures content.
        """
        credential = (
            AzureKeyCredential(form_recognizer_key)
            if form_recognizer_key
            else DefaultAzureCredential()
        )
        async with AsyncDocumentIntelligenceClient(
            endpoint=form_recognizer_url,
            credential=credential,
        ) as document_intelligence_client:
            # Analyze the document and extract figures
            result, operation_id = await self.analyze_document_with_figures(
                FORMRECOGNIZER_MODEL, document_intelligence_client, file_bytes
            )
            
        return result

    async def _analyze_chunk(
        self,
        form_recognizer_url: str,
        form_recognizer_key: str,
        file_bytes: bytes,
        page_mapping: dict,
        retry_limit: int = 3,
        backoff_factor: int = 3,
    ):
        """
        Analyzes a chunk of a document by calling an asynchronous file analysis function with retry logic.
        Args:
            file_bytes (bytes): The bytes of the file to be analyzed.
            page_mapping (dict): A dictionary mapping page numbers to their respective content.
            retry_limit (int, optional): The number of times to retry the analysis in case of failure. Defaults to 3.
            backoff_factor (int, optional): The factor by which to increase the wait time between retries. Defaults to 3.
        Returns:
            AnalyzedChunk: An object containing the page mapping, analyzed result, and figures content.
        Raises:
            HttpResponseError: If the analysis fails after the specified number of retries.
        """
        for i in range(retry_limit):
            try:

                # Analyze the document and extract figures
                result = await self.async_analyze_file(
                    form_recognizer_url, form_recognizer_key, file_bytes
                )
                return AnalyzedChunk(
                    page_mapping=page_mapping,
                    analyzed_result=result,
                    figures_content=[],
                )
            except HttpResponseError as e:
                wait_time = backoff_factor * (2**i)
                log.error(
                    f"Error occured during form recognizer call. {type(e)}: {str(e)}. Retrying in {wait_time}s..."
                )
                if i < retry_limit - 1:
                    await asyncio.sleep(wait_time)
                    continue
                raise

    async def get_analyzed_document_chunks(
        self,
        form_recognizer_url: str,
        form_recognizer_key: str,
        document: PdfReader,
        chunk_size: int = 2000,
    ) -> list[AnalyzedChunk]:
        """
        Asynchronously fetches analyzed document chunks using Azure Form Recognizer.

        Args:
            form_recognizer_url (str): The URL of the Azure Form Recognizer service.
            form_recognizer_key (str): The API key for the Azure Form Recognizer service.
            document (PdfReader): The PDF document to be analyzed.
            chunk_size (int, optional): The size of each chunk in pages. Defaults to 10.

        Returns:
            list[AnalyzedChunk]: A list of analyzed document chunks.

        Raises:
            InvalidRequestException: If the file format is not supported.
        """
        log.info("Fetching analyzed document chunks...")
        chunks = self._get_pdf_chunks(document, chunk_size)
        cors = [
            self._analyze_chunk(
                form_recognizer_url,
                form_recognizer_key,
                chunk.file_bytes,
                chunk.page_mapping,
                3,
                3,
            )
            for chunk in chunks
        ]
        log.info("Calling form recognizer in chunks of bytes of document...")
        results = []
        batch_size = 15
        for i in range(0, len(cors), batch_size):
             # Generate a random wait time between, for example, 1 to 5 seconds
            current_utc_timestamp = int(datetime.datetime.now(datetime.timezone.utc).timestamp())
            log.info(f"Current DateTime  before DI call- {current_utc_timestamp}")
            # wait_time = random.uniform(1, 5)
            # log.info(f"Sleep for  - {wait_time} seconds")
            # await asyncio.sleep(wait_time)
            results.extend(
                await asyncio.gather(
                    *cors[i : i + batch_size],
                    return_exceptions=True,
                )
            )
        log.info("Calling form recognizer in chunks of bytes of document... END")
        return list(results)
