import io
from dataclasses import dataclass
from io import BytesIO
from time import perf_counter

from azure.ai.documentintelligence.aio import (
    DocumentIntelligenceClient as AsyncDocumentIntelligenceClient,
)
from azure.ai.documentintelligence.models import (
    AnalyzeOutputOption,
    AnalyzeResult,
)
from azure.identity import DefaultAzureCredential

# from concurrent.futures import ThreadPoolExecutor
from beartype.typing import List, Tuple

# from prettytable import PrettyTable
from pypdf import PdfReader, PdfWriter

from clara_ai.api_utils.is_icon import is_icon
from clara_ai.api_utils.logging.ray_log_handler import RayLogHandler
from rag_app.constants.app_constants import IMAGE_DIMENSIONS

# from azure.ai.formrecognizer._models import AnalyzeResult
from rag_app.utilities.utils import RetryFormRecognizer

logger, log_handler = RayLogHandler.get_handled_logger(fallback_name=__name__)


@dataclass
class PDFChunk:
    """:param page_mapping: it is mapping of new page number to original page number,
    key is page index and value is page number.
    e.g. {0: 1, 1: 2, ...}
    """

    page_mapping: dict[int, int]
    file_bytes: bytes


@dataclass
class AnalyzedChunk:
    analyzed_result: AnalyzeResult
    figures_content: list


retry_form_recognizer = RetryFormRecognizer()

# Should be moved to Azure SDK


# def split_and_chunk_pdf(pdf_data, chunk_size=5):
#     pdf_reader = PdfReader(io.BytesIO(pdf_data))
#     chunks = []
#     pdf_writer = PdfWriter()
#     chunk_page_count = 0
#     chunk_number = 0

#     for page_num in range(len(pdf_reader.pages)):
#         pdf_writer.add_page(pdf_reader.pages[page_num])
#         chunk_page_count += 1

#         if chunk_page_count == chunk_size or page_num == len(pdf_reader.pages) - 1:
#             chunk_stream = io.BytesIO()
#             pdf_writer.write(chunk_stream)
#             chunks.append(
#                 {"data": chunk_stream.getvalue(), "chunk_number": chunk_number}
#             )
#             chunk_number += 1
#             pdf_writer = PdfWriter()
#             chunk_page_count = 0

#     return chunks


# def process_chunks_concurrently(chunks, num_workers=az_config.THREAD_POOL_MAX_WORKERS):
#     with ThreadPoolExecutor(max_workers=num_workers) as executor:
#         tasks = []
#         for chunk in chunks:
#             tasks.append(
#                 executor.submit(analyze_read, chunk["data"], chunk["chunk_number"])
#             )
#         results = [task.result() for task in tasks]

#     # Aggregate results into a single dictionary
#     aggregated_result = {"paragraphs": [], "tables": [], "page_numbers": []}

#     for result in results:
#         aggregated_result["paragraphs"].extend(result.get("paragraphs", []))
#         aggregated_result["tables"].extend(result.get("tables", []))
#         aggregated_result["page_numbers"].extend(result.get("page_numbers", []))

#     return aggregated_result


# @retry_form_recognizer
# def analyze_read(data, chunk_number):
#     document_analysis_client = DocumentAnalysisClient(
#         endpoint=az_config.FORMRECOGNIZER_ENDPOINT,
#         credential=AzureKeyCredential(az_config.FORMRECOGNIZER_KEY),
#     )

#     poller = document_analysis_client.begin_analyze_document(
#         az_config.FORMRECOGNIZER_MODEL, document=data
#     )
#     result = poller.result()
#     analyze_result_dict = result.to_dict()
#     # Update the page numbers in the bounding regions
#     for paragraph in analyze_result_dict.get("paragraphs", []):
#         for bounding_region in paragraph.get("bounding_regions", []):
#             bounding_region["page_number"] += (chunk_number * 5)

#     for table in analyze_result_dict.get("tables", []):
#         for bounding_region in table.get("bounding_regions", []):
#             bounding_region["page_number"] += (chunk_number * 5)
#     return analyze_result_dict

# def analyze_file(file_bytes: bytes):
#     document_analysis_client = DocumentAnalysisClient(
#         endpoint=az_config.FORMRECOGNIZER_ENDPOINT, credential=AzureKeyCredential(az_config.FORMRECOGNIZER_KEY)
#     )

