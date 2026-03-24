import asyncio

from beartype.typing import Any, Dict, List, Optional, Type, TypeVar, Union

from azure.search.documents.models import VectorizedQuery
from clara_ai.api_utils.logging.ray_log_handler import RayLogHandler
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


class ACSRetriever(
    HasManagerProperty[ACSIndexManager],
    GenericCreatesInstanceForDocumentType[T],
    ContainsACSIndex[T],
):
    """A retriever class for searching and retrieving document chunks from an Azure Cognitive Search (ACS) index.

    `ACSRetriever` integrates with ACS to perform searches based on text queries and vector embeddings.
    It manages the retrieval process, applying filters and handling document chunking.

    Inherits from:
        - `HasManagerProperty[ACSIndexManager]`: Provides a property for managing the ACS index manager.
        - `GenericCreatesInstanceForDocumentType[T]`: Enables creation of retrievers for specific document types.
        - `ContainsACSIndex[T]`: Manages interactions with the ACS index.

    Args:
        manager (ACSIndexManager): The search index manager responsible for handling indexing operations.
        chunk_class (Type[T]): The class type representing document chunks to be retrieved.
        index_name (str): The name of the ACS search index where documents are stored.
        knowledge_assistant_mode (bool, optional): Flag indicating whether the retriever should operate in
                                                   knowledge assistant mode. Defaults to False.
        *args: Additional positional arguments passed to parent classes.
        **kwargs: Additional keyword arguments passed to parent classes.

    Attributes:
        _index_name (str): Stores the name of the search index.
        _knowledge_assistant_mode (bool): Determines whether the retriever applies assistant-specific configurations.

    Example:
        ```python
        retriever = ACSRetriever(
            manager=acs_manager,
            chunk_class=MyChunkClass,
            index_name="my_index",
            knowledge_assistant_mode=True
        )
        ```

    Notes:
        - This class encapsulates the logic for retrieving document chunks from ACS.
        - It supports both standard and knowledge assistant modes.

    """

    def __init__(
        self,
        manager: ACSIndexManager,
        chunk_class: Type[T],
        index_name: str,
        endpoint: str,
        knowledge_assistant_mode: bool = False,
        custom_filter_fields: Optional[list[str]] = None,
        *args: tuple[Any, ...],
        **kwargs: dict[str, Any],
    ) -> None:
        """Initialize an instance of the ACSRetriever class.

        This constructor sets up the retriever with the necessary
        configurations, including the search index manager, chunk processing
        class, and optional knowledge assistant mode.

        Args:
            manager (ACSIndexManager): The search index manager responsible for
                handling indexing operations.
            chunk_class (Type[T]): The class type representing the document
                chunks to be retrieved.
            custom_filter_fields (list[str]): The list of custom filter fields
                the index has in addition to those defined in chunk_class.
            index_name (str): The name of the search index where document data
                is stored.
            knowledge_assistant_mode (bool, optional): A flag indicating
                whether the retriever should operate in knowledge assistant
                mode.
                Defaults to False.
            endpoint (str): The endpoint of the Azure Cognitive Search service.
            *args: Additional positional arguments passed to the parent class.
            **kwargs: Additional keyword arguments passed to the parent class.

        Notes:
            - Calls the parent class initializer with the provided arguments.
            - The `knowledge_assistant_mode` flag determines whether assistant-specific configurations
            should be applied.

        """
        super().__init__(
            *args,
            manager=manager,
            chunk_class=chunk_class,
            index_name=index_name,
            endpoint=endpoint,
            knowledge_assistant_mode=knowledge_assistant_mode,
            custom_filter_fields=custom_filter_fields,
            **kwargs,
        )

    @property
    def index_name(self) -> str:
        """Gets the name of the search index.

        This property returns the name of the search index associated with the retriever.

        Returns:
            str: The name of the search index.

        """
        return self._index_name

    @classmethod
    def for_document_type(
        cls,
        manager: Optional[ACSIndexManager],
        chunk_class: Type[T],
        index_name: str,
        knowledge_assistant_mode: bool = False,
    ) -> "ACSRetriever[T]":
        """Create an instance of `ACSRetriever` for a specific document type.

        This class method acts as a factory method to initialize an `ACSRetriever` instance with
        the given parameters. It helps in setting up the retriever for a specific document type
        while ensuring the necessary configurations are applied.

        Args:
            manager (Optional[ACSIndexManager]): The ACS index manager responsible for handling search indexing.
                                                Can be None if no manager is required.
            chunk_class (Type[T]): The class type representing the document chunks to be retrieved.
            index_name (str): The name of the search index where the document data is stored.
            knowledge_assistant_mode (bool, optional): A flag indicating whether the retriever
                                                    should operate in knowledge assistant mode.
                                                    Defaults to False.

        Returns:
            ACSRetriever[T]: An instance of `ACSRetriever` configured with the given parameters.

        Example:
            ```python
            retriever = ACSRetriever.for_document_type(
                manager=acs_manager,
                chunk_class=MyChunkClass,
                index_name="my_index",
                knowledge_assistant_mode=True
            )
            ```

        Notes:
            - This method simplifies the instantiation of `ACSRetriever` by encapsulating its
            initialization logic.
            - The `knowledge_assistant_mode` flag determines whether additional configurations
            specific to assistant functionality are applied.

        """
        return cls(
            manager=manager,
            chunk_class=chunk_class,
            index_name=index_name,
            knowledge_assistant_mode=knowledge_assistant_mode,
        )

    @validate_call_auditchat
    def file_search_acs(
        self, partition_key: str, prompt: str, embedding: list[float]
    ) -> list[dict]:
        """Search for a specific phrase within a file using its embedding and the associated conversation ID.

        This function performs a semantic search using Azure Cognitive Search (ACS). It leverages vector embeddings
        and textual search to retrieve relevant file sections associated with the given conversation ID.

        Args:
            partition_key (str): The unique identifier for the conversation.
            prompt (str): The search query or phrase to be searched within the file.
            embedding (list[float]): The vector embedding representation of the search query.

        Returns:
            list[dict]: A list of dictionaries containing the matched file sections. Each dictionary represents
                        a file section with relevant metadata and extracted text.

        Search Process:
            1. Constructs a filter expression using the provided conversation ID.
            2. Determines the appropriate semantic configuration based on the assistant mode.
            3. Executes a search query with:
                - Text-based search (prompt)
                - Vector search (embedding)
                - Semantic search configurations
            4. Extracts relevant answers from search results.
            5. Filters results based on confidence scores (>50%).
            6. Returns up to 5 relevant file sections, prioritizing higher scores.

        Notes:
            - If no high-confidence answers are found, it returns the top 5 sections sorted by score.
            - Uses extractive answer retrieval and captioning for better response relevance.
            - The `SearchIndexFileSectionChunkDocument` class processes and formats the search results.

        """
        logger.info("Inside ACS File Search")
        self.vector_query.vector = embedding
        # TODO: This filter should probably be handled either within chunk class or as an input to the search
        filter_expression = f"partition_key eq '{partition_key}'"
        if self._knowledge_assistant_mode:
            semantic_config_name = (
                self.chunk_class.get_assistant_semantic_config_name()
            )
        else:
            semantic_config_name = self.chunk_class.get_semantic_config_name()
        results = self.io.search(
            search_text=prompt,
            vector_queries=[self.vector_query],
            filter=filter_expression,
            query_answer="extractive",
            query_type="semantic",
            semantic_configuration_name=semantic_config_name,
            query_answer_count=5,
            query_caption_highlight_enabled=True,
            query_caption="extractive",
        )
        searchdata = []
        semantic_answers = results.get_answers()
        keys = {}
        if len(semantic_answers) > 0:
            for answer in semantic_answers:
                # the values which are having answer.score more than 50% is considered rest are ignored
                if answer.score > 0.5:
                    keys[answer.key] = {
                        "score": answer.score,
                        "text": answer.text,
                    }

            for _, r in enumerate(results):
                if r["uuid"] in keys.keys():
                    chunk = SearchIndexFileSectionChunkDocument(**r)
                    searchdata.append(
                        chunk.emit_dict_for_user_file_upload_acs_search(
                            keys=keys
                        )
                    )
                if len(searchdata) == 5:
                    break
        else:
            for _, r in enumerate(results):
                chunk = SearchIndexFileSectionChunkDocument(**r)
                searchdata.append(
                    chunk.emit_dict_for_user_file_upload_acs_search()
                )
            sorted_search_data = sorted(
                searchdata, key=lambda item: item["score"], reverse=True
            )
            searchdata = sorted_search_data[:5]
            for item in searchdata:
                del item["score"]
        return searchdata

    @staticmethod
    def _combine_filters(
        partition_key: Optional[str] = None,
        include_filenames: Optional[list[str]] = None,
        exclude_filenames: Optional[list[str]] = None,
    ) -> Optional[str]:
        """Combine multiple filter conditions into a single query filter string.

        This method constructs a filter expression to be used in search queries. It allows filtering
        based on conversation ID, inclusion of specific filenames, and exclusion of specific filenames.

        Args:
            partition_key (Optional[str]): The unique identifier for the conversation. If provided,
                                            the filter includes only results associated with this ID.
            include_filenames (Optional[list[str]]): A list of filenames to explicitly include in the
                                                    search results. If provided, the filter ensures
                                                    only these filenames are considered.
            exclude_filenames (Optional[list[str]]): A list of filenames to explicitly exclude from
                                                    the search results. If provided, the filter
                                                    ensures these filenames are omitted.

        Returns:
            Optional[str]: A combined filter string that can be used in a search query. Returns None
                        if no filters are applied.

        Filter Logic:
            - If `partition_key` is provided, it adds a filter to match the conversation ID.
            - If `include_filenames` is provided, it constructs an OR condition to match any of
            the given filenames.
            - If `exclude_filenames` is provided, it constructs an AND condition to exclude
            the specified filenames.
            - The filters are combined using logical AND operations to ensure proper filtering.

        Example:
            ```python
            _combine_filters(
                partition_key="123",
                include_filenames=["file1.txt", "file2.txt"],
                exclude_filenames=["file3.txt"]
            )
            ```
            Output:
            ```
            "(partition_key eq '123') and (filename eq 'file1.txt' or filename eq 'file2.txt') and (filename ne 'file3.txt')"
            ```

        Notes:
            - If no filters are applied, the function returns None.
            - If only one type of filter is provided, it returns that filter alone.
            - The function ensures that the filters are properly formatted for query execution.

        """
        filters = []
        if partition_key is not None:
            conv_id_filter = f"(partition_key eq '{partition_key}')"
            filters.append(conv_id_filter)
        else:
            conv_id_filter = None

        if include_filenames is not None and len(include_filenames) > 0:
            tmp = " or ".join(
                [f"filename eq '{filename}'" for filename in include_filenames]
            )
            include_filenames_filter = f"({tmp})"
            filters.append(include_filenames_filter)
        else:
            include_filenames_filter = None

        if exclude_filenames is not None and len(exclude_filenames) > 0:
            tmp = " and ".join(
                [f"filename ne '{filename}'" for filename in exclude_filenames]
            )
            exclude_filenames_filter = f"({tmp})"
            filters.append(exclude_filenames_filter)
        else:
            exclude_filenames_filter = None
        if len(filters) > 0:
            combined_filter = " and ".join(filters)
        else:
            combined_filter = None
        return combined_filter

    def _sanitize_search_result_fields(
        self, result: dict[str, Union[str, list[float], float]]
    ) -> dict[str, Union[str, list[float], float]]:
        """Sanitize the search result fields by removing any invalid or empty values.

        This method sanitizes the search result fields by removing any invalid or empty values.
        It ensures that the search results are clean and ready for further processing.

        Args:
            result (dict[str, Union[str, list[float], float]]): The search result dictionary to be sanitized.

        Returns:
            dict[str, Union[str, list[float], float]]: The sanitized search result dictionary.

        """
        cls = self._chunk_class
        clean_data = {}
        field_names = set(cls.field_names())
        if self.custom_filter_fields:
            field_names.update(self.custom_filter_fields)
        key: str
        for key in result.keys():
            if key in field_names or key.startswith("@search."):
                clean_data[key] = result[key]
        return clean_data

    async def async_semantic_search(
        self,
        query_text: str,
        vectorized_query: List[float],
        top_k: int = 5,
        min_semantic_score: float = 1.25,
        filter: Optional[str] = None,
        tools_progress_container: Optional[Dict[str, int]] = None,
        tool_name: Optional[str] = None,
    ) -> list[AzureSearchIndexDocument]:
        """Perform an asynchronous semantic search using Azure Cognitive Search.

        This function executes a semantic search query, incorporating vector embeddings
        and textual search, to retrieve the most relevant indexed documents.

        Args:
            query_text (str): The search query text used to find relevant documents.
            top_k (int, optional): The number of top search results to return. Defaults to 5.
            partition_keys (Optional[List[str]], optional): An optional list of partition keys used to filter the index before searching.
            include_filenames (Optional[list[str]], optional): A list of filenames to explicitly include in the search.
            exclude_filenames (Optional[list[str]], optional): A list of filenames to explicitly exclude from the search.
            tools_progress_container (Optional[Dict[str, int]], optional): A dictionary to track progress updates for tools.
            tool_name (Optional[str], optional): The name of the tool for tracking progress.

        Returns:
            list[AzureSearchIndexDocument]: A list of validated search result documents.

        Search Process:
            1. Generates an embedding for the `query_text` using Azure OpenAI's embedding model.
            2. Constructs a vector-based query for searching the index.
            3. Applies optional filtering based on `partition_key`, `include_filenames`, and `exclude_filenames`.
            4. Determines the appropriate semantic configuration based on the assistant mode.
            5. Executes an asynchronous search query using the ACS index.
            6. Iterates through the search results and filters documents based on a minimum score threshold.
            7. Returns a list of validated documents.

        Example:
            ```python
            documents = await retriever.async_semantic_search(
                query_text="machine learning basics",
                top_k=3,
                partition_key="12345",
                include_filenames=["doc1.pdf", "doc2.pdf"],
                exclude_filenames=["outdated_doc.pdf"]
            )
            ```

        Notes:
            - Uses vector search with `k_nearest_neighbors=50` on `contentVector`.
            - Applies a filtering mechanism to refine the search results.
            - The progress container updates tool execution progress at multiple stages.
            - Only results with a `@search.reranker_score` above the configured threshold (`RAG_SEARCH_MIN_SCORE`) are returned.

        """
        if tools_progress_container is not None:
            tools_progress_container[tool_name] = 20
        vector_query = VectorizedQuery(
            vector=vectorized_query,
            k_nearest_neighbors=50,
            fields="content_vector",
        )
        if tools_progress_container is not None:
            tools_progress_container[tool_name] = 30
        if self.knowledge_assistant_mode:
            sem_conf_name = (
                self.chunk_class.get_assistant_semantic_config_name()
            )
        else:
            sem_conf_name = self.chunk_class.get_semantic_config_name()
        search_results = await self.aio.search(
            search_text=query_text,
            top=top_k,
            vector_queries=[vector_query],
            query_type="semantic",
            semantic_configuration_name=sem_conf_name,
            filter=filter,
        )
        if tools_progress_container is not None:
            tools_progress_container[tool_name] = 60
        documents = []
        async for r in search_results:
            clean_r = self._sanitize_search_result_fields(r)
            # If the query text is empty, then return the document as is
            if self.custom_filter_fields is not None:
                model_data = {}
                filter_field_data = {}
                for key, value in clean_r.items():
                    if key in self.custom_filter_fields:
                        filter_field_data[key] = value
                    else:
                        model_data[key] = value
                model_data["custom_filter_fields"] = filter_field_data
            else:
                model_data = clean_r
            if query_text == "":
                documents.append(self.chunk_class.model_validate(model_data))
            elif r["@search.reranker_score"] > min_semantic_score:
                documents.append(self.chunk_class.model_validate(model_data))
        if tools_progress_container is not None:
            tools_progress_container[tool_name] = 90

        # if embedding of images has been done directly, then return the image blob url for every content that is of image type
        # if to_embed_images:
        #     for doc in documents:
        #         if (
        #             doc.content_role is not None
        #             and (doc.content_role).lower() == get_figure()
        #             and doc.is_image
        #         ):
        #             image_blob_name = (
        #                 doc.partition_key
        #                 + "/"
        #                 + doc.filename
        #                 + "/"
        #                 + str(doc.uuid)
        #                 + ".png"
        #             )
        #             # doc[get_image_blob_url()] = (
        #             #     f"{await get_blob_url(blob_config, image_blob_name)}"
        #             # )
        #             doc[get_image_blob_url()] = (
        #                 f"/{blob_config.image_blob_container}/{str(image_blob_name)}"
        #             )

        return documents

    def semantic_search(
        self,
        query_text: str,
        vectorized_query: List[float],
        embedding_model: str,
        top_k: int = 5,
        min_semantic_score: float = 1.25,
        partition_key: Optional[str] = None,
        include_filenames: Optional[list[str]] = None,
        exclude_filenames: Optional[list[str]] = None,
        tools_progress_container: Optional[Dict[str, int]] = None,
        tool_name: Optional[str] = None,
    ) -> list[AzureSearchIndexDocument]:
        """Perform a semantic search using Azure Cognitive Search.

        This function executes a search query, leveraging vector embeddings and textual search
        to retrieve the most relevant indexed documents.

        Args:
            query_text (str): The search query text used to find relevant documents.
            top_k (int, optional): The number of top search results to return. Defaults to 5.
            partition_key (Optional[str], optional): An optional conversation ID used to filter results.
            include_filenames (Optional[list[str]], optional): A list of filenames to explicitly include in the search.
            exclude_filenames (Optional[list[str]], optional): A list of filenames to explicitly exclude from the search.
            tools_progress_container (Optional[Dict[str, int]], optional): A dictionary to track progress updates for tools.
            tool_name (Optional[str], optional): The name of the tool for tracking progress.

        Returns:
            list[AzureSearchIndexDocument]: A list of validated search result documents.

        Search Process:
            1. Generates an embedding for the `query_text` using Azure OpenAI's embedding model.
            2. Constructs a vector-based query for searching the index.
            3. Applies optional filtering based on `partition_key`, `include_filenames`, and `exclude_filenames`.
            4. Determines the appropriate semantic configuration based on the assistant mode.
            5. Executes a search query using the ACS index.
            6. Iterates through the search results and filters documents based on a minimum score threshold.
            7. Returns a list of validated documents.

        Example:
            ```python
            documents = retriever.semantic_search(
                query_text="machine learning basics",
                top_k=3,
                partition_key="12345",
                include_filenames=["doc1.pdf", "doc2.pdf"],
                exclude_filenames=["outdated_doc.pdf"]
            )
            ```

        Notes:
            - Uses vector search with `k_nearest_neighbors=50` on `contentVector`.
            - Applies a filtering mechanism to refine search results.
            - The progress container updates tool execution progress at multiple stages.
            - Only results with a `@search.reranker_score` above the configured threshold (`RAG_SEARCH_MIN_SCORE`) are returned.

        """
        if tools_progress_container is not None:
            tools_progress_container[tool_name] = 20
        vector_query = VectorizedQuery(
            vector=vectorized_query,
            k_nearest_neighbors=50,
            fields="contentVector",
        )
        combined_filter = self._combine_filters(
            partition_key=partition_key,
            include_filenames=include_filenames,
            exclude_filenames=exclude_filenames,
        )
        if tools_progress_container is not None:
            tools_progress_container[tool_name] = 30
        if self._knowledge_assistant_mode:
            sem_conf_name = (
                self.chunk_class.get_assistant_semantic_config_name()
            )
        else:
            sem_conf_name = self.chunk_class.get_semantic_config_name()
        search_results = self.io.search(
            search_text=query_text,
            top=top_k,
            vector_queries=[vector_query],
            query_type="semantic",
            semantic_configuration_name=sem_conf_name,
            filter=combined_filter,
        )
        if tools_progress_container is not None:
            tools_progress_container[tool_name] = 60
        documents = []
        for r in search_results:
            clean_r = self._sanitize_search_result_fields(r)
            if clean_r["@search.reranker_score"] > min_semantic_score:
                if self.custom_filter_fields is not None:
                    model_data = {}
                    filter_field_data = {}
                    for key, value in clean_r.items():
                        if key in self.custom_filter_fields:
                            filter_field_data[key] = value
                        else:
                            model_data[key] = value
                    model_data["custom_filter_fields"] = filter_field_data
                else:
                    model_data = clean_r
                documents.append(self.chunk_class.model_validate(model_data))
        if tools_progress_container is not None:
            tools_progress_container[tool_name] = 90
        return documents


