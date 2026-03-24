import asyncio
from time import perf_counter

from beartype.door import die_if_unbearable
from beartype.typing import List, Optional, Type, TypeVar

from clara_ai.api_utils.batching import (
    batch_by_item_count,
    batch_by_json_mb_and_item_count,
    batch_using_func,
)
from clara_ai.api_utils.logging.app_logging import (
    LoggerType,
)
from clara_ai.api_utils.logging.ray_log_handler import RayLogHandler
from clara_ai.api_utils.tokenizer_utils import (
    infer_token_counters,
    token_counters,
)
from clara_ai.azure.acs_embeddings import (
    AzureOpenAiApi,
    EmbeddingClient,
)
from clara_ai.azure.acs_index_manager import ACSIndexManager
from clara_ai.azure.generic_mixins.contains_acs_index import (
    ContainsACSIndex,
)
from clara_ai.azure.generic_mixins.creates_instance_for_doctype import (
    GenericCreatesInstanceForDocumentType,
)
from clara_ai.azure.generic_mixins.generic_with_content_summary_pair import (
    ACSGenericWithContentSummaryPair,
)
from clara_ai.azure.generic_mixins.manager_property import (
    HasManagerProperty,
)
from clara_ai.azure.inference_embeddings import (
    InferenceModelsEmbeddingClient,
    async_embedding_generation,
)
from clara_ai.datamodels.document_types.base_document import (
    AzureSearchIndexDocument,
)
from clara_ai.datamodels.document_types.chat_document import (
    SearchIndexFileSectionChunkDocument,
    SearchIndexFileSummaryChunkDocument,
)
from clara_ai.datamodels.pydantic.validate import validate_call_auditchat

logger, log_handler = RayLogHandler.get_handled_logger(fallback_name=__name__)

T = TypeVar("T", bound=AzureSearchIndexDocument)