#     poller = document_analysis_client.begin_analyze_document(
#         az_config.FORMRECOGNIZER_MODEL, document=file_bytes
#     )
#     result = poller.result()
#     analyze_result_dict = result.to_dict()
#     return analyze_result_dict


async def analyze_document_with_figures(
    document_intelligence_client: AsyncDocumentIntelligenceClient,
    file_bytes: bytes,
    model_id: str = "prebuilt-layout",
    image_detection: bool = False,
) -> Tuple[AnalyzeResult, str]:
    output = [AnalyzeOutputOption.FIGURES] if image_detection else None
    poller = await document_intelligence_client.begin_analyze_document(
        model_id=model_id,
        body=file_bytes,
        # features=[DocumentAnalysisFeature.OCR_HIGH_RESOLUTION],
        output=output,
        content_type="application/octet-stream",
    )
    result: AnalyzeResult = await poller.result()

    return result, poller.details["operation_id"]


async def async_classify_file(
    file_bytes: bytes,
    file_extension: str,
    file_classification: str,
    classifier_model_id: str,
    document_intelligence_endpoint: str,
    document_intelligence_key: str,
    file_classification_num_pages: int = 10,
):
    t1 = perf_counter()
    if file_extension == ".pdf":
        reader = PdfReader(io.BytesIO(file_bytes))
        writer = PdfWriter()
        for i, page in enumerate(reader.pages):
            if i >= file_classification_num_pages:
                break
            writer.add_page(page)
        buffer = BytesIO()
        writer.write(buffer)
        file_bytes = buffer.getvalue()
    async with AsyncDocumentIntelligenceClient(
        endpoint=document_intelligence_endpoint,
        credential=DefaultAzureCredential(),
    ) as document_intelligence_client:
        poller = await document_intelligence_client.begin_classify_document(
            classifier_model_id,
            classify_request=file_bytes,
            content_type="application/octet-stream",
        )
        result: AnalyzeResult = await poller.result()
    # poller = await async_document_analysis_client.begin_classify_document(
    #     az_config.CUSTOM_CLASSIFIER_MODEL, document=file_bytes
    # )
    # result = await poller.result()
    logger.info(f"Time taken to classify file: {perf_counter() - t1}s")
    return result.documents[0].doc_type == file_classification


async def download_figures_as_content(
    document_intelligence_client: AsyncDocumentIntelligenceClient,
    result: AnalyzeResult,
    operation_id: str,
) -> List:
    """Downloads the figures extracted from the document and returns them as in-memory content."""
    figures_content = []

    if result.figures:
        for figure in result.figures:
            if figure.id:
                # Fetch figure using the client, still within async with context
                response = await document_intelligence_client.get_analyze_result_figure(
                    model_id=result.model_id,
                    result_id=operation_id,
                    figure_id=figure.id,
                )

                # Store the image content in memory using BytesIO
                image_content = BytesIO()
                async for chunk in response:
                    image_content.write(chunk)

                image_content.seek(
                    0
                )  # Move the pointer to the start of the stream
                figures_content.append(
                    {"details": figure, "data": image_content}
                )
    else:
        print("No figures found.")

    return figures_content


async def async_analyze_file(
    file_bytes: bytes,
    document_intelligence_endpoint: str,
    model_id: str,
    image_detection: bool = False,
) -> Tuple[AnalyzeResult, List]:

    async with AsyncDocumentIntelligenceClient(
        endpoint=document_intelligence_endpoint,
        credential=DefaultAzureCredential(),
    ) as document_intelligence_client:
        # Analyze the document and extract figures
        result, operation_id = await analyze_document_with_figures(
            document_intelligence_client,
            file_bytes,
            model_id=model_id,
            image_detection=image_detection,
        )
        if image_detection:
            # Download the extracted figures as content
            figures_content = await download_figures_as_content(
                document_intelligence_client, result, operation_id
            )
            for figure in figures_content:
                figure["is_icon"] = is_icon(
                    figure["data"],
                    IMAGE_DIMENSIONS["size_threshold"],
                    IMAGE_DIMENSIONS["dimension_threshold"],
                )
        else:
            figures_content = []
        # analyze_result_dict = result.as_dict()
    return result, figures_content
