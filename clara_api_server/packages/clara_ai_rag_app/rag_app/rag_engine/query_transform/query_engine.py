from beartype.typing import List, Optional, Tuple

from clara_ai.api_utils.logging.ray_log_handler import RayLogHandler
from rag_app.rag_engine.query_transform.base import (
    BaseQueryEngine,
    BaseSynthesizer,
    QueryBundle,
    QueryResponse,
    SearchResult,
)
from rag_app.rag_engine.query_transform.custom_exceptions import (
    QueryEngineException,
)
from rag_app.rag_engine.query_transform.query_transformer import (
    StepDecomposeQueryTransform,
)

logger, log_handler = RayLogHandler.get_handled_logger(fallback_name=__name__)


class MultiStepQueryEngine(BaseQueryEngine):
    """Multi-step query engine that performs iterative queries and response synthesis."""

    def __init__(
        self,
        query_engine: BaseQueryEngine,
        query_transform: "StepDecomposeQueryTransform",
        response_synthesizer: Optional[BaseSynthesizer] = None,
        num_steps: Optional[int] = 3,
        early_stopping: bool = True,
        index_summary: str = "None",
    ):
        """Initializes the multi-step query engine with provided components and settings.

        Args:
            query_engine (BaseQueryEngine): The query engine used for executing individual queries.
            query_transform (StepDecomposeQueryTransform): The query transformer used for breaking down queries.
            response_synthesizer (Optional[BaseSynthesizer]): The synthesizer used to synthesize responses.
            num_steps (Optional[int]): The number of steps for multi-step querying.
            early_stopping (bool): Whether to stop early when the query transformation results in "None".
            index_summary (str): A summary of the index to be used as context for transformations.

        Raises:
            ValueError: If early_stopping is False and num_steps is not provided.

        """
        self._query_engine = query_engine
        self._query_transform = query_transform
        self._response_synthesizer = response_synthesizer
        self._num_steps = num_steps
        self._early_stopping = early_stopping
        self._index_summary = index_summary

        if not self._early_stopping and self._num_steps is None:
            logger.error("Must specify num_steps if early_stopping is False.")
            raise ValueError(
                "Must specify num_steps if early_stopping is False."
            )

    async def query(self, query_bundle: QueryBundle) -> QueryResponse:
        """Executes a multi-step query process to transform and synthesize responses.

        This method initiates the multi-step query process, using the query transformer and engine
        to iteratively transform and query. The responses are then synthesized into a final response.

        Args:
            query_bundle (QueryBundle): The initial query to be processed.

        Returns:
            QueryResponse: The final synthesized response, along with the source nodes used for the query.

        Raises:
            QueryEngineException: If an error occurs during the multi-step query process.

        """
        try:
            logger.info(
                "Starting query process for query_bundle: %s", query_bundle
            )
            responses, source_nodes = await self._query_multistep(query_bundle)

            # Synthesize the final response using the provided synthesizer
            if self._response_synthesizer:
                logger.info("Synthesizing final response using synthesizer.")
                final_response = await self._response_synthesizer.synthesize(
                    query_bundle, responses
                )
            else:
                logger.info(
                    "No synthesizer provided. Fallback to simple accumulation."
                )
                final_response = "\n\n".join(
                    [f"Q: {q}\nA: {a}" for q, a in responses]
                )

            logger.info(
                "Query completed successfully for query_bundle: %s",
                query_bundle,
            )
            return QueryResponse(
                response=final_response, source_nodes=source_nodes
            )
        except Exception as e:
            logger.error("Error in MultiStepQueryEngine.query", exc_info=e)
            raise QueryEngineException(
                "Error while running the query engine for query transformation",
                error_obj=e,
            )

    async def _query_multistep(
        self, query_bundle: QueryBundle
    ) -> Tuple[List[Tuple[str, str]], List[SearchResult]]:
        """Executes the multi-step query process, transforming and querying iteratively.

        This method transforms the query, executes it, and accumulates the responses until either
        the maximum number of steps is reached or an early stopping condition is met.

        Args:
            query_bundle (QueryBundle): The initial query to be transformed and queried.

        Returns:
            Tuple[List[Tuple[str, str]], List[SearchResult]]: A tuple containing the list of (question, answer) pairs
            and the list of source nodes used during the query process.

        Raises:
            QueryEngineException: If an error occurs during the multi-step querying or transformation process.

        """
        try:
            logger.info(
                "Starting multi-step query process for query_bundle: %s",
                query_bundle,
            )
            prev_reasoning = ""
            cur_steps = 0
            should_stop = False

            qa_pairs = []
            source_nodes = []

            while not should_stop:
                if (
                    self._num_steps is not None
                    and cur_steps >= self._num_steps
                ):
                    should_stop = True
                    break

                # Prepare metadata for the query transformation
                transform_metadata = {
                    "prev_reasoning": prev_reasoning,
                    "index_summary": self._index_summary,
                }

                # Transform the query based on previous reasoning
                updated_query_bundle = await self._query_transform.transform(
                    query_bundle, metadata=transform_metadata
                )

                # Check if the query transformation results in stopping condition
                if "none" in updated_query_bundle.query_str.lower():
                    should_stop = True
                    break

                # Execute the transformed query
                cur_response = await self._query_engine.query(
                    updated_query_bundle
                )

                # Accumulate the responses and source nodes
                qa_pairs.append(
                    (updated_query_bundle.query_str, str(cur_response))
                )
                source_nodes.extend(cur_response.source_nodes)

                prev_reasoning += (
                    f"- {updated_query_bundle.query_str}\n"
                    f"- {cur_response!s}\n"
                )

                cur_steps += 1

            # Add the original query and its response to the result
            original_response = await self._query_engine.query(query_bundle)
            qa_pairs.insert(
                0, (query_bundle.query_str, str(original_response))
            )
            source_nodes.extend(original_response.source_nodes)

            logger.info("Multi-step query process completed successfully.")
            return qa_pairs, source_nodes

        except Exception as e:
            logger.error(
                "Error in MultiStepQueryEngine._query_multistep", exc_info=e
            )
            raise QueryEngineException(
                "Error during multi-step query process", error_obj=e
            )
