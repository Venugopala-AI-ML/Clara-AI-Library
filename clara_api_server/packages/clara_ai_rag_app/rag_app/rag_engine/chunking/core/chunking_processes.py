from beartype import beartype
from beartype.typing import List, Optional

from clara_ai.datamodels.document_types.chat_document import (
    SearchIndexFileContentChunkDocument,
    SearchIndexFileSectionChunkDocument,
)
from rag_app.rag.models.request_dto import (
    EmbeddingServiceConfig,
)
from rag_app.rag_engine.chunking.core.azure_text_enrichment import (
    apply_text_enrichment_to_chunks_using_sdk,
)
from rag_app.rag_engine.chunking.core.section_aggregator import (
    aggregate_formatted_output_into_section_chunks,
)


@beartype
async def aggregate_paragraph_chunks(
    chunks: List[SearchIndexFileContentChunkDocument],
    embeddings_config: EmbeddingServiceConfig,
    target_chunk_size: Optional[int] = None,
    overlap_size: Optional[int] = None,
    custom_metadata: Optional[dict[str, str]] = None,
) -> List[SearchIndexFileSectionChunkDocument]:
    try:
        return aggregate_formatted_output_into_section_chunks(
            formatted_output=chunks,
            embeddings_config=embeddings_config,
            target_chunk_size=target_chunk_size,
            overlap_size=overlap_size,
            custom_filter_fields=custom_metadata,
        )
    except Exception as e:
        raise RuntimeError(
            f"Error in aggregate_paragraph_chunks: {type(e)}: {str(e)}"
        )


@beartype
async def apply_enrichment_to_chunks(
    chunks: List[SearchIndexFileContentChunkDocument],
    ai_multi_service_endpoint: str,
    endpoint_retires: int = 2,
) -> List[SearchIndexFileContentChunkDocument]:
    result2 = apply_text_enrichment_to_chunks_using_sdk(
        chunk_list=chunks,
        retries=endpoint_retires,
        endpoint=ai_multi_service_endpoint,
    )
    return result2
