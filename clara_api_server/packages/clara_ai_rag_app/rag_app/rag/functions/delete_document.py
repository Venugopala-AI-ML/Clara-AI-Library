from rag_app.rag.models.request_dto import DeleteDocumentDTO
from rag_app.rag_engine.indexing.core.api_functions import (
    delete_documents_from_index,
)


async def delete_indexed_documents(
    payload: DeleteDocumentDTO,
) -> int:

    number_chunks_deleted = await delete_documents_from_index(
        filter=payload.filter,
        ai_search_config=payload.search_config,
    )
    return number_chunks_deleted
