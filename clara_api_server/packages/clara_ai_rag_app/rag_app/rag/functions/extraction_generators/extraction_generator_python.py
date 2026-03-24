
from beartype.typing import (
    AsyncGenerator,
)

from clara_ai.api_utils.logging import LoggerType
from clara_ai.datamodels.document_types.chat_document import (
    SearchIndexFileContentChunkDocument,
)
from clara_ai.datamodels.requests.configs import (
    OutputArtifacts,
)
from rag_app.constants.app_constants import (
    MARKDOWN_PAGES_OUTPUT_DIR,
)
from rag_app.rag.models.request_dto import (
    IngestionRequestDTO,
)
from rag_app.rag_engine.extraction.core.partitioning import (
    DocumentPartitioner
)
from rag_app.rag_engine.extraction.core.api_functions import (
    convert_markdown_pages_to_base_chunks,
    extract_file_content_to_markdown,
)
from rag_app.rag_engine.shared.core.api_functions import (
    upload_data_artifacts_to_blob,
)
from rag_app.utilities.blob_file import BlobFile


async def get_extracted_content_python(
    payload: IngestionRequestDTO,
    rest_id: str,
    logger: LoggerType,
    file: BlobFile,
) -> AsyncGenerator[SearchIndexFileContentChunkDocument, None]:
    markdown_pages = await extract_file_content_to_markdown(
        file=file,
        embedding_model=payload.embedding_config.embedding_model_name
    )
    if (
        OutputArtifacts.MARKDOWN_PAGES
        in payload.upload_output_artifacts
    ):
        await upload_data_artifacts_to_blob(
            blob_config=payload.blob_config,
            output_dir=MARKDOWN_PAGES_OUTPUT_DIR,
            rest_id=rest_id,
            data_artifacts=markdown_pages,
        )
    base_chunks = await convert_markdown_pages_to_base_chunks(
        markdown_pages=markdown_pages,
        filename=file.filename,
        blob_path=payload.blob_config.source_blob_path,
        is_sensitive=payload.is_sensitive,
        metadata=payload.filterable_metadata,
    )
    for chunk in base_chunks:
        yield chunk

async def get_extracted_html_content(
    payload: IngestionRequestDTO,
    rest_id: str,
    logger: LoggerType,
    file: BlobFile,
) -> AsyncGenerator[SearchIndexFileContentChunkDocument, None, None]:
    partitioner = DocumentPartitioner(to_embed_image=payload.embed_images_directly)
    html_chunks = await partitioner.generate_formatted_output_for_html_files(
        data=file.bytes,
        file_name=file.filename,
        blob_path=payload.blob_config.source_blob_path,
        is_sensitive=payload.is_sensitive,
        filterable_metadata=payload.filterable_metadata,
    )
    for chunk in html_chunks:
        yield chunk