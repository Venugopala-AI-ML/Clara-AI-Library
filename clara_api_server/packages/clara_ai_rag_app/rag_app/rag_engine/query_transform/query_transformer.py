from beartype.typing import Any, Dict, Optional

from clara_ai.api_utils.logging.ray_log_handler import RayLogHandler
from clara_ai.openai.openai_utils import AzureOpenAiApi
from rag_app.rag_engine.query_transform.base import (
    BaseQueryTransform,
    QueryBundle,
)
from rag_app.rag_engine.query_transform.custom_exceptions import (
    OpenAIException,
    QueryTransformationException,
)
from rag_app.rag_engine.query_transform.prompts import STEP_DECOMPOSE_TEMPLATE

logger, log_handler = RayLogHandler.get_handled_logger(fallback_name=__name__)


class StepDecomposeQueryTransform(BaseQueryTransform):
    """Transforms a query based on prior reasoning, decomposing it into smaller steps."""

    def __init__(
        self,
        openai_client: AzureOpenAiApi,
        prompt_template: Optional[str] = None,
        model: str = "GPT-4o",
        temperature: float = 0.9,
        verbose: bool = False,
        max_decomposition_depth: int = 3,
        **completion_kwargs: Dict[str, Any],
    ):
        """Initialize the query transformation with OpenAI client and parameters.

        Args:
            openai_client (AzureOpenAiApi): The OpenAI client used for query transformation.
            prompt_template (Optional[str]): The template used to format the transformation prompt.
            model (str): The OpenAI model to be used for transformation. Default is 'GPT-4o'.
            temperature (float): The temperature setting for the OpenAI model, controlling creativity.
            verbose (bool): Whether to log verbose transformation steps.
            max_decomposition_depth (int): The maximum depth of query decomposition before halting.
            **completion_kwargs (Dict[str, Any]): Additional arguments for OpenAI completion call.

        Raises:
            ValueError: If the provided temperature or max_decomposition_depth is out of acceptable range.

        """
        if not (0 <= temperature <= 1):
            raise ValueError("Temperature must be between 0 and 1.")
        if max_decomposition_depth < 1:
            raise ValueError(
                "max_decomposition_depth must be a positive integer."
            )

        self.openai_client = openai_client
        self.prompt_template = prompt_template or STEP_DECOMPOSE_TEMPLATE
        self.model = model
        self.temperature = temperature
        self.verbose = verbose
        self.max_decomposition_depth = max_decomposition_depth
        self.completion_kwargs = completion_kwargs

        logger.debug(
            "StepDecomposeQueryTransform initialized with model: %s, temperature: %f",
            model,
            temperature,
        )

    async def transform(
        self, query_bundle: QueryBundle, metadata: Dict[str, Any]
    ) -> QueryBundle:
        """Transform the query using OpenAI's model, based on previous reasoning steps.

        This method uses OpenAI to decompose a query based on previous steps of reasoning, recursively transforming
        the query until the maximum decomposition depth is reached.

        Args:
            query_bundle (QueryBundle): The original query that needs to be transformed.
            metadata (Dict[str, Any]): Metadata containing index summary and previous reasoning steps.

        Returns:
            QueryBundle: A transformed query, which may be further decomposed based on the model's response.

        Raises:
            Exception: If there is an error during the OpenAI transformation process.

        """
        try:
            logger.info(
                "Starting query transformation for query: %s",
                query_bundle.query_str,
            )

            # Retrieve index summary and previous reasoning from metadata
            index_summary = metadata.get("index_summary", "None")
            prev_reasoning = metadata.get("prev_reasoning", "")

            # Count previous reasoning steps
            step_count = len(
                [
                    x
                    for x in prev_reasoning.split("\n")
                    if x.strip().startswith("-")
                ]
            )

            # If we're at max depth, stop further decomposition
            if step_count >= self.max_decomposition_depth:
                return QueryBundle(query_str="None")

            # Format previous reasoning into a readable format for the model
            fmt_prev_reasoning = (
                f"\n{prev_reasoning}"
                if prev_reasoning
                else "No previous questions asked yet."
            )

            # Create the prompt for OpenAI completion
            prompt = self.prompt_template.format(
                query_str=query_bundle.query_str,
                context_str=index_summary,
                prev_reasoning=fmt_prev_reasoning,
            )

            try:
                logger.info("Requesting OpenAI completion for transformed query.")
                # Request completion from OpenAI using the generated prompt
                response = (
                    await self.openai_client.aio.chat.completions.create(
                        model=self.model,
                        messages=[{"role": "user", "content": prompt}],
                        temperature=self.temperature,
                        **self.completion_kwargs,
                    )
                )

                new_query = response.choices[0].message.content.strip()
                logger.debug("Received transformed query: %s", new_query)

                # If verbose, print step-by-step decomposition
                if self.verbose:
                    print(
                        f"Step {step_count + 1}/{self.max_decomposition_depth}:"
                    )
                    print(f"> Original query: {query_bundle.query_str}")
                    print(f"> Transformed query: {new_query}")
                    print("-" * 50)

                logger.info("Query transformation completed successfully.")
            except Exception as e:
                logger.error(
                    "Error occured durring OpenAI completion", exc_info=e
                )
                raise OpenAIException("Error in OpenAI completion.") from e

            # Return the transformed query in a new QueryBundle
            return QueryBundle(
                query_str=new_query,
                custom_embedding_strs=query_bundle.custom_embedding_strs,
                custom_metadata=query_bundle.custom_metadata,
            )

        except Exception as e:
            logger.error("Error during query transformation", exc_info=e)
            raise QueryTransformationException(
                "Error occured while generating the sub questions from the original query"
            ) from e
