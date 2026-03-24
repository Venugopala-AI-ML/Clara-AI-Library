from clara_ai.datamodels.requests.dto import IndexStatistics
from rag_app.rag.models.request_dto import IndexStatsRequestDTO
from rag_app.rag_engine.indexing.core.api_functions import (
    generate_index_statistics,
)


async def pull_index_statistics(
    payload: IndexStatsRequestDTO,
) -> IndexStatistics:

    index_statistics = await generate_index_statistics(
        ai_search_config=payload.search_config,
    )
    return index_statistics
