
import json
from contextlib import AsyncExitStack
from dataclasses import asdict

import aioresult
import anyio
import anyio.abc
import anyio.from_thread
from beartype.typing import Any, Generator, Iterator, TypeVar

from clara_ai.api_utils.custom_exceptions import ServiceBusSenderException
from clara_ai.api_utils.logging import get_named_logger
from clara_ai.azure.service_bus_status import AsyncServiceBusSender
from clara_ai.datamodels.document_types.chat_document import (
    SearchIndexFileContentChunkDocument,
    SearchIndexFileSectionChunkDocument,
)
from clara_ai.datamodels.requests.configs import (
    BusTransportType,
    OutputArtifacts,
)
from clara_ai.datamodels.requests.dto import (
    LlmTokenUsage,
    LlmUsageSvcBusMsgDTO,
    StatusUpdateDTO,
)
from rag_app.configs.env_config import app_config
from rag_app.constants.app_constants import (
    ANALYZE_RESULT_OUTPUT_DIR,
    DOCUMENT_INTELLIGENCE_IMAGE_EXTENSIONS,
    MARKDOWN_PAGES_OUTPUT_DIR,
    PYTHON_EXTRACTION_FILE_EXTENSIONS,
    RECOVERABLE_EXCEPTIONS,
)
from rag_app.rag.functions.extraction_generators.extraction_generator import (
    extracted_content_generator,
)
from rag_app.rag.models.request_dto import (
    IngestionRequestDTO,
)
from rag_app.rag_engine.chunking.core.api_functions import (
    aggregate_and_enrich_base_chunks,
)
from rag_app.rag_engine.embedding.core.api_functions import (
    embed_chunks,
    process_images_and_generate_embeddings,
)
from rag_app.rag_engine.indexing.core.api_functions import (
    upload_embedded_chunks_to_index,
)
from rag_app.rag_engine.shared.core.api_functions import (
    upload_data_artifacts_to_blob,
    upload_image_artifacts_to_blob,
)
from rag_app.utilities.utils import exc_to_msg
from clara_ai.api_utils.custom_test_exception import (
    ImBrokenAndStupidError,
    ImBrokenAndExtremelyStupidError,
)


async def raise_error_in_subprocess(
    rest_id: str,
    use_base_exception: bool = False,
) -> None:
    """Raise an error in a subprocess to test error handling.

    Args:
        rest_id (str): The unique identifier for the request.

    """
    logger, handler = get_named_logger(
        "RagService.raises_error_in_subprocess",
        app_insights_connection_string=app_config.APPLICATIONINSIGHTS_CONNECTION_STRING,
        rest_id=rest_id,
    )
    try:
        logger.info("Raising an error in a subprocess to test error handling.")
        if use_base_exception:
            raise ImBrokenAndExtremelyStupidError()
        else:
            raise ImBrokenAndStupidError()
    except Exception as e:
        logger.error(f"An error occurred: {exc_to_msg(e)}")
        raise
