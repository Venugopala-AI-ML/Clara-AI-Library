from beartype import beartype
from beartype.door import is_bearable
from beartype.typing import Dict, List

from clara_ai.azure.acs_index_manager import ACSIndexManager
from clara_ai.azure.acs_vectorstore import ACSVectorStore
from clara_ai.datamodels.document_types.base_document import (
    AzureSearchIndexDocument,
)
from clara_ai.datamodels.document_types.chat_document import (
    SearchIndexFileContentChunkDocument,
    SearchIndexFileSectionChunkDocument,
)
from rag_app.rag.models.request_dto import (
    AzureAISearchConfig,
    EmbeddingServiceConfig,
)


@beartype
async def upload_embedded_chunks_to_index(
    chunks: List[SearchIndexFileContentChunkDocument],
    ai_search_config: AzureAISearchConfig,
    custom_metadata: Dict[str, str] | None,
    embedding_config: EmbeddingServiceConfig,
):
    if is_bearable(chunks, List[SearchIndexFileSectionChunkDocument]):
        chunk_class = SearchIndexFileSectionChunkDocument
    else:
        chunk_class = SearchIndexFileContentChunkDocument

    manager = ACSIndexManager(
        azure_ai_search_endpoint=ai_search_config.endpoint,
        embedding_config=embedding_config,
    )

    index = ACSVectorStore(
        manager=manager,
        chunk_class=chunk_class,
        index_name=ai_search_config.index_name,
        endpoint=ai_search_config.endpoint,
    )

    custom_field_names = (
        [k for k in custom_metadata] if custom_metadata else []
    )

    await index.async_index_documents(
        documents=chunks,
        vector_store_dimensions=embedding_config.vectorstore_dimensions,
        custom_filter_fields=custom_field_names,
    )


@beartype
async def delete_documents_from_index(
    filter: str,
    ai_search_config: AzureAISearchConfig,
) -> int:
    manager = ACSIndexManager(
        azure_ai_search_endpoint=ai_search_config.endpoint,
    )

    index = ACSVectorStore(
        manager=manager,
        chunk_class=AzureSearchIndexDocument,
        index_name=ai_search_config.index_name,
        endpoint=ai_search_config.endpoint,
    )

    num_results = await index.async_delete_acs_index_documents(filter=filter)
    return num_results