class SearchIndexFileContentSummaryIndexPairRetriever(
    ACSGenericWithContentSummaryPair[
        ACSRetriever[SearchIndexFileSectionChunkDocument],
        ACSRetriever[SearchIndexFileSummaryChunkDocument],
    ]
):
    """A retriever that handles both content and summary chunk retrieval from an Azure Cognitive Search index.

    This class facilitates retrieving paired content and summary document chunks, allowing for efficient
    document search and summarization workflows.

    Inherits from:
        - `ACSGenericWithContentSummaryPair`: A generic class supporting retrieval of both content and summary chunks.

    Args:
        content (ACSRetriever[SearchIndexFileSectionChunkDocument]): The retriever for file content chunks.
        summary (ACSRetriever[SearchIndexFileSummaryChunkDocument]): The retriever for file summary chunks.

    Attributes:
        content (ACSRetriever[SearchIndexFileSectionChunkDocument]): Stores the retriever for content chunks.
        summary (ACSRetriever[SearchIndexFileSummaryChunkDocument]): Stores the retriever for summary chunks.

    Example:
        ```python
        retriever = SearchIndexFileContentSummaryIndexPairRetriever(
            content=content_retriever,
            summary=summary_retriever
        )
        ```

    Notes:
        - This class is useful when both detailed content and high-level summaries need to be retrieved together.
        - The retriever operates on a paired structure to allow easy access to both chunk types.

    """

    @validate_call_auditchat
    def __init__(
        self,
        content: ACSRetriever[SearchIndexFileSectionChunkDocument],
        summary: ACSRetriever[SearchIndexFileSummaryChunkDocument],
    ):
        """Initialize the retriever with paired content and summary retrievers.

        Args:
            content (ACSRetriever[SearchIndexFileSectionChunkDocument]): The retriever for file content chunks.
            summary (ACSRetriever[SearchIndexFileSummaryChunkDocument]): The retriever for file summary chunks.

        """
        super().__init__(content=content, summary=summary)

    @classmethod
    def create_pair(
        cls, index_name: str, manager: ACSIndexManager
    ) -> "SearchIndexFileContentSummaryIndexPairRetriever":
        """Create a retriever instance with paired content and summary document retrievers.

        Args:
            index_name (str): The name of the search index to use.
            manager (ACSIndexManager): The manager responsible for handling the index.

        Returns:
            SearchIndexFileContentSummaryIndexPairRetriever: An instance with paired content and summary retrievers.

        Example:
            ```python
            retriever = SearchIndexFileContentSummaryIndexPairRetriever.create_pair(
                index_name="documents_index",
                manager=acs_manager
            )
            ```

        """
        return cls._create_pair(
            manager=manager,
            index_name=index_name,
            class_generic_for_docs=ACSRetriever,
            document_class_for_content=SearchIndexFileSectionChunkDocument,
            document_class_for_summary=SearchIndexFileSummaryChunkDocument,
        )

    @validate_call_auditchat
    def document_optimized_search(
        self,
        search_text: str,
        embedding_model: str,
        top_k_docs: int = 5,
        top_k_content: int = 15,
        partition_key: Optional[str] = None,
    ) -> list[SearchIndexFileSectionChunkDocument]:
        """Perform an optimized document search.

        Done by first retrieving top document summaries
        and then searching within those documents' content.

        This function improves retrieval efficiency by:
        1. Searching document summaries to identify the most relevant documents.
        2. Searching within the identified documents for the most relevant content chunks.
        3. Performing an additional search excluding the top-ranked documents to capture
        other relevant information.

        Args:
            search_text (str): The query text for the search.
            top_k_docs (int, optional): Number of top document summaries to retrieve. Defaults to 5.
            top_k_content (int, optional): Number of top content chunks to retrieve per document. Defaults to 15.
            partition_key (Optional[str], optional): An optional conversation ID for filtering search results.

        Returns:
            list[SearchIndexFileSectionChunkDocument]: A list of the most relevant content chunks retrieved
            from the top-ranked documents.

        Search Process:
            1. Performs a semantic search on document summaries to get the top `top_k_docs` relevant documents.
            2. For each retrieved document, performs a semantic search on its content to get `top_k_content` chunks.
            3. Conducts an additional content search excluding the top `top_k_docs` to retrieve other potential matches.
            4. Aggregates and returns the most relevant content chunks.

        Example:
            ```python
            content_chunks = retriever.document_optimized_search(
                search_text="machine learning models",
                top_k_docs=3,
                top_k_content=10,
                partition_key="12345"
            )
            ```

        Notes:
            - The function prioritizes content from the top-ranked document summaries.
            - An additional search is conducted to ensure that potentially relevant content
            from other documents is not overlooked.
            - Future enhancements may incorporate document relationship fields to improve retrieval results.

        """
        # search the doc summaries and get top k documents
        summary_docs: list[SearchIndexFileSummaryChunkDocument] = (
            self.summary.semantic_search(
                query_text=search_text,
                embedding_model=embedding_model,
                top_k=top_k_docs,
                partition_key=partition_key,
            )
        )
        content_docs: dict[
            Optional[str], list[SearchIndexFileSectionChunkDocument]
        ] = dict()
        exclude_filenames = []
        # for each doc in top k, do a search on document content chunks, filtering for that file
        for summary_doc in summary_docs:
            docs_for_file = self.content.semantic_search(
                query_text=search_text,
                embedding_model=embedding_model,
                top_k=top_k_content,
                partition_key=partition_key,
                include_filenames=[summary_doc.filename],
            )
            exclude_filenames.append(summary_doc.filename)
            content_docs[summary_doc.filename] = docs_for_file
        # do one extra search, excluding the top k documents
        docs_for_other_files = self.content.semantic_search(
            query_text=search_text,
            embedding_model=embedding_model,
            top_k=top_k_content,
            partition_key=partition_key,
            exclude_filenames=exclude_filenames,
        )
        content_docs[None] = docs_for_other_files
        # TODO: when document relationships become available, use the relationship fields to expand retrieval.
        # return documents
        # raise NotImplementedError("This function is not yet implemented")
        result = []
        for _, value in content_docs.items():
            result.extend(value)
        return result

    @validate_call_auditchat
    async def async_document_optimized_search(
        self,
        search_text: str,
        embedding_model: str,
        top_k_docs: int = 5,
        top_k_content: int = 5,
        partition_key: Optional[str] = None,
    ) -> list[SearchIndexFileSectionChunkDocument]:
        """Asynchronously perform an optimized document search.

        Done by retrieving top document summaries
        and then searching within those documents' content.

        This function enhances retrieval efficiency by:
        1. Asynchronously searching document summaries to identify the most relevant documents.
        2. Asynchronously searching within the identified documents for the most relevant content chunks.
        3. Performing an additional search excluding the top-ranked documents to capture other relevant information.

        Args:
            search_text (str): The query text for the search.
            top_k_docs (int, optional): Number of top document summaries to retrieve. Defaults to 5.
            top_k_content (int, optional): Number of top content chunks to retrieve per document. Defaults to 5.
            partition_key (Optional[str], optional): An optional conversation ID for filtering search results.

        Returns:
            list[SearchIndexFileSectionChunkDocument]: A list of the most relevant content chunks retrieved
            from the top-ranked documents.

        Search Process:
            1. Asynchronously performs a semantic search on document summaries to get the top `top_k_docs` relevant documents.
            2. For each retrieved document, asynchronously searches its content to get `top_k_content` chunks.
            3. Conducts an additional content search excluding the top `top_k_docs` to retrieve other potential matches.
            4. Aggregates and returns the most relevant content chunks.

        Example:
            ```python
            content_chunks = await retriever.async_document_optimized_search(
                search_text="deep learning techniques",
                top_k_docs=3,
                top_k_content=10,
                partition_key="67890"
            )
            ```

        Notes:
            - This function is fully asynchronous, making it more efficient for handling multiple search operations concurrently.
            - The function prioritizes content from the top-ranked document summaries.
            - An additional search is conducted to ensure that potentially relevant content
            from other documents is not overlooked.
            - Future enhancements may incorporate document relationship fields to improve retrieval results.

        """
        # search the doc summaries and get top k documents
        summary_docs = await self.summary.async_semantic_search(
            query_text=search_text,
            embedding_model=embedding_model,
            top_k=top_k_docs,
            partition_key=partition_key,
        )
        content_docs = dict()
        exclude_filenames = []
        # for each doc in top k, do a search on document content chunks, filtering for that file
        for summary_doc in summary_docs:
            docs_for_file = self.content.async_semantic_search(
                query_text=search_text,
                embedding_model=embedding_model,
                top_k=top_k_content,
                partition_key=partition_key,
                include_filenames=[summary_doc.filename],
            )
            exclude_filenames.append(summary_doc.filename)
            content_docs[summary_doc.filename] = docs_for_file
        # do one extra search, excluding the top k documents
        docs_for_other_files = self.content.async_semantic_search(
            query_text=search_text,
            embedding_model=embedding_model,
            top_k=top_k_content,
            partition_key=partition_key,
            exclude_filenames=exclude_filenames,
        )
        content_docs[None] = docs_for_other_files
        # TODO: when document relationships become available, use the relationship fields to expand retrieval.
        # return documents
        # raise NotImplementedError("This function is not yet implemented")
        result = []
        for _, value in content_docs.items():
            result.extend(value)
        return await asyncio.gather(*result)
