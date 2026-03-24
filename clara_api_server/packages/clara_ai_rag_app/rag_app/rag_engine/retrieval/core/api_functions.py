from beartype import beartype
from beartype.typing import List, Optional

from clara_ai.azure.acs_embeddings import EmbeddingClient
from clara_ai.azure.acs_index_manager import ACSIndexManager
from clara_ai.azure.acs_retriever import ACSRetriever
from clara_ai.azure.inference_embed_client import (
    InferenceEmbeddingServiceApi,
)
from clara_ai.azure.inference_embeddings import (
    InferenceModelsEmbeddingClient,
    async_get_embed_for_string,
)
from clara_ai.datamodels.document_types.base_document import (
    AzureSearchIndexDocument,
)
from clara_ai.datamodels.document_types.chat_document import (
    SearchIndexFileSectionChunkDocument,
)
from clara_ai.openai.openai_utils import AzureOpenAiApi
from rag_app.configs.env_config import AZURE_OPENAI_VERSIONS
from rag_app.rag.models.request_dto import (
    AzureAISearchConfig,
    EmbeddingServiceConfig,
    EmbeddingServiceType,
)


@beartype
async def search_index_for_relevant_chunks(
    query: str,
    search_config: AzureAISearchConfig,
    embedding_config: EmbeddingServiceConfig,
    filter: Optional[str] = None,
) -> List[AzureSearchIndexDocument]:

    if embedding_config.service_type == EmbeddingServiceType.AZURE_INFERENCE:
        cohere_client = InferenceEmbeddingServiceApi(
            embedding_config.endpoint,
            embedding_config.embedding_model_name,
        )
        embeddings_client = InferenceModelsEmbeddingClient(
            embedding_api_in=cohere_client
        )
        embedded_query = await async_get_embed_for_string(
            query, embeddings_client
        )
    elif embedding_config.service_type == EmbeddingServiceType.AZURE_OPENAI:
        openai_client = AzureOpenAiApi(
            url=embedding_config.endpoint,
            api_versions=AZURE_OPENAI_VERSIONS,
        )
        embeddings_client = EmbeddingClient(azure_openai_api_in=openai_client)
        embedded_query = await embeddings_client.async_get_embed_for_string(
            query, embedding_config.deployment_name
        )
    else:
        raise ValueError(
            f"Unsupported embedding service type: {embedding_config.service_type}"
        )

    manager = ACSIndexManager(
        azure_ai_search_endpoint=search_config.endpoint,
        embedding_config=embedding_config,
    )

    retriever = ACSRetriever(
        manager=manager,
        chunk_class=SearchIndexFileSectionChunkDocument,
        index_name=search_config.index_name,
        endpoint=search_config.endpoint,
    )

    retrieved_chunks = await retriever.async_semantic_search(
        query_text=query,
        vectorized_query=embedded_query,
        filter=filter,
    )
    return retrieved_chunks
