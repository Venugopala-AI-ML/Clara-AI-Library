from beartype.typing import Any, Dict, List, Optional, Tuple

from clara_ai.api_utils.logging.ray_log_handler import RayLogHandler
from clara_ai.openai.openai_utils import AzureOpenAiApi
from rag_app.rag_engine.query_transform.base import (
    BaseSynthesizer,
    QueryBundle,
    ResponseMode,
)
from rag_app.rag_engine.query_transform.custom_exceptions import (
    OpenAIException,
    ResponseSynthesizerException,
)
from rag_app.rag_engine.query_transform.prompts import get_prompt

logger, log_handler = RayLogHandler.get_handled_logger(fallback_name=__name__)


class AccumulateSynthesizer(BaseSynthesizer):
    """Simple synthesizer that accumulates responses."""

    async def synthesize(
        self,
        query: QueryBundle,
        responses: List[Tuple[str, str]],
        **kwargs: Optional[Dict[str, Any]],
    ) -> str:
        """Accumulate multiple responses into a single formatted string.

        Args:
            query (QueryBundle): The query for which the responses are being accumulated.
            responses (List[Tuple[str, str]]): List of (question, answer) pairs.
            **kwargs (Dict[str, Any]): Additional keyword arguments for synthesis.

        Returns:
            str: The accumulated responses as a formatted string.

        Raises:
            Exception: If there is any other error during the accumulation process, such as formatting issues.

        """
        try:
            logger.info(
                "Starting synthesis with AccumulateSynthesizer for query: %s",
                query,
            )
            formatted_responses = []
            for question, answer in responses:
                formatted_responses.append(f"Q: {question}\nA: {answer}")
            final_response = "\n\n".join(formatted_responses)
            logger.debug("Accumulated responses: %s", final_response)
            return final_response
        except Exception as e:
            logger.error("Error in AccumulateSynthesizer", exc_info=e)
            raise


class CompactSynthesizer(BaseSynthesizer):
    """Synthesizer that creates a compact version of responses."""

    DEFAULT_PROMPT = get_prompt("compact")

    async def synthesize(
        self,
        query: QueryBundle,
        responses: List[Tuple[str, str]],
        **kwargs: Optional[Dict[str, Any]],
    ) -> str:
        """Create a compact version of the responses based on a prompt template.

        Args:
            query (QueryBundle): The query for which the responses are being synthesized.
            responses (List[Tuple[str, str]]): List of (question, answer) pairs.
            **kwargs (Optional[Dict[str, Any]]): Additional keyword arguments for synthesis.

        Returns:
            str: The compacted response.

        Raises:
            OpenAIException: If there is an OpenAI API error during the synthesis process.
                This could include errors like rate limits, server unavailability, etc.
            ResponseSynthesizerException: If any unexpected error occurs during synthesis.

        """
        try:
            logger.info(
                "Starting synthesis with CompactSynthesizer for query: %s",
                query,
            )

            # Format QA pairs
            qa_text = "\n\n".join(
                [
                    f"Q: {question}\nA: {answer}"
                    for question, answer in responses
                ]
            )

            prompt = (self.prompt_template or self.DEFAULT_PROMPT).format(
                query=query.query_str, qa_pairs=qa_text
            )
            try:
                response = (
                    await self.openai_client.aio.chat.completions.create(
                        model="GPT-4o",
                        messages=[{"role": "user", "content": prompt}],
                        temperature=0.0,
                        **self.kwargs,
                    )
                )
                logger.debug("Received response from OpenAI: %s", response)
                final_response = response.choices[0].message.content
            except Exception as e:
                logger.error("Error in OpenAI completion", exc_info=e)
                raise OpenAIException("Error in OpenAI completion.") from e
            return final_response

        except Exception as e:
            logger.error("Error in CompactSynthesizer", exc_info=e)
            raise ResponseSynthesizerException(
                "Error during response synthesis"
            ) from e


