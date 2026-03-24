import asyncio
from enum import Enum

from beartype.typing import Any, Iterable, List, Optional
from pydantic import BaseModel, Field

from azure.ai.inference.models import EmbeddingInputType, ImageEmbeddingInput
from clara_ai.api_utils.logging.ray_log_handler import RayLogHandler
from clara_ai.azure.inference_embed_client import (
    InferenceEmbeddingServiceApi,
)
from clara_ai.datamodels.document_types.base_document import (
    AzureSearchIndexDocument,
)
from clara_ai.datamodels.document_types.chat_document import (
    SearchIndexFileContentChunkDocument,
    SearchIndexFileSectionChunkDocument,
)

logger, log_handler = RayLogHandler.get_handled_logger(fallback_name=__name__)


class EmbeddingRequest(BaseModel):
    """Pydantic model for validating an embedding request.

    Attributes:
        input (List[Any]): A list of image URLs or base64-encoded image strings.
        input_type (str): The type of input (e.g., 'text', 'query', 'document').
        model (str): The model to use for generating the embeddings. Default is 'embed-english-v3.0'.

    """

    input: List[Any]  # List of image URLs or base64-encoded image strings
    input_type: str = Field(
        default=EmbeddingInputType.TEXT.value
    )  # Type of input, such as 'text', 'query', 'document'


class EmbeddingInputType(str, Enum):
    """Enum defining the different types of inputs supported by the embedding service.

    Attributes:
        TEXT: Represents general text input.
        QUERY: Represents a search query to find the most relevant documents in a vector database.
        DOCUMENT: Represents a document stored in a vector database.

    """

    TEXT = "text"
    QUERY = "query"
    DOCUMENT = "document"


class InferenceModelsEmbeddingClient:
    def __init__(
        self,
        embedding_api_in: InferenceEmbeddingServiceApi,
        is_image: Optional[bool] = False,
    ):
        """Initializes the EmbeddingClient class with an AzureOpenAiApi client instance."""
        self.infer_client = embedding_api_in._client
        if is_image:
            self.infer_image_client = embedding_api_in._image_client

    def get_embed_for_strings_inference(
        self, text: Iterable[str]
    ) -> List[List[float]]:
        """Generates embeddings for an iterable of strings.

        Args:
            text (Iterable[str]): An iterable of strings to generate embeddings for.

        Returns:
            List[List[float]]: A list of embedding vectors for the given strings.

        """
        logger.info("Starting the Query embedding")
        text_embedding = self.infer_client.get_embeddings(content_list=text)
        logger.info("Finishing the Query embedding")
        return text_embedding

    async def get_embed_for_string_inference(self, text: str) -> List[float]:
        """Generates embeddings for a single string.

        Args:
            text (str): The text to generate embeddings for.

        Returns:
            List[float]: The embedding vector for the given text.

        """
        try:
            logger.info("Starting the Query embedding")
            text_embedding = await self.infer_client.embed(
                input=[text]
            )  # self.cohere_client.get_embeddings(content=text)
            logger.info("Finishing the Query embedding")
            return text_embedding
        except Exception as e:
            logger.exception("Error in generating embedding", exc_info=e)

    def get_embeddings_from_inference(
        self, chunks: list[AzureSearchIndexDocument]
    ) -> Optional[list[AzureSearchIndexDocument]]:
        """Synchronously generates embeddings for a list of AzureSearchIndexDocument objects.

        Args:
            chunks (list[AzureSearchIndexDocument]): A list of documents to generate embeddings for.

        Returns:
            Optional[list[AzureSearchIndexDocument]]: A list of documents with their embeddings, or None if the lengths do not match.

        """
        try:
            content_list = [
                chunk.generate_text_for_embedding() for chunk in chunks
            ]

            embeddings = self.infer_client.get_embeddings_chunks(content_list)

            if len(content_list) != len(embeddings):
                return None

            for i in range(len(chunks)):
                embedding_vector = embeddings[i]
                chunk = chunks[i]
                chunk[chunk.get_embedding_field_name()] = embedding_vector

            return chunks
        except Exception:
            logger.exception(
                "Error in generating embedding",
                exc_info=True,
            )
            return None

    async def embed_images(
        self, image: AzureSearchIndexDocument
    ) -> List[float]:
        """Generate embeddings for a given image. The image can be provided as a URL or base64 string.

        Args:
            image (AzureSearchIndexDocument): The image to generate embeddings for.

        Returns:
            List[float]: The embedding vector for the given image.

        """
        if not image:
            logger.warning("No image data provided")
            return []

        url = f"data:image/png;base64,{image.content_as_base64_string}"
        image_obj = ImageEmbeddingInput(image=url)

        try:
            response = await self.infer_image_client.embed(
                input=[image_obj], input_type=EmbeddingInputType.TEXT
            )

            embeddings: List[float] = [
                embedding
                for item in response.data
                for embedding in item.embedding
            ]
            return embeddings

        except Exception as e:
            logger.error(f"Error during embedding generation: {str(e)}")
            raise RuntimeError("Failed to generate embeddings") from e

    async def embed_content_list(
        self, chunks: list[AzureSearchIndexDocument]
    ) -> Optional[list[AzureSearchIndexDocument]]:
        """Asynchronously generates embeddings for a list of AzureSearchIndexDocument objects.

        Args:
            chunks (list[AzureSearchIndexDocument]): A list of documents to generate embeddings for.

        Returns:
            Optional[list[AzureSearchIndexDocument]]: A list of documents with their embeddings, or None if the lengths do not match.

        """
        content_list = [
            chunk.generate_text_for_embedding() for chunk in chunks
        ]

        response = await self.infer_client.embed(input=content_list)
        embeddings = [item.embedding for item in response.data]

        if len(content_list) != len(embeddings):
            return None

        for i in range(len(chunks)):
            embedding_vector = embeddings[i]
            chunk = chunks[i]
            chunk[chunk.get_embedding_field_name()] = embedding_vector

        return chunks

    async def embed_text(self, query: str) -> List[float]:
        """Asynchronously generates embeddings for a query string.

        Args:
            query (str): The query string to generate embeddings for.

        Returns:
            List[float]: The embedding vector for the given query.

        """
        try:
            logger.info(
                "Starting to generate embedding for the provided query."
            )

            query_embedding = await self.infer_client.embed(input=[query])
            embeddings = [
                embedding
                for item in query_embedding.data
                for embedding in item.embedding
            ]

            logger.info("Completed embedding generation for the query.")
            return embeddings
        except Exception as e:
            logger.exception("Error in generating embedding", exc_info=e)
            raise RuntimeError(
                "Failed to generate embedding for the provided query"
            ) from e


