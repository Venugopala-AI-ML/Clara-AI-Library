"""This module provides utilities for generating embeddings using the Azure OpenAI API, including both synchronous and asynchronous methods.

Important Classes:
- EmbeddingClient: Provides methods for generating embeddings for text and documents.

Important Methods:
- async_get_embeddings: Asynchronously generates embeddings for a list of AzureSearchIndexDocument objects.
- get_embeddings: Synchronously generates embeddings for a list of AzureSearchIndexDocument objects.
- get_embed_for_string: Generates embeddings for a single string.
- async_get_embed_for_string: Asynchronously generates embeddings for a single string.
- get_embed_for_strings: Generates embeddings for an iterable of strings.
- async_get_embed_for_strings: Asynchronously generates embeddings for an iterable of strings.

Example Usage:
    from rag_engine.embedding.core.embeddings import EmbeddingClient,embeddings_client

    embeddings_client = EmbeddingClient()

"""

from beartype.typing import Iterable, List, Optional

from clara_ai.api_utils.logging.ray_log_handler import RayLogHandler
from clara_ai.datamodels.document_types.base_document import (
    AzureSearchIndexDocument,
)
from clara_ai.openai.openai_utils import AzureOpenAiApi

__all__ = ["EmbeddingClient"]

logger, log_handler = RayLogHandler.get_handled_logger(fallback_name=__name__)


class EmbeddingClient:
    """Provides methods for generating embeddings using the Azure OpenAI API, including both synchronous and asynchronous methods."""

    def __init__(self, azure_openai_api_in: AzureOpenAiApi):
        """Initializes the EmbeddingClient class with an AzureOpenAiApi client instance."""
        self.openapi_client = azure_openai_api_in

    async def async_get_embeddings(
        self,
        chunks: list[AzureSearchIndexDocument],
        embedding_model: str,
    ) -> Optional[list[AzureSearchIndexDocument]]:
        """Generate embeddings for a list of AzureSearchIndexDocument objects Asynchronously.

        Args:
            chunks (list[AzureSearchIndexDocument]): A list of documents to generate embeddings for.
            embedding_model (str): The name of the embedding model to use.

        Returns:
            Optional[list[AzureSearchIndexDocument]]: A list of documents with their embeddings, or None if the lengths do not match.

        """
        content_list = [
            chunk.generate_text_for_embedding() for chunk in chunks
        ]

        embeddings, usage_prompt_tokens = (
            await self.openapi_client.async_generate_embeddings_with_retry(
                content_list, embedding_model, logger
            )
        )

        if len(content_list) != len(embeddings):
            return None

        for i in range(len(chunks)):
            embedding_vector = embeddings[i]
            chunk = chunks[i]
            chunk[chunk.get_embedding_field_name()] = embedding_vector

        return chunks

    def get_embeddings(
        self, chunks: list[AzureSearchIndexDocument], embedding_model: str
    ) -> Optional[list[AzureSearchIndexDocument]]:
        """Generate embeddings for a list of AzureSearchIndexDocument objects Synchronously.

        Args:
            chunks (list[AzureSearchIndexDocument]): A list of documents to generate embeddings for.

        Returns:
            Optional[list[AzureSearchIndexDocument]]: A list of documents with their embeddings, or None if the lengths do not match.

        """
        content_list = [
            chunk.generate_text_for_embedding() for chunk in chunks
        ]

        embeddings, usage_prompt_tokens = (
            self.openapi_client.generate_embeddings_with_retry(
                content_list, embedding_model
            )
        )

        if len(content_list) != len(embeddings):
            return None

        for i in range(len(chunks)):
            embedding_vector = embeddings[i]
            chunk = chunks[i]
            chunk[chunk.get_embedding_field_name()] = embedding_vector

        return chunks

    def get_embed_for_string(
        self, text: str, embedding_model: str
    ) -> List[float]:
        """Generate embeddings for a single string.

        Args:
            text (str): The text to generate embeddings for.
            embedding_model (str): The name of the embedding model to use.

        Returns:
            List[float]: The embedding vector for the given text.

        """
        try:
            logger.info("Starting the Query embedding")
            text_embedding = self.openapi_client.io.embeddings.create(
                input=text, model=embedding_model
            )
            logger.info("Finishing the Query embedding")
            return text_embedding
        except Exception as e:
            logger.exception("Error in generating embedding", exc_info=e)

    async def async_get_embed_for_string(
        self, text: str, embedding_model: str
    ) -> List[float]:
        """Generate embeddings for a single string Asynchronously.

        Args:
            text (str): The text to generate embeddings for.

        Returns:
            List[float]: The embedding vector for the given text.

        """
        try:
            logger.info("Starting the Query embedding")
            text_embedding = await self.openapi_client.aio.embeddings.create(
                input=text, model=embedding_model
            )
            embedding = text_embedding.data[0]
            vector = embedding.embedding
            logger.info("Finishing the Query embedding")
            return vector
        except Exception as e:
            logger.exception("Error in generating embedding", exc_info=e)

    def get_embed_for_strings(
        self, text: Iterable[str], embedding_model: str
    ) -> List[List[float]]:
        """Generate embeddings for an iterable of strings.

        Args:
            text (Iterable[str]): An iterable of strings to generate embeddings for.

        Returns:
            List[List[float]]: A list of embedding vectors for the given strings.

        """
        try:
            logger.info("Starting the Query embedding")
            text_embedding = self.openapi_client.io.embeddings.create(
                input=text, model=embedding_model
            )
            logger.info("Finishing the Query embedding")
            return text_embedding
        except Exception as e:
            logger.exception("Error in generating embedding", exc_info=e)

    async def async_get_embed_for_strings(
        self, text: Iterable[str], embedding_model: str
    ) -> List[List[float]]:
        """Generate embeddings for an iterable of strings Asynchronously.

        Args:
            text (Iterable[str]): An iterable of strings to generate embeddings for.

        Returns:
            List[List[float]]: A list of embedding vectors for the given strings.

        """
        try:
            logger.info("Starting the Query embedding")
            text_embedding = await self.openapi_client.aio.embeddings.create(
                input=text, model=embedding_model
            )
            logger.info("Finishing the Query embedding")
            return text_embedding
        except Exception as e:
            logger.exception("Error in generating embedding", exc_info=e)