class SummarizeSynthesizer(BaseSynthesizer):
    """Synthesizer that summarizes all responses."""

    DEFAULT_PROMPT = get_prompt("summarize")

    async def synthesize(
        self,
        query: QueryBundle,
        responses: List[Tuple[str, str]],
        **kwargs: Optional[Dict[str, Any]],
    ) -> str:
        """Summarize the given responses into a concise summary.

        Args:
            query (QueryBundle): The query for which the responses are being summarized.
            responses (List[Tuple[str, str]]): List of (question, answer) pairs.
            **kwargs (Optional[Dict[str, Any]]): Additional keyword arguments for synthesis.

        Returns:
            str: The summarized response.

        Raises:
            OpenAIException: If there is an OpenAI API error during the synthesis process.
                This could include errors like rate limits, server unavailability, etc.
            ResponseSynthesizerException: If any unexpected error occurs during synthesis.

        """
        try:
            logger.info(
                "Starting synthesis with SummarizeSynthesizer for query: %s",
                query,
            )

            qa_text = "\n\n".join(
                [
                    f"From question '{question}':\n{answer}"
                    for question, answer in responses
                ]
            )
            logger.debug("Formatted QA pairs for summarization: %s", qa_text)

            prompt = (self.prompt_template or self.DEFAULT_PROMPT).format(
                query=query.query_str, qa_pairs=qa_text
            )
            logger.debug("Generated prompt for summarization: %s", prompt)

            try:
                response = (
                    await self.openai_client.aio.chat.completions.create(
                        model="GPT-4o",
                        messages=[{"role": "user", "content": prompt}],
                        temperature=0.0,
                        **self.kwargs,
                    )
                )
                logger.debug("Received response from OpenAI: %s", response)
                final_response = response.choices[0].message.content
            except Exception as e:
                logger.error("Error in OpenAI completion", exc_info=e)
                raise OpenAIException("Error in OpenAI completion.") from e
            return final_response

        except Exception as e:
            logger.error("Error in SummarizeSynthesizer", exc_info=e)
            raise ResponseSynthesizerException(
                "Error during response synthesis"
            ) from e


def get_response_synthesizer(
    mode: ResponseMode,
    openai_client: AzureOpenAiApi,
    prompt_template: Optional[str] = None,
    **kwargs: Optional[Dict[str, Any]],
) -> BaseSynthesizer:
    """Get appropriate response synthesizer based on the provided mode.

    Args:
        mode (ResponseMode): The mode that determines the type of synthesizer.
        openai_client (AzureOpenAiApi): The OpenAI client used for text synthesis.
        prompt_template (Optional[str]): The template for generating prompts. Defaults to None.
        **kwargs (Optional[Dict[str, Any]]): Additional keyword arguments to pass to the synthesizer.

    Returns:
        BaseSynthesizer: The appropriate synthesizer based on the provided mode.

    Raises:
        ValueError: If the provided mode is unknown.
        ResponseSynthesizerException: If any error occurs while determining the synthesizer,
            such as OpenAI API errors (e.g., rate limits, authentication issues, etc.).

    Notes:
        The synthesizer returned depends on the mode. If an unknown mode is provided, a `ValueError` is raised.
        Any issues while getting the synthesizer, including OpenAI-related errors, will raise a `ResponseSynthesizerException`.

    """
    try:
        logger.info("Getting response synthesizer for mode: %s", mode)
        if mode == ResponseMode.ACCUMULATE:
            return AccumulateSynthesizer(
                openai_client, prompt_template, **kwargs
            )
        elif mode == ResponseMode.COMPACT:
            return CompactSynthesizer(openai_client, prompt_template, **kwargs)
        elif mode == ResponseMode.SUMMARIZE:
            return SummarizeSynthesizer(
                openai_client, prompt_template, **kwargs
            )
        else:
            logger.error("Unknown response mode: %s", mode)
            raise ValueError(f"Unknown response mode: {mode}")
    except ValueError as e:
        logger.error("Invalid response mode", exc_info=e)
        raise ResponseSynthesizerException("Invalid response mode.") from e
    except Exception as e:
        logger.error("Error in get_response_synthesizer", exc_info=e)
        raise ResponseSynthesizerException(
            "Error while generating the final response."
        ) from e