class ACSVectorStore(
    HasManagerProperty[ACSIndexManager],
    ContainsACSIndex[T],
    GenericCreatesInstanceForDocumentType[T],
):
    def __init__(
        self,
        manager: ACSIndexManager,
        chunk_class: Type[T],
        index_name: str,
        endpoint: str,
        knowledge_assistant_mode: bool = False,
        *args,
        **kwargs,
    ):
        super().__init__(
            *args,
            manager=manager,
            chunk_class=chunk_class,
            index_name=index_name,
            endpoint=endpoint,
            knowledge_assistant_mode=knowledge_assistant_mode,
            **kwargs,
        )

    @property
    def index_name(self) -> str:
        return self._index_name

    @classmethod
    def for_document_type(
        cls,
        manager: ACSIndexManager,
        chunk_class: Type[T],
        index_name: str,
        knowledge_assistant_mode: bool = False,
    ) -> "ACSVectorStore[T]":
        return cls(
            manager=manager,
            chunk_class=chunk_class,
            index_name=index_name,
            knowledge_assistant_mode=knowledge_assistant_mode,
        )

    @validate_call_auditchat
    def delete_acs_index_documents(
        self, partition_key: str, file_ids: Optional[List[str]] = None
    ):
        filter_expression = f"partition_key eq '{partition_key}'"
        if file_ids:
            filter_expression += " and " + " or ".join(
                [f"file_id eq '{file_id}'" for file_id in file_ids]
            )
        results = self.io.search(
            search_text="", filter=filter_expression, select="uuid"
        )
        batches = list(batch_by_item_count(results, 1000))
        for batch_items in batches:
            self.io.delete_documents(batch_items)

    @validate_call_auditchat
    async def async_delete_acs_index_documents(self, filter: str) -> int:

        results = await self.aio.search(
            search_text="", filter=filter, select="uuid"
        )
        # Materialize all results into a list
        all_results = []
        async for doc in results:
            all_results.append(doc)
        batches = list(batch_by_item_count(all_results, 1000))
        for batch_items in batches:
            await self.aio.delete_documents(batch_items)
        return len(all_results)

    @validate_call_auditchat
    def delete_acs_vector_index(self, filename: str):
        filter_expression = f"filename eq '{filename}'"
        results = self.io.search(
            search_text="", filter=filter_expression, select="uuid"
        )
        batches = list(batch_by_item_count(results, 1000))
        for batch_items in batches:
            self.io.delete_documents(batch_items)

    @validate_call_auditchat
    async def async_generate_documents(
        self,
        extractedDataVector: list[AzureSearchIndexDocument],
        embeddings_client: EmbeddingClient | InferenceModelsEmbeddingClient,
        embedding_model: str,
        logger: LoggerType,
    ) -> list[AzureSearchIndexDocument]:
        """
        Converts the data to embeddings and uploads it to the ACS Index.
        """
        logger.info("Generating embeddings...")
        start_time = perf_counter()

        # Validate input
        die_if_unbearable(extractedDataVector, List[self.chunk_class])

        def get_token_count(chunk: AzureSearchIndexDocument) -> int:
            """Return the token count for the given chunk."""
            if isinstance(embeddings_client, InferenceModelsEmbeddingClient):
                if embedding_model not in infer_token_counters:
                    raise KeyError(
                        f"Model '{embedding_model}' not found in infer_token_counters."
                    )
                embedding_ctr = infer_token_counters[embedding_model]
            else:
                # Note: embedding_model is the deployment name, not the model name
                if embedding_model not in token_counters:
                    raise KeyError(
                        f"Model '{embedding_model}' not found in token_counters."
                    )
                embedding_ctr = token_counters[embedding_model]
            return embedding_ctr.count_tokens(
                chunk.generate_text_for_embedding()
            )

        # Create batches of documents based on token counts
        batches = batch_using_func(
            func=get_token_count,
            iterable=extractedDataVector,
            size=8191,
        )
        logger.info(
            "Time taken to generate document batches list: "
            f"{perf_counter() - start_time:.2f}s"
        )

        embedding_start_time = perf_counter()
        results: list[AzureSearchIndexDocument] = []

        # Process each batch, retrieve embeddings, handle errors consistently
        for batch in batches:
            try:
                # Depending on the client, call the appropriate async method
                if isinstance(
                    embeddings_client, InferenceModelsEmbeddingClient
                ):
                    result = await async_embedding_generation(
                        embeddings_client, batch
                    )
                else:
                    result = await embeddings_client.async_get_embeddings(
                        batch, embedding_model
                    )

                # Check result validity
                if result is None:
                    msg = (
                        "Generate documents dict failed during file upload, "
                        "returned None."
                    )
                    logger.error(msg)
                    raise RuntimeError(msg)

                # Some calls may return an Exception instead of raising it
                if isinstance(result, BaseException):
                    msg = (
                        "Generate documents dict failed during file upload, "
                        "an exception was returned."
                    )
                    logger.error(msg, exc_info=result)
                    # Re-raise the exception returned by the call
                    raise result

                # Otherwise, extend our results
                results.extend(result)

            except Exception as e:
                logger.error("Error fetching embeddings", exc_info=e)
                raise  # re-raise to preserve original traceback

        logger.info(
            f"Time taken to get embeddings: {perf_counter() - embedding_start_time:.2f}s"
        )
        return results

    @validate_call_auditchat
    async def async_get_embeddings(
        self,
        chunks: list[AzureSearchIndexDocument],
        embedding_model: str,
        embeddings_client: AzureOpenAiApi,
    ) -> Optional[list[AzureSearchIndexDocument]]:

        content_list = [
            chunk.generate_text_for_embedding() for chunk in chunks
        ]

        embeddings, usage_prompt_tokens = (
            await embeddings_client.async_generate_embeddings_with_retry(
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

    @validate_call_auditchat
    async def async_index_documents(
        self,
        documents: list[AzureSearchIndexDocument],
        batch_size_mb: float = 16.0,
        batch_count: int = 1000,
        custom_filter_fields: List[str] = None,
        vector_store_dimensions: int = 1536,
        # index_name: str = az_config.ACS_INDEX_NAME,
        # knowledge_assistant_mode: bool = False,
    ):
        # links regarding limits:
        # https://learn.microsoft.com/en-us/azure/search/search-limits-quotas-capacity
        # https://learn.microsoft.com/en-us/azure/search/search-how-to-large-index
        # https://learn.microsoft.com/en-us/azure/search/vector-search-index-size
        # Per batch: 16 MB, 1000 chunks
        logger.info("Indexing document to ACS...")
        # Checking if ACS Index Exists
        # if not await self.async_check_acs_index(index_name):
        #     await self.async_create_acs_index(index_name, knowledge_assistant_mode=knowledge_assistant_mode)
        # log.info(f"Time taken to check acs index: {perf_counter() - t1}s")

        # We actually want to update the index if it already exists but the configs
        # like semantic config might have changed.
        t1 = perf_counter()
        await self.manager.async_create_or_update_acs_index(
            index_name=self.index_name,
            chunk_schema=self.chunk_class,
            custom_filter_fields=custom_filter_fields,
            vector_dimension=vector_store_dimensions,
        )
        logger.info(
            f"Time taken to create/update acs index: {perf_counter() - t1}s"
        )
        t2 = perf_counter()
        cors = []
        batches = batch_by_json_mb_and_item_count(
            iterable=documents, data_size=batch_size_mb, item_count=batch_count
        )
        for batch in batches:
            batch_dicts = [item.dict() for item in batch]
            cors.append(self.aio.upload_documents(batch_dicts))

        results = await asyncio.gather(*cors, return_exceptions=True)
        # Check results for exceptions and log them
        for idx, result in enumerate(results):
            if isinstance(result, Exception):
                logger.exception(
                    f"Error in batch {idx}: {result}", exc_info=True
                )
            else:
                logger.info(f"Batch {idx} uploaded successfully")

        logger.info(f"Time taken to index embeddings: {perf_counter() - t2}s")


class SearchIndexFileContentSummaryPairVectorStore(
    ACSGenericWithContentSummaryPair[
        ACSVectorStore[SearchIndexFileSectionChunkDocument],
        ACSVectorStore[SearchIndexFileSummaryChunkDocument],
    ]
):
    @validate_call_auditchat
    def __init__(
        self,
        content: ACSVectorStore[SearchIndexFileSectionChunkDocument],
        summary: ACSVectorStore[SearchIndexFileSummaryChunkDocument],
    ):
        super().__init__(content=content, summary=summary)

    @classmethod
    def create_pair(
        cls,
        index_name: str,
        manager: ACSIndexManager,
        knowledge_assistant_mode: bool = False,
    ) -> "SearchIndexFileContentSummaryPairVectorStore":
        return cls._create_pair(
            manager=manager,
            index_name=index_name,
            class_generic_for_docs=ACSVectorStore,
            document_class_for_content=SearchIndexFileSectionChunkDocument,
            document_class_for_summary=SearchIndexFileSummaryChunkDocument,
            knowledge_assistant_mode=knowledge_assistant_mode,
        )
