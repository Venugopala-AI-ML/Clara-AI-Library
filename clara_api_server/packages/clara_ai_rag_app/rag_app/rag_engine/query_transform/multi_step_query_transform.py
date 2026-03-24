from azure.search.documents.aio import SearchClient
from beartype.typing import List, Optional

from clara_ai.api_utils.logging.ray_log_handler import RayLogHandler
from clara_ai.openai.openai_utils import AzureOpenAiApi
from rag_app.rag_engine.query_transform.base import QueryBundle, ResponseMode
from rag_app.rag_engine.query_transform.prompts import STEP_DECOMPOSE_TEMPLATE
from rag_app.rag_engine.query_transform.query_engine import (
    MultiStepQueryEngine,
)
from rag_app.rag_engine.query_transform.query_transformer import (
    StepDecomposeQueryTransform,
)
from rag_app.rag_engine.query_transform.search import AzureSearchQueryEngine
from rag_app.rag_engine.query_transform.synthesizers import (
    get_response_synthesizer,
)

logger, log_handler = RayLogHandler.get_handled_logger(fallback_name=__name__)


async def create_multi_step_engine(
    search_client: SearchClient,
    openai_client: AzureOpenAiApi,
    embedding_model: str,
    openai_model_id: str,
    completion_prompt: str,
    rag_search_max_results: int,
    rag_search_min_score: float,
    index_summary: str,
    partition_key: str,
    file_names: Optional[List[str]] = None,
    **kwargs,
) -> MultiStepQueryEngine:
    """Creates and configures a multi-step query engine, combining various components for query processing.

    This function initializes a base search engine, a query transformer, and a response synthesizer,
    and returns a fully functional multi-step query engine.

    Args:
        search_client (SearchClient): The Azure Search Client for querying the search index.
        openai_client (AzureOpenAiApi): The OpenAI client for performing query transformations and completions.
        embedding_model (str): The model ID for embedding queries.
        openai_model_id (str): The OpenAI model ID for query completion.
        completion_prompt (str): The prompt template used for completion.
        rag_search_max_results (int): The maximum number of search results to return for retrieval-augmented generation.
        rag_search_min_score (float): The minimum score threshold for returned search results.
        index_summary (str): The summary of the index used for providing context in queries.
        partition_key (str): A unique identifier for the conversation.
        file_names (Optional[List[str]]): List of file names to include for the search (optional).
        **kwargs: Additional optional keyword arguments like 'verbose', 'num_steps', and 'early_stopping'.

    Returns:
        MultiStepQueryEngine: A fully configured multi-step query engine ready to process queries.

    Raises:
        ValueError: If required components or configurations are missing.

    """
    try:
        # Create base query engine
        base_engine = AzureSearchQueryEngine(
            search_client=search_client,
            openai_client=openai_client,
            embedding_model_id=embedding_model,
            openai_model_id=openai_model_id,
            completion_prompt_template=completion_prompt,
            rag_search_max_results=rag_search_max_results,
            rag_search_min_score=rag_search_min_score,
            is_file_search=kwargs.get("is_file_search", False),
            partition_key=partition_key,
            list_of_file_uploaded=file_names,
        )

        # Create query transform
        query_transform = StepDecomposeQueryTransform(
            openai_client=openai_client,
            prompt_template=STEP_DECOMPOSE_TEMPLATE,
            verbose=kwargs.get("verbose", True),
            max_decomposition_depth=5,
        )

        # Create synthesizer
        synthesizer = get_response_synthesizer(
            mode=ResponseMode.COMPACT, openai_client=openai_client
        )

        # Create and return multi-step engine
        return MultiStepQueryEngine(
            query_engine=base_engine,
            query_transform=query_transform,
            response_synthesizer=synthesizer,
            index_summary=index_summary,
            num_steps=kwargs.get(
                "num_steps", 4
            ),  # Default to 4 steps if not provided
            early_stopping=kwargs.get(
                "early_stopping", True
            ),  # Default to True if not provided
        )

    except Exception as e:
        logger.error("Error in creating multi-step query engine", exc_info=e)
        raise


async def response_to_query(
    engine: MultiStepQueryEngine,
    query_str: str,
) -> str:
    """Retrieves a response to a given query using the multi-step query engine.

    This method processes the query string by creating a `QueryBundle` and invoking the query engine to
    get the response, which is then returned as a string.

    Args:
        engine (MultiStepQueryEngine): The multi-step query engine that will process the query.
        query_str (str): The query string to be processed.

    Returns:
        str: The final response to the query.

    Raises:
        Exception: If an error occurs during the query processing.

    """
    try:
        logger.info("Creating query bundle for query: %s", query_str)
        query_bundle = QueryBundle(query_str=query_str)

        logger.info("Starting query process for query: %s", query_str)
        response = await engine.query(query_bundle)
        logger.info("Query process completed for query: %s", query_str)

        return response

    except Exception as e:
        logger.error("Error in response_to_query", exc_info=e)
        raise
