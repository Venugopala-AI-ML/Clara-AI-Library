import json

from azure.search.documents.aio import SearchClient
from azure.search.documents.models import VectorizedQuery
from beartype.typing import Any, Dict, List, Optional

from clara_ai.api_utils.logging.ray_log_handler import RayLogHandler
from clara_ai.openai.openai_utils import AzureOpenAiApi
from rag_app.rag_engine.query_transform.base import (
    BaseQueryEngine,
    QueryBundle,
    QueryResponse,
)
from rag_app.rag_engine.query_transform.custom_exceptions import (
    AzureSearchQueryEngineException,
    OpenAIException,
)

logger, log_handler = RayLogHandler.get_handled_logger(fallback_name=__name__)


class AzureSearchQueryEngine(BaseQueryEngine):
    """Query engine for Azure Search with OpenAI completion.

    Args:
        search_client (SearchClient): The Azure Search client.
        openai_client (AzureOpenAiApi): The OpenAI client.
        embedding_model_id (str): The ID of the embedding model.
        openai_model_id (Optional[str]): The ID of the OpenAI model. Defaults to "GPT-4o".
        completion_prompt_template (str): The template for the completion prompt.
        rag_search_max_results (int): The maximum number of search results to retrieve.
        rag_search_min_score (float): The minimum score for search results to be considered relevant.
        search_kwargs (Optional[Dict[str, Any]]): Additional keyword arguments for search. Defaults to None.
        completion_kwargs (Optional[Dict[str, Any]]): Additional keyword arguments for completion. Defaults to None.
        is_file_search (bool): Indicates if it's a file search. Defaults to False.
        partition_key (str): The conversation ID. Defaults to "None".
        list_of_file_uploaded (List[str]): The list of uploaded file names. Defaults to an empty list.
        callback_manager (Optional[Any]): The callback manager. Defaults to None.

    Raises:
        None.

    Returns:
        None.

    """

    def __init__(
        self,
        search_client: SearchClient,
        openai_client: AzureOpenAiApi,
        embedding_model_id: str,
        openai_model_id: Optional[str],
        completion_prompt_template: str,
        rag_search_max_results: int,
        rag_search_min_score: float,
        search_kwargs: Optional[Dict[str, Any]] = None,
        completion_kwargs: Optional[Dict[str, Any]] = None,
        is_file_search: bool = False,
        partition_key: str = "None",
        list_of_file_uploaded: List[str] = [],
        callback_manager: Optional[Any] = None,
    ):
        super().__init__(callback_manager)
        self.search_client = search_client
        self.openai_client = openai_client
        self.embed_model_id = embedding_model_id
        self.openai_model_id = openai_model_id or "GPT-4o"
        self.completion_prompt_template = completion_prompt_template
        self.rag_search_max_results = rag_search_max_results
        self.rag_search_min_score = rag_search_min_score
        self.search_kwargs = search_kwargs or {}
        self.completion_kwargs = completion_kwargs or {}
        self.is_file_search = is_file_search
        self.partition_key = partition_key
        self.list_of_file_uploaded = list_of_file_uploaded

    async def query(
        self,
        query_bundle: QueryBundle,
    ) -> QueryResponse:
        """Executes a query using Azure Search and OpenAI completion.

        Args:
            query_bundle (QueryBundle): The query bundle containing the query string.

        Raises:
            Exception: If there is an error during the query execution.

        Returns:
            QueryResponse: The response containing the query result and relevant source nodes.

        """
        logger.info(f"Starting query execution for: {query_bundle.query_str}")
        try:
            filter_condition = f"partition_key eq '{self.partition_key}'"

            if self.is_file_search and self.list_of_file_uploaded:
                file_filters = [
                    f"filename eq '{name}'"
                    for name in self.list_of_file_uploaded
                ]
                filter_condition = (
                    f"{filter_condition} and ({' or '.join(file_filters)})"
                )

                search_params = {
                    **self.search_kwargs,
                    "filter": filter_condition,
                }
            else:
                search_params = self.search_kwargs

            logger.info("Fetching embeddings from OpenAI for the query...")
            query_embedding = await self.openai_client.aio.embeddings.create(
                input=query_bundle.query_str, model=self.embed_model_id
            )
            logger.info("Embedding fetched successfully.")

            vector_query = VectorizedQuery(
                vector=query_embedding.data[0].embedding,
                k_nearest_neighbors=50,
                fields="contentVector",
            )

            try:
                logger.info("Executing semantic search in Azure...")
                search_results = await self.search_client.search(
                    search_text=query_bundle.query_str,
                    top=self.rag_search_max_results,
                    vector_queries=[vector_query],
                    select=[
                        "text",
                        "filename",
                        "pagenumber",
                        "content_coordinates",
                        "section_hierarchy",
                    ],
                    query_type="semantic",
                    semantic_configuration_name="audit_chat_assistant_semantic_config",
                    **search_params,
                )
            except Exception as e:
                logger.error("Error in Azure Search", exc_info=e)
                raise AzureSearchQueryEngineException(
                    "Error in Azure Search."
                ) from e

            processed_results = []
            ref_context = []
            async for r in search_results:
                if r["@search.reranker_score"] > self.rag_search_min_score:
                    processed_results.append(
                        {
                            "filename": r["filename"],
                            "content": r["text"],
                            "page_number": r["pagenumber"],
                            "content_coordinates": json.loads(
                                r["content_coordinates"]
                            ),
                        }
                    )
            if len(processed_results) == 0:
                context = "No results found"
            else:
                logger.info(
                    f"{len(processed_results)} relevant results found in search."
                )
                ref_context = [
                    f"{result['content']}\n{result['filename']}\n{result['page_number']}"
                    for result in processed_results
                ]
                context = "\n".join(con for con in ref_context)

            if context == "No results found":
                logger.info("No results found in search. Fallback to completion.")
                return QueryResponse(
                    response="No results found", source_nodes=processed_results
                )

            else:
                prompt = self.completion_prompt_template.format(
                    context=context, query=query_bundle.query_str
                )

                logger.info("Fetching completion from OpenAI...")
                try:
                    completion = (
                        await self.openai_client.aio.chat.completions.create(
                            messages=[{"role": "user", "content": prompt}],
                            model=self.openai_model_id,
                            temperature=0.0,
                            **self.completion_kwargs,
                        )
                    )
                    logger.info("Completion received successfully.")

                    response = completion.choices[0].message.content
                    logger.info(f"Final response generated: {response}")

                except Exception as e:
                    logger.error("Error in OpenAI completion", exc_info=e)
                    raise OpenAIException("Error in OpenAI completion.") from e

            return QueryResponse(
                response=response,
                source_nodes=processed_results,
                sub_responses=[(query_bundle.query_str, response)],
            )
        except Exception as e:
            logger.error("Error in AzureSearchQueryEngine", exc_info=e)
            raise AzureSearchQueryEngineException(
                "Error occured while searching the context or generating the response"
            ) from e