async def async_embedding_generation(
    embed_client: InferenceModelsEmbeddingClient,
    data_object: List[AzureSearchIndexDocument],
) -> List[AzureSearchIndexDocument] | None:
    """Asynchronously generates embeddings for a list of text documents.

    Args:
    embed_client (CohereEmbeddingClient): The client for embedding generation.
        data_object (List[AzureSearchIndexDocument]): A list of text or document chunks to generate embeddings for.

    Returns:
        List[AzureSearchIndexDocument] or None: A list of documents with their embeddings, or None if embedding generation fails.

    """
    try:
        logger.info(f"Generating embeddings for {len(data_object)} documents.")
        text_embeddings = await embed_client.embed_content_list(
            chunks=data_object
        )
        logger.info("Completed embedding generation for all documents.")
        return text_embeddings
    except Exception as e:
        logger.error(
            f"Error during asynchronous embedding generation: {str(e)}"
        )
        raise RuntimeError(
            "Failed to generate embeddings asynchronously"
        ) from e


async def figures_embedding_generation(
    embed_client: InferenceModelsEmbeddingClient,
    image_chunks_to_embed: List[SearchIndexFileContentChunkDocument],
) -> List[SearchIndexFileSectionChunkDocument] | None:
    """Asynchronously generates embeddings for a list of image URLs.

    Args:
        embed_client (CohereEmbeddingClient): The client for embedding generation.
        image_urls (List[SearchIndexFileContentChunkDocument]): A list of image documents containing URLs for embedding generation.

    Returns:
        List[SearchIndexFileSectionChunkDocument] or None: A list of image documents with their embeddings, or None if embedding generation fails.

    """
    try:
        logger.info(
            f"Generating embeddings for {len(image_chunks_to_embed)} images."
        )
        image_embeddings = await asyncio.gather(
            *[
                embed_client.embed_images(image=image)
                for image in image_chunks_to_embed
            ]
        )

        if len(image_chunks_to_embed) != len(image_embeddings):
            return None

        img_list: List[SearchIndexFileSectionChunkDocument] = []
        for i, chunk in enumerate(image_chunks_to_embed):
            embedding_vector = image_embeddings[i]
            img_list.append(
                SearchIndexFileSectionChunkDocument.create_instance(
                    contentVector=embedding_vector,
                    uuid=chunk.uuid,
                    text=chunk.text,
                    filename=chunk.filename,
                    pagenumber=chunk.pagenumber,
                    content_coordinates=chunk.content_coordinates,
                    data_enrichment=chunk.data_enrichment,
                    section_hierarchy=chunk.section_hierarchy,
                    content_role=chunk.content_role,
                    is_image=chunk.is_image,
                    content_as_base64_string="",
                    other_pages=[],
                    other_pages_content_coordinates={},
                    subheaders_within_text=[],
                    image_url="",
                )
            )

        logger.info("Completed embedding generation for all images.")
        return img_list
    except Exception as e:
        logger.error(
            f"Error during asynchronous embedding generation: {str(e)}"
        )
        raise RuntimeError(
            "Failed to generate embeddings asynchronously"
        ) from e


async def async_get_embed_for_string(
    text: str, embed_client: InferenceModelsEmbeddingClient
) -> list[float]:
    """Asynchronously generates embeddings for a single text string.

    Args:
        text (str): The text for which embeddings will be generated.
        embed_client (CohereEmbeddingClient): The client for embedding generation.

    Returns:
        List[float]: The generated embedding vector for the given text.

    """
    try:
        text_embedding = await embed_client.embed_text(query=text)
        return text_embedding
    except Exception as e:
        logger.exception("Error in generating embedding", exc_info=e)
        raise RuntimeError(
            "Failed to generate embedding for the provided text"
        ) from e
