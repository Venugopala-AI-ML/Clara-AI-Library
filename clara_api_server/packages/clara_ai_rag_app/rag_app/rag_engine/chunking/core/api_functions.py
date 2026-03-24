from beartype import beartype

from clara_ai.datamodels.document_types.base_document import (
    assign_ids_to_documents,
)
from clara_ai.datamodels.document_types.chat_document import (
    SearchIndexFileContentChunkDocument,
)
from rag_app.rag.models.request_dto import (
    ChunkBy,
    ChunkingSettings,
    EmbeddingServiceConfig,
)
from rag_app.rag_engine.chunking.core.chunking_processes import (
    aggregate_paragraph_chunks,
    apply_enrichment_to_chunks,
)


@beartype
async def aggregate_and_enrich_base_chunks(
    base_chunks: list[SearchIndexFileContentChunkDocument],
    chunking_config: ChunkingSettings,
    custom_metadata: dict[str, str] | None,
    embeddings_config: EmbeddingServiceConfig,
) -> list[SearchIndexFileContentChunkDocument]:

    post_aggregation_chunks = (
        await aggregate_paragraph_chunks(
            chunks=base_chunks,
            embeddings_config=embeddings_config,
            target_chunk_size=chunking_config.target_section_chunk_size,
            overlap_size=chunking_config.target_section_chunk_overlap_size,
            custom_metadata=custom_metadata,
        )
        if chunking_config.chunk_by == ChunkBy.SECTION
        else base_chunks
    )

    if post_aggregation_chunks:
        assign_ids_to_documents(post_aggregation_chunks)

    enriched_chunks = (
        await apply_enrichment_to_chunks(
            chunks=post_aggregation_chunks,
            ai_multi_service_endpoint=chunking_config.text_analytics_endpoint,
        )
        if chunking_config.apply_text_analytics_enrichment
        else post_aggregation_chunks
    )

    return enriched_chunks
