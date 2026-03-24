from beartype.typing import List

from clara_ai.datamodels.document_types.base_document import (
    AzureSearchIndexDocument,
)
from rag_app.rag.models.request_dto import RetrievalRequestDTO
from rag_app.rag_engine.retrieval.core.api_functions import (
    search_index_for_relevant_chunks,
)


async def retrieve_chunks(
    payload: RetrievalRequestDTO,
) -> List[AzureSearchIndexDocument]:
    relevant_chunks = await search_index_for_relevant_chunks(
        query=payload.query,
        filter=payload.filter,
        search_config=payload.search_config,
        embedding_config=payload.embedding_config,
    )
    return relevant_chunks
