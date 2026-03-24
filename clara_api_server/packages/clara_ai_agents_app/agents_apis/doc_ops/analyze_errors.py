import asyncio
import base64
import json
import logging
from dataclasses import asdict
from typing import List

from agents_apis.configs.env_config import OPENAI_API_VERSION
from agents_apis.configs.logging_config import logger as log
from agents_apis.constants.constants import (
    IGNORE_TERMS_PLACEHOLDER,
)
from agents_apis.document_proofreader.proofreader_dto import (
    DocErrors,
    Error,
)
from agents_apis.errors import AgentErrors
from agents_apis.utilities.custom_exceptions import (
    OpenAICallException,
    OpenAIResponseParsingException,
)
from clara_ai.api_utils.custom_exceptions import (
    InvalidOperationException,
    ServiceBusSenderException,
)
from clara_ai.datamodels.requests.dto import LlmUsageSvcBusMsgDTO
from clara_ai.openai.openai_utils import AzureOpenAiApi


class AnalyzeErrors:
    def _map_to_doc_errors(self, data: dict) -> DocErrors:
        """
        Maps the given data dictionary to a DocErrors object.

        Args:
            data (dict): A dictionary containing document errors. The
                         dictionary should have a key "doc_errors" which is a
                         list of page error dictionaries. Each page error
                         dictionary should have a "page_num" key and an "errors"
                         key, where "errors"
                         is a list of error dictionaries.
        Returns:
            DocErrors: An object containing the mapped document errors.
        """
        return DocErrors(
            [Error(**error) for error in data.get("doc_errors", [])]
        )

    async def _get_errors(
        self,
        logger: logging.Logger,
        prompt_message: list,
        open_ai_url: str,
        open_ai_key: str,
        analyzed_chunks: List[str],
        model: str,
        status_message,
        ignorable_terms: List[str] | None = None,
    ) -> List[Error]:
        """
        Asynchronously retrieves language errors from OpenAI for a list of page texts.
        Args:
            open_ai_url (str): The URL for the OpenAI API.
            open_ai_key (str): The API key for OpenAI.
            page_text_list (list[PageText]): A list of PageText objects containing the text of each page.
            ignorable_terms (list[str] | None, optional): A list of terms to ignore when checking for errors. Defaults to None.
        Returns:
            list[PageErrors]: A list of PageErrors objects containing the detected language errors.
        Raises:
            Exception: If there is an error parsing the JSON response from OpenAI.
        """
        log.info("Preparing OpenAI prompt to get lang errors...")

        try:
            # Prepare the prompt for OpenAI's model
            for prompt in prompt_message:
                if prompt.prompt_name == "PROOFREAD":
                    system_prompt = base64.b64decode(prompt.system_msg).decode(
                        "utf-8"
                    )
                    user_prompt_template = base64.b64decode(
                        prompt.user_msg
                    ).decode("utf-8")
                    proofread_prompt_params = prompt.prompt_parameters
            if ignorable_terms:
                system_prompt += IGNORE_TERMS_PLACEHOLDER.replace(
                    "%s", ignorable_terms
                )

        except Exception as e:
            log.error(
                f"Error preparing OpenAI prompt: {type(e)}: {str(e)} | Prompt message: {prompt_message}"
            )
            raise ValueError(
                AgentErrors.PREPARING_PROMPT_FAILURE.value, e, str(e)
            )

        doc_errors: List[Error] = []
        cors = []

        try:
            for chunk in analyzed_chunks:
                # Prepare the user prompt for each chunk
                user_prompt = user_prompt_template % chunk
                messages = [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ]

                # Append each async call to the list
                open_ai_client = AzureOpenAiApi(
                    open_ai_url, OPENAI_API_VERSION, open_ai_key
                )
                cors.append(
                    open_ai_client.async_get_open_ai_response(
                        model, messages, logger, **proofread_prompt_params
                    )
                )

            log.info(
                "Calling OpenAI with each page chunk in parallel to get lang errors..."
            )
            json_strs = await asyncio.gather(*cors, return_exceptions=True)
            error_llm_responses = []
            ok_llm_responses: list[str] = []
            input_tokens = 0
            output_tokens = 0
            total_tokens = 0
            model_name: str = None
            for index, llm_responses in enumerate(json_strs):
                if isinstance(llm_responses, BaseException):
                    error_llm_responses.append(llm_responses)
                else:
                    ok_llm_responses.append(llm_responses.content)
                    input_tokens += llm_responses.usage.input_tokens
                    output_tokens += llm_responses.usage.output_tokens
                    total_tokens += llm_responses.usage.total_tokens
                    if not model_name:
                        model_name = llm_responses.usage.model_name
                if not ok_llm_responses:
                    errors = " | ".join(str(er) for er in error_llm_responses)
                    raise InvalidOperationException(
                        f"All LLM calls failed | {errors}"
                    )
            status_message.monitoring = [
                LlmUsageSvcBusMsgDTO(
                    "azure_open_ai_completion",
                    model_name,
                    model,
                    input_tokens,
                    output_tokens,
                    total_tokens,
                ).__dict__
            ]

        except Exception as e:
            raise OpenAICallException(
                AgentErrors.OPEN_AI_CALL_ERROR.value, e, str(e)
            )

        try:
            log.info("All responses received from OpenAI for lang errors...")
            for result in json_strs:
                json_str = result.content
                if isinstance(json_str, Exception):
                    log.error(
                        f"Error in OpenAI response: {type(json_str)}: {str(json_str)}"
                    )
                    raise OpenAICallException(
                        AgentErrors.OPEN_AI_CALL_ERROR.value
                    )

                try:
                    doc_errors.extend(
                        self._map_to_doc_errors(
                            json.loads(json_str)
                        ).doc_errors
                    )
                except Exception as e:
                    log.error(
                        f"Error parsing json response from openai. {type(e)}: {str(e)} | OpenAI response: {json_str}"
                    )
                    raise OpenAIResponseParsingException(
                        AgentErrors.OPEN_AI_JSON_PARSE_ERROR.value, e, str(e)
                    )

            return doc_errors

        except Exception as e:
            raise OpenAIResponseParsingException(
                AgentErrors.OPEN_AI_JSON_PARSE_ERROR.value, e, str(e)
            )
