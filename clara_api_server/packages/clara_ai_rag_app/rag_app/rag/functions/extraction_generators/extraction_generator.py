import anyio
import anyio.from_thread
from beartype import beartype
from beartype.typing import (
    Any,
    AsyncGenerator,
    Generator,
    Optional,
    TypeVar,
)

from clara_ai.api_utils.logging import LoggerType
from clara_ai.datamodels.document_types.chat_document import (
    SearchIndexFileContentChunkDocument,
)
from clara_ai.datamodels.requests.dto import LlmTokenUsage
from rag_app.constants.app_constants import (
    DOCUMENT_INTELLIGENCE_IMAGE_EXTENSIONS,
    PYTHON_EXTRACTION_FILE_EXTENSIONS,
    HTML_FILE_EXTENSIONS
)
from rag_app.rag.functions.extraction_generators.extraction_generator_doc_int_other import (
    get_extracted_content_nonpdf,
)
from rag_app.rag.functions.extraction_generators.extraction_generator_doc_int_pdf import (
    ExtractedContentGeneratorPDF,
)
from rag_app.rag.functions.extraction_generators.extraction_generator_python import (
    get_extracted_content_python,
    get_extracted_html_content
)
from rag_app.rag.models.request_dto import (
    IngestionRequestDTO,
)
from rag_app.rag_engine.shared.core.api_functions import (
    pull_and_initialize_file_from_blob,
)

T = TypeVar("T")


async def extracted_content_generator(
    payload: IngestionRequestDTO,
    rest_id: int,
    logger: LoggerType,
    image_chunks: Optional[list[SearchIndexFileContentChunkDocument]] = None,
    llm_usages: Optional[list[LlmTokenUsage]] = None,
) -> AsyncGenerator[SearchIndexFileContentChunkDocument, None, None]:
    """Asynchronously generate extracted content from a file.

    Args:
        payload (IngestionRequestDTO): The data transfer object containing the ingestion details.
        rest_id (str): The unique identifier for the request.
        logger (LoggerType): The logger instance to be used for logging.
        image_chunks (Optional[list[SearchIndexFileContentChunkDocument]]): Ref
            to external list for collecting image chunks.

    Yields:
        SearchIndexFileContentChunkDocument: The extracted content chunks.

    """
    # if base_chunks is None:
    #     base_chunks = []
    # if image_chunks is None:
    #     image_chunks = []
    # if analyzed_chunks is None:
    #     analyzed_chunks = []
    logger.info(
        "Downloading file from blob storage rest_id: "
        f"{rest_id, type(rest_id)} ..."
    )
    file = await pull_and_initialize_file_from_blob(
        azure_blob_config=payload.blob_config,
    )
    logger.info("File downloaded from blob storage.")
    if file.extension in [".pdf"]:
        async for item in ExtractedContentGeneratorPDF(
            payload=payload,
            rest_id=rest_id,
            logger=logger,
            file=file,
            image_chunks=image_chunks,
        ):
            yield item
    elif file.extension in DOCUMENT_INTELLIGENCE_IMAGE_EXTENSIONS:
        async for item in get_extracted_content_nonpdf(
            payload=payload,
            rest_id=rest_id,
            logger=logger,
            file=file,
            image_chunks=image_chunks,
            llm_usages=llm_usages,
        ):
            yield item
    elif file.extension in PYTHON_EXTRACTION_FILE_EXTENSIONS:
        async for item in get_extracted_content_python(
            payload=payload,
            rest_id=rest_id,
            logger=logger,
            file=file,
        ):
            yield item
    # HTML file support is not yet in requirement , hence kept outside of the current work flow
    # elif file.extension in HTML_FILE_EXTENSIONS:
    #     async for item in get_extracted_html_content(
    #         payload=payload, 
    #         rest_id=rest_id, 
    #         logger=logger,
    #         file=file,
    #     ):
    #         yield item
    else:
        raise ValueError(
            f"Unsupported file extension: {file.extension}. "
            "Only PDF files are supported."
        )
