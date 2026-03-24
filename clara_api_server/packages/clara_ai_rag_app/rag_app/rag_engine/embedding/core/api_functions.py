from logging import Logger

from beartype import beartype
from beartype.door import is_bearable
from beartype.typing import List

from clara_ai.azure.acs_embeddings import EmbeddingClient
from clara_ai.azure.acs_index_manager import ACSIndexManager
from clara_ai.azure.acs_vectorstore import ACSVectorStore
from clara_ai.azure.inference_embed_client import (
    InferenceEmbeddingServiceApi,
)
from clara_ai.azure.inference_embeddings import (
    InferenceModelsEmbeddingClient,
    figures_embedding_generation,
)
from clara_ai.datamodels.document_types.chat_document import (
    SearchIndexFileContentChunkDocument,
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
async def embed_chunks(
    chunks: List[SearchIndexFileContentChunkDocument],
    ai_search_config: AzureAISearchConfig,
    embed_config: EmbeddingServiceConfig,
    embed_images_directly: bool,
    logger: Logger,
):

    if is_bearable(chunks, List[SearchIndexFileSectionChunkDocument]):
        chunk_class = SearchIndexFileSectionChunkDocument
    else:
        chunk_class = SearchIndexFileContentChunkDocument

    manager = ACSIndexManager(
        azure_ai_search_endpoint=ai_search_config.endpoint,
        embedding_config=embed_config,
    )

    index = ACSVectorStore(
        manager=manager,
        chunk_class=chunk_class,
        index_name=ai_search_config.index_name,
        endpoint=ai_search_config.endpoint,
    )

    # If the embedding service is configured to embed images, use the InferenceEmbeddingServiceApi
    if (
        embed_config.service_type == EmbeddingServiceType.AZURE_INFERENCE
        and embed_images_directly
    ):
        cohere_client = InferenceEmbeddingServiceApi(
            url=embed_config.endpoint,
            model=embed_config.embedding_model_name,
            to_embed_images=embed_images_directly,
        )
        cohere_embeddings_client = InferenceModelsEmbeddingClient(
            embedding_api_in=cohere_client, is_image=True
        )

        # Pass the text, tables and Images aggregated chunks, only image chunks with embeddingss will be left out
        chunks_to_pass = [chunk for chunk in chunks if chunk.is_image != True]
        embed_result = (
            await index.async_generate_documents(
                chunks_to_pass,
                cohere_embeddings_client,
                embed_config.embedding_model_name,
                logger,
            )
            if chunks_to_pass
            else []
        )
        for chunk in chunks:
            if chunk.is_image == True:
                embed_result.append(chunk)

    else:
        if embed_config.service_type == EmbeddingServiceType.AZURE_INFERENCE:
            cohere_client = InferenceEmbeddingServiceApi(
                url=embed_config.endpoint,
                model=embed_config.embedding_model_name,
            )
            embeddings_client = InferenceModelsEmbeddingClient(
                embedding_api_in=cohere_client
            )

        elif embed_config.service_type == EmbeddingServiceType.AZURE_OPENAI:
            openai_client = AzureOpenAiApi(
                url=embed_config.endpoint,
                api_versions=AZURE_OPENAI_VERSIONS,
            )
            embeddings_client = EmbeddingClient(
                azure_openai_api_in=openai_client
            )
        else:
            raise ValueError(
                f"Unsupported embedding service type: {embed_config.service_type}"
            )

        await index.async_generate_documents(
            chunks,
            embeddings_client,
            (
                embed_config.deployment_name
                if isinstance(embeddings_client, EmbeddingClient)
                else embed_config.embedding_model_name
            ),
            logger,
        )


@beartype
async def process_images_and_generate_embeddings(
    embed_config: EmbeddingServiceConfig,
    image_chunks: List[SearchIndexFileContentChunkDocument],
    embed_images_directly: bool = True,
) -> List[SearchIndexFileSectionChunkDocument]:
    """Process the images and generate embeddings for the images.

    Args:
        embed_config (AzureInferenceEmbeddingConfig): Configuration for the embedding service.
        image_chunks (List[SearchIndexFileContentChunkDocument]): List of image chunks

    Returns:
        List[SearchIndexFileSectionChunkDocument]: List of content chunks with embedded images.

    """
    if embed_config.service_type != EmbeddingServiceType.AZURE_INFERENCE:
        raise ValueError(
            "Embedding service type must be AZURE_INFERENCE to embed images."
        )
    # Generate embeddings for the uploaded images
    embed_service = InferenceEmbeddingServiceApi(
        url=embed_config.endpoint,
        model=embed_config.embedding_model_name,
        to_embed_images=embed_images_directly,
    )
    embedded_images = await figures_embedding_generation(
        embed_client=InferenceModelsEmbeddingClient(
            embedding_api_in=embed_service, is_image=True
        ),
        image_chunks_to_embed=image_chunks,
    )

    return embedded_images


@beartype
async def update_image_chunks(
    image_chunks: List[SearchIndexFileContentChunkDocument],
):
    """Update the image chunks object.

    Args:
         image_chunks (List[SearchIndexFileContentChunkDocument]): List of image chunks

    Returns:
         List[SearchIndexFileSectionChunkDocument]: List of content chunks with embedded images.

    """
    # Recreate the image chunks with the embedded images
    recreated_image_chunks: SearchIndexFileSectionChunkDocument = []
    for image_chunk in image_chunks:
        recreated_image_chunks.append(
            SearchIndexFileSectionChunkDocument.create_instance(
                contentVector=image_chunk.content_vector,
                uuid=image_chunk.uuid,
                text=image_chunk.text,
                filename=image_chunk.filename,
                pagenumber=image_chunk.pagenumber,
                content_coordinates=image_chunk.content_coordinates,
                data_enrichment=image_chunk.data_enrichment,
                section_hierarchy=image_chunk.section_hierarchy,
                content_role=image_chunk.content_role,
                is_image=image_chunk.is_image,
                content_as_base64_string="",
                other_pages=[],
                other_pages_content_coordinates={},
                subheaders_within_text=[],
                image_url="",
            )
        )

    return recreated_image_chunks
