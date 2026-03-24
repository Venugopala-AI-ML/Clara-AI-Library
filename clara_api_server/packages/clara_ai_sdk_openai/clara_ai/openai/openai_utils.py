"""This module provides utilities for interacting with the OpenAI API, including synchronous and asynchronous clients,
logging of requests and responses, and retry mechanisms for handling rate limits and other transient errors.

Important Classes:
- AzureOpenAPI_Collection: Manages a collection of Azure OpenAI clients for different API versions.
- AzureOpenAiApi: Provides high-level methods for interacting with the OpenAI API, including chat completions and embeddings.
- ResponseHeaders: Utility class for storing response headers.
- SyncAsyncPairedClients: Generic class for pairing synchronous and asynchronous clients.

Important Functions:
- log_response: Logs the details of HTTP requests and responses.
- get_headers: Extracts and logs headers from an HTTP response.
- new_httpx_client_init: Patches the httpx.Client.__init__ method to disable SSL verification.

Example Usage:
    from clara_ai.openai.openai_utils import AzureOpenAiApi
    azure_openai_api = AzureOpenAiApi(<valid inputs>)

    # Generate chat completion
    messages = [{"role": "user", "content": "Hello, how are you?"}]
    response = azure_openai_api.call_open_ai_with_retry("gpt-3.5-turbo", messages)
    print(response.choices[0].message.content)

    # Generate embeddings
    input_list = ["This is a test sentence."]
    embeddings, tokens_used = azure_openai_api.generate_embeddings_with_retry(input_list, "text-embedding-ada-002")
    print(embeddings)
"""

import asyncio
import datetime
import json
import re
import textwrap
import time

import httpx
from azure.identity import DefaultAzureCredential, get_bearer_token_provider
from beartype.typing import Any, Dict, List, Optional, Self, Tuple
from dateutil import parser

import openai
from clara_ai.api_utils.custom_exceptions import InvalidOperationException
from clara_ai.api_utils.logging.app_logging import LoggerType
from clara_ai.api_utils.sync_async_paired_clients import (
    SyncAsyncPairedClients,
)
from openai import AsyncAzureOpenAI, AzureOpenAI

__all__ = [
    "AzureOpenAiApi",
    "AzureOpenAPI_Collection",
    "AzureOpenAISyncAsyncPair",
]

# Back up the original httpx.Client.__init__ method
original_httpx_client_init = httpx.Client.__init__

OPEN_AI_RETRY_COUNT = 3  # TODO: alternative please


# Define a new __init__ method that sets verify to False
def new_httpx_client_init(
    self: Self, *args: Tuple[Any], **kwargs: Dict[str, Any]
) -> None:
    kwargs["verify"] = False
    original_httpx_client_init(self, *args, **kwargs)


# Patch httpx.Client.__init__ with the new method
httpx.Client.__init__ = new_httpx_client_init


# For logging the request and response
def log_response(response: httpx.Response, logger: LoggerType) -> None:
    request = response.request
    logger.info(f"Request: {request.method} {request.url}")
    logger.info("  Headers:")
    for key, value in request.headers.items():
        if key.lower() == "cookie":
            value = value.split("=")[0] + "=..."
        logger.info(f"    {key}: {value}")
    logger.info("  Body:")
    try:
        request_body = json.loads(request.content)
        logger.info(
            textwrap.indent(json.dumps(request_body, indent=2), "    ")
        )
    except json.JSONDecodeError:
        logger.info(textwrap.indent(request.content.decode(), "    "))
    logger.info(f"Response: status_code={response.status_code}")
    logger.info("  Headers:")
    for key, value in response.headers.items():
        if key.lower() == "set-cookie":
            value = value.split("=")[0] + "=..."
        logger.info(f"    {key}: {value}")


class ResponseHeaders:
    response_headers: Optional[Dict[str, Any]] = None


# For logging the request and response
def get_headers(response: httpx.Response, logger: LoggerType) -> None:
    d = {}
    for key, value in response.headers.items():
        if key.lower() == "set-cookie":
            value = value.split("=")[0] + "=..."
        logger.info(f"    {key}: {value}")
        d[key] = value
    ResponseHeaders.response_headers = d


# Custom headers addition
auth_headers_ui = {"caller-type": "ui"}

AzureOpenAISyncAsyncPair = SyncAsyncPairedClients[
    AzureOpenAI, AsyncAzureOpenAI
]


class AzureOpenAPI_Collection:
    """Manages a collection of Azure OpenAI clients for different API versions.

    Attributes:
        _authoring (AzureOpenAISyncAsyncPair): Client pair for authoring API.
        _inference (AzureOpenAISyncAsyncPair): Client pair for inference API.
        _control (AzureOpenAISyncAsyncPair): Client pair for control API.

    Methods:
        author: Returns the client pair for authoring API.
        infer: Returns the client pair for inference API.
        control: Returns the client pair for control API.

    Example Usage:
        collection = AzureOpenAPI_Collection()
        authoring_client = collection.author.io

    """

    def __init__(
        self,
        url: str,
        api_versions: Dict[str, str],
    ):
        """Initializes the AzureOpenAPI_Collection with the given URL, API versions, and API key.

        Parameters
        ----------
            url (str): Base URL for the OpenAI API.
            api_versions (dict[str, str]): Dictionary mapping API names to their versions.
            api_key (str): API key for authentication.

        Returns
        -------
            None

        """
        self.token_provider = get_bearer_token_provider(
            DefaultAzureCredential(),
            "https://cognitiveservices.azure.com/.default",
        )

        def create_pair(
            url: str,
            version_str: str,
        ) -> AzureOpenAISyncAsyncPair:
            azure_open_ai_client = AzureOpenAI(
                # http_client=httpx.Client(event_hooks={"response": [log_response]}),
                azure_endpoint=url,
                azure_ad_token_provider=self.token_provider,
                api_version=version_str,
                default_headers=auth_headers_ui,
            )
            azure_open_ai_async_client = AsyncAzureOpenAI(
                # http_client=httpx.AsyncClient(event_hooks={"response": [log_response]}),
                azure_endpoint=url,
                azure_ad_token_provider=self.token_provider,
                api_version=version_str,
                default_headers=auth_headers_ui,
            )
            return SyncAsyncPairedClients(
                io=azure_open_ai_client,
                aio=azure_open_ai_async_client,
            )

        self._authoring: AzureOpenAISyncAsyncPair = create_pair(
            url=url, version_str=api_versions["authoring"]
        )
        self._inference: AzureOpenAISyncAsyncPair = create_pair(
            url=url, version_str=api_versions["inference"]
        )
        self._control: AzureOpenAISyncAsyncPair = create_pair(
            url=url, version_str=api_versions["control"]
        )

    @property
    def author(self) -> AzureOpenAISyncAsyncPair:
        """Returns the client pair for authoring API.

        Returns:
            AzureOpenAISyncAsyncPair: Client pair for authoring API.

        """
        return self._authoring

    @property
    def infer(self) -> AzureOpenAISyncAsyncPair:
        """Returns the client pair for inference API.

        Returns:
            AzureOpenAISyncAsyncPair: Client pair for inference API.

        """
        return self._inference

    @property
    def control(self) -> AzureOpenAISyncAsyncPair:
        """Returns the client pair for control API.

        Returns:
            AzureOpenAISyncAsyncPair: Client pair for control API.

        """
        return self._control


class AzureOpenAiApi:
    """Provides high-level methods for interacting with the OpenAI API, including chat completions and embeddings.

    Attributes:
        _client_collection (AzureOpenAPI_Collection): Collection of Azure OpenAI clients.

    Methods:
        author: Returns the client pair for authoring API.
        control: Returns the client pair for control API.
        infer: Returns the client pair for inference API.
        io: Returns the synchronous client for inference API.
        aio: Returns the asynchronous client for inference API.
        call_open_ai_with_retry: Calls the OpenAI API with retry logic.
        async_get_open_ai_response: Asynchronously gets a response from the OpenAI API with retry logic.
        classify_files_with_openai: Classifies files using OpenAI's model.
        generate_embeddings_with_retry: Generates embeddings with retry logic.
        async_generate_embeddings_with_retry: Asynchronously generates embeddings with retry logic.

    Example Usage:
        api = AzureOpenAiApi()
        response = api.call_open_ai_with_retry("gpt-3.5-turbo", messages)
        print(response.choices[0].message.content)

    """

    def __init__(
        self,
        url: str,
        api_versions: Dict[str, str],
    ):
        """Initializes the AzureOpenAiApi with the given URL, API versions, and API key.

        Parameters
        ----------
            url (str): Base URL for the OpenAI API.
            api_versions (dict[str, str]): Dictionary mapping API names to their versions.
            api_key (str): API key for authentication.

        Returns
        -------
            None

        """
        self._client_collection = AzureOpenAPI_Collection(
            url=url, api_versions=api_versions
        )

    @property
    def author(self) -> AzureOpenAISyncAsyncPair:
        """Returns the client pair for authoring API.

        Returns:
            AzureOpenAISyncAsyncPair: Client pair for authoring API.

        """
        return self._client_collection.author

    @property
    def control(self) -> AzureOpenAISyncAsyncPair:
        """Returns the client pair for control API.

        Returns:
            AzureOpenAISyncAsyncPair: Client pair for control API.

        """
        return self._client_collection.control

    @property
    def infer(self) -> AzureOpenAISyncAsyncPair:
        """Returns the client pair for inference API.

        Returns:
            AzureOpenAISyncAsyncPair: Client pair for inference API.

        """
        return self._client_collection.infer

    @property
    def io(self) -> AzureOpenAI:
        """Returns the synchronous client for inference API.

        Returns:
            AzureOpenAI: Synchronous client for inference API.

        """
        return self.infer.io

    @property
    def aio(self) -> AsyncAzureOpenAI:
        """Returns the asynchronous client for inference API.

        Returns:
            AsyncAzureOpenAI: Asynchronous client for inference API.

        """
        return self.infer.aio

    def chat_history_summarization(
        self,
        model_name: str,
        history_message: List[Dict[str, str]],
        mtokens: int,
    ) -> str:
        """Summarizes a conversation history to a specified token limit.

        Parameters
        ----------
            model_name (str): The name of the model to use.
            history_message (list[dict]): The conversation history messages.
            mtokens (int): The maximum number of tokens for the summary.

        Returns
        -------
            str: The summarized conversation.

        Example Usage:
            summary = api.chat_history_summarization("gpt-3.5-turbo", history_message, 100)

        """
        history_text = (
            "Summarize the below conversation to less than "
            + str(mtokens)
            + """ tokens:\n\n"""
        )
        for message in history_message:
            # Do not include tool calls in summarization input
            if (
                message["role"] == "tool"
                or message["role"] == "system"
                or not message["content"]
            ):
                continue
            else:
                rx = message["role"]
                cx = message["content"]
                history_text += rx.capitalize() + ": " + cx + "\n"
        messages = [
            {
                "role": "system",
                "content": "You are an AI assistant that helps summarize conversations.",
            },
            {"role": "user", "content": history_text},
        ]
        response, prompt_tokens, output_tokens = self.call_open_ai_with_retry(
            model_name, messages, mtokens + 200
        )
        return response.choices[0].message.content

    def conversation_title_generator(
        self,
        model_name: str,
        history_message: List[Dict[str, str]],
        title_generation_persona: str,
    ) -> Tuple[str, List[Dict[str, str]]]:
        """Generates a unique and short title for a given conversation history.

        Parameters
        ----------
            model_name (str): The name of the model to use for generating the title.
            history_message (list[dict]): The conversation history messages.
            title_generation_persona (str): The persona or instructions for the system role to guide title generation.

        Returns
        -------
            tuple: A tuple containing the generated title (str) and the messages (list) sent to the model.

        Example Usage:
            title, messages = api.conversation_title_generator("gpt-3.5-turbo", history_message, "You are an AI assistant.")

        """
        history_text = """Below is a conversation. Please give it a unique and short title. Please give it in this format {"Title": Title generated} \n\n"""
        for message in history_message[-1:]:
            rx = message["role"]
            cx = message["content"]
            if rx != "system":
                history_text += rx.capitalize() + ": " + cx + "\n"
        messages = [
            {
                "role": "system",
                "content": title_generation_persona,
            },
            {"role": "user", "content": history_text},
        ]
        response, prompt_tokens, output_tokens = self.call_open_ai_with_retry(
            model_name, messages
        )  # "GPT-4-Turbo", messages)

        response_text = response.choices[0].message.content
        # Convert text into a dictionary
        response_dict = json.loads(response_text)
        return response_dict["Title"], messages

    def optimized_search_query(
        self,
        model_name: str,
        history_message: List[Dict[str, str]],
        prompt: str,
        query_prompt_template: str,
    ) -> str:
        """Generates an optimized search query based on the conversation history and the latest user question.

        Parameters
        ----------
            model_name (str): The name of the model to use.
            history_message (list[dict]): The conversation history messages.
            prompt (str): The latest user question.

        Returns
        -------
            str: The optimized search query.

        Example Usage:
            query = api.optimized_search_query("gpt-3.5-turbo", history_message, "What is the capital of France?")

        """
        history_text = " next user question is  ".join(
            str(item[0]) for item in history_message
        )
        history_text = history_text + "Latest user question is " + prompt
        messages = [
            {"role": "system", "content": query_prompt_template},
            {"role": "user", "content": str(history_text)},
        ]
        max_tokens = 200
        response, prompt_tokens, output_tokens = self.call_open_ai_with_retry(
            model_name, messages, max_tokens
        )
        return response.choices[0].message.content

    def conversation_title_generator_for_error(
        self,
        model_name: str,
        user_question: str,
        title_generation_persona: str,
    ) -> Tuple[str, List[Dict[str, str]]]:
        """Generates a unique and short title for a conversation based on the user's question and a given persona.

        Parameters
        ----------
            model_name (str): The name of the model to use for generating the title.
            user_question (str): The user's question or input that will be part of the conversation history.
            title_generation_persona (str): The persona or context to be used by the system for generating the title.

        Returns
        -------
            tuple: A tuple containing the generated title (str) and the messages (list) used in the request.

        Example Usage:
            title, messages = api.conversation_title_generator_for_error("gpt-3.5-turbo", "How to reset my password?", "You are an AI assistant.")

        """
        history_text = """Below is a conversation. Please give it a unique and short title. Please give it in this format {"Title": Title generated} \n\n"""
        rx = "USER"
        history_text += rx + ": " + user_question + "\n"
        messages = [
            {
                "role": "system",
                "content": title_generation_persona,
            },
            {"role": "user", "content": history_text},
        ]
        response, prompt_tokens, output_tokens = self.call_open_ai_with_retry(
            model_name, messages
        )
        response_text = response.choices[0].message.content
        # Convert text into a dictionary
        response_dict = json.loads(response_text)
        return response_dict["Title"], messages

    def call_open_ai_with_retry(
        self,
        model_name: str,
        messages: List[Dict[str, str]],
        logger: LoggerType,
        max_tokens: Optional[int] = None,
    ) -> Tuple[str, int, int]:
        """Calls the OpenAI API with retry logic.

        Parameters
        ----------
            model_name (str): The name of the model to use.
            messages (list[dict]): The messages to send to the model.
            max_tokens (Optional[int]): The maximum number of tokens to generate.

        Returns
        -------
            tuple: A tuple containing the response, prompt tokens, and output tokens.

        Exceptions Raised:
            openai.UnprocessableEntityError: If the request cannot be processed.

        Example Usage:
            response, prompt_tokens, output_tokens = api.call_open_ai_with_retry("gpt-3.5-turbo", messages)

        """
        response = None
        prompt_tokens, total_tokens = 0, 0
        for i in range(OPEN_AI_RETRY_COUNT):
            try:
                if max_tokens:
                    response = self._client_collection.infer.io.chat.completions.create(
                        model=model_name,
                        messages=messages,
                        max_tokens=max_tokens,
                    )
                else:
                    response = self._client_collection.infer.io.chat.completions.create(
                        model=model_name, messages=messages
                    )
                break
            except openai.UnprocessableEntityError as unprocessableEntityError:
                if i == OPEN_AI_RETRY_COUNT - 1:
                    logger.info("Maximum retries exhausted.")
                    raise unprocessableEntityError
                wait_time = self.find_closest_time(unprocessableEntityError)
                logger.info(f"Sleeping for {wait_time} seconds.")
                time.sleep(wait_time)
                logger.info(f"Retry {i + 1}")
                continue

        total_tokens = response.usage.total_tokens
        prompt_tokens = response.usage.prompt_tokens
        output_tokens = total_tokens - prompt_tokens
        return response, prompt_tokens, output_tokens

    async def async_get_open_ai_response(
        self,
        model: str,
        messages: list[dict],
        logger: LoggerType,
        max_retries: int = 3,
        retry_interval: int = 5,
        choke_on_content_filter: bool = True,
        **kwargs: Dict[str, Any],
    ) -> str:
        """Asynchronously gets a response from the OpenAI API with retry logic.

        Parameters
        ----------
            model (str): The name of the model to use.
            messages (list[dict]): The messages to send to the model.
            max_retries (int): The maximum number of retries.
            retry_interval (int): The interval between retries in seconds.
            choke_on_content_filter (bool): If True, raises an exception on content filter errors. (Default: True)

        Returns
        -------
            str: The response content.

        Exceptions Raised:
            openai.RateLimitError: If the rate limit is exceeded.

        Example Usage:
            response = await api.async_get_open_ai_response("gpt-3.5-turbo", messages)

        """
        kwargs["stream"] = kwargs.get("stream", True)
        retry_count = 1
        while True:
            try:
                response = await self.aio.chat.completions.create(
                    model=model, messages=messages, **kwargs
                )
                if kwargs["stream"]:
                    json_response_chunks = []
                    async for res in response:
                        if not res.choices:
                            continue
                        for choice in res.choices:
                            if choice.finish_reason:
                                if choice.finish_reason == "length":
                                    raise InvalidOperationException(
                                        f"Message exceeded response token limit | Response from Open AI: {''.join(json_response_chunks)}"
                                    )
                                break
                            if choice.delta.content is None:
                                continue
                            json_response_chunks.append(choice.delta.content)
                    return "".join(json_response_chunks)
                else:
                    return response.choices[0].message.content
            except openai.RateLimitError as rateLimitError:
                if retry_count <= max_retries:
                    logger.info(
                        f"Attempt {retry_count} failed. Retrying in {retry_interval}s..."
                    )
                    time.sleep(retry_interval)
                    retry_count += 1
                    continue
                logger.error("Max retries exhausted.", exc_info=rateLimitError)
                raise rateLimitError
            except openai.BadRequestError as badRequestError:
                if (
                    badRequestError.code == "content_filter"
                    and not choke_on_content_filter
                ):
                    # logger.error(
                    #     "Request failed due to content filter. Please check your input.",
                    #     exc_info=badRequestError,
                    # )
                    return ""
                else:
                    logger.error(
                        "Bad request error. Check your input parameters.",
                        exc_info=badRequestError,
                    )
                    raise badRequestError

    async def classify_files_with_openai(
        self,
        file_text: str,
        classification_type: str,
        prompt_value: str,
        prompt_parameters: str,
    ) -> str:
        """Classifies files using OpenAI's model based on the provided text and file category.

        Parameters
        ----------
            file_text (str): The text content to be classified.
            classification_type (str): The category of the file.
            prompt_value (str): The prompt template to be used for classification.
            prompt_parameters (str): JSON string containing additional parameters for the prompt.

        Returns
        -------
            str: The classification result from OpenAI's model.

        Example Usage:
            result = await api.classify_files_with_openai(file_text, "legal", prompt_value, prompt_parameters)

        """
        prompt_parameters = json.loads(prompt_parameters)
        model_name = prompt_parameters["model"]
        prompt_parameters.pop("model")

        messages = [
            {"role": "system", "content": prompt_value},
            {
                "role": "user",
                "content": f"Following are the initial few pages of document:\n {file_text}.\n\nPlease determine if file belongs to '{classification_type}' category\n",
            },
        ]

        response_text = await self.async_get_open_ai_response(
            model_name,
            messages,
            **prompt_parameters,
        )

        if response_text.lower() == "true":
            return True

        return False

    def generate_embeddings_with_retry(
        self,
        input_list: List[str],
        model: str,
        logger: LoggerType,
    ) -> Tuple[List[float], int]:
        """Generates embeddings with retry logic.

        Parameters
        ----------
            input_list (list[str]): The list of inputs to generate embeddings for.
            model (str): The name of the model to use.

        Returns
        -------
            tuple: A tuple containing the embeddings and the number of prompt tokens used.

        Exceptions Raised:
            openai.UnprocessableEntityError: If the request cannot be processed.

        Example Usage:
            embeddings, tokens_used = api.generate_embeddings_with_retry(["This is a test sentence."], "text-embedding-ada-002")

        """
        retry_count = 1
        response = []
        # the input_list is converted to embedding successfully else the operation is repeated till the retry count is exceeded
        for i in range(OPEN_AI_RETRY_COUNT):
            try:
                embedding_response = (
                    self._client_collection.infer.io.embeddings.create(
                        input=input_list, model=model
                    )
                )
                for data in embedding_response.data:
                    response.append(data.embedding)
                break
            except openai.UnprocessableEntityError as unprocessableEntityError:
                # if the openai usage limit is exceeded, it willmake the code to wait
                if i == OPEN_AI_RETRY_COUNT - 1:
                    logger.info("Maximum retries exhausted.")
                    raise unprocessableEntityError
                wait_time = self.find_closest_time(unprocessableEntityError)
                logger.info(f"Sleeping for {wait_time} seconds.")
                time.sleep(wait_time)
                logger.info(f"Retry {retry_count}")
                retry_count += 1
                continue
        return response, embedding_response.usage.prompt_tokens

    async def async_generate_embeddings_with_retry(
        self,
        input_list: list[str],
        model: str,
        logger: LoggerType,
        additional_rate_limit_sleep: str = 0,
    ):
        """Asynchronously generates embeddings with retry logic.

        Parameters
        ----------
            input_list (list[str]): The list of inputs to generate embeddings for.
            model (str): The name of the model to use.
            additional_rate_limit_sleep (str): Additional sleep time to prevent the openai usage limit from being exceeded.

        Returns
        -------
            tuple: A tuple containing the embeddings and the number of prompt tokens used.

        Exceptions Raised:
            openai.UnprocessableEntityError: If the request cannot be processed.

        Example Usage:
            embeddings, tokens_used = await api.async_generate_embeddings_with_retry(["This is a test sentence."], "text-embedding-ada-002")

        """
        retry_count = 1
        response = []
        # the input_list is converted to embedding successfully else the operation is repeated till the retry count is exceeded
        for i in range(OPEN_AI_RETRY_COUNT):
            try:
                # This will ensure that the empty strings are removed from the list, but can create a mismatch in the index and break it there.
                cleaned_list = [item for item in input_list if item.strip()]

                embedding_response = (
                    await self._client_collection.infer.aio.embeddings.create(
                        input=cleaned_list,
                        model=model,
                    )
                )
                for data in embedding_response.data:
                    response.append(data.embedding)
                break
            except openai.UnprocessableEntityError as unprocessableEntityError:
                # if the openai usage limit is exceeded, it willmake the code to wait
                if i == OPEN_AI_RETRY_COUNT - 1:
                    logger.info("Maximum retries exhausted.")
                    raise unprocessableEntityError
                wait_time = self.find_closest_time(unprocessableEntityError)
                logger.info(f"Retry in {wait_time}s...")
                # Additional sleep time to prevent the openai usage limit from being exceeded
                wait_time += additional_rate_limit_sleep
                logger.debug(f"cleaned_list: {cleaned_list}")
                await asyncio.sleep(wait_time)
                logger.info(f"Retry attempt : {retry_count + 1}")
                retry_count += 1
                continue
        return response, embedding_response.usage.prompt_tokens

    def generate_embeddings_for_file_upload_prompt(
        self, input_list: List[str], model: str, logger: LoggerType
    ) -> Tuple[List[float], int, int]:
        """Generates embeddings for file upload prompts with retry logic.

        Parameters
        ----------
            input_list (list[str]): The list of inputs to generate embeddings for.
            model (str): The name of the model to use.

        Returns
        -------
            tuple: A tuple containing the embeddings, prompt tokens, and output tokens.

        Example Usage:
            embeddings, prompt_tokens, output_tokens = api.generate_embeddings_for_file_upload_prompt(["This is a test sentence."], "text-embedding-ada-002")

        """
        retry_count = 1
        response = []
        # the input_list is converted to embedding successfully else the operation is repeated till the retry count is exceeded
        for i in range(OPEN_AI_RETRY_COUNT):
            try:
                embedding_response = (
                    self._client_collection.infer.io.embeddings.create(
                        input=input_list, model=model
                    )
                )
                for data in embedding_response.data:
                    response.append(data.embedding)
                break
            except openai.UnprocessableEntityError as unprocessableEntityError:

                # if the openai usage limit is exceeded, it willmake the code to wait
                if i == OPEN_AI_RETRY_COUNT - 1:
                    logger.info("Maximum retries exhausted.")
                    raise unprocessableEntityError
                wait_time = self.find_closest_time(unprocessableEntityError)
                logger.info(f"Sleeping for {wait_time} seconds.")
                time.sleep(wait_time)
                logger.info(f"Retry {retry_count}")
                retry_count += 1
                continue
        print(embedding_response.usage)
        total_tokens = embedding_response.usage.total_tokens
        prompt_tokens = embedding_response.usage.prompt_tokens
        output_tokens = total_tokens - prompt_tokens

        return response, prompt_tokens, output_tokens

    def generate_embeddings_for_semantic_search_prompt(
        self, input: List[str], engine: str, logger: LoggerType
    ) -> List[float]:
        """Generates embeddings for semantic search prompts with retry logic.

        Parameters
        ----------
            input (list[str]): The input text to generate embeddings for.
            engine (str): The name of the engine to use.

        Returns
        -------
            list[float]: The generated embeddings.

        Example Usage:
            embeddings = api.generate_embeddings_for_semantic_search_prompt(["This is a test sentence."], "text-embedding-ada-002")

        """
        retry_count = 1
        embedding = None
        for i in range(OPEN_AI_RETRY_COUNT):
            try:
                embedding = self.io.embeddings.create(
                    input=input, model=engine
                )
            except openai.UnprocessableEntityError as unprocessableEntityError:
                if i == OPEN_AI_RETRY_COUNT - 1:
                    logger.info("Maximum retries exhausted.")
                    raise unprocessableEntityError
                wait_time = self.find_closest_time(unprocessableEntityError)
                logger.info(f"Sleeping for {wait_time} seconds.")
                time.sleep(wait_time)
                logger.info(f"Retry {retry_count}")
                retry_count += 1
                continue
        return embedding

    def generate_embeddings_for_semantic_search_prompt_as_json(
        self, text, embedding_model: str
    ):
        """Generates embeddings for semantic search prompts and returns them as JSON.

        Parameters
        ----------
            text (str): The input text to generate embeddings for.

        Returns
        -------
            str: The generated embeddings as a JSON string.

        Example Usage:
            embeddings_json = api.generate_embeddings_for_semantic_search_prompt_as_json("This is a test sentence.")

        """

        def clean_text(text, text_limit=7000):
            # Clean up text (e.g. line breaks, )
            text = re.sub(r"\s+", " ", text).strip()
            text = re.sub(r"[\n\r]+", " ", text).strip()
            # Truncate text if necessary (e.g. for, ada-002, 4095 tokens ~ 7000 chracters)
            if len(text) > text_limit:
                # logging.warning("Token limit reached exceeded maximum length, truncating...")
                text = text[:text_limit]
            return text

        cleaned_text = clean_text(text)
        # Embed a line of text
        response = self.generate_embeddings_for_semantic_search_prompt(
            [cleaned_text], embedding_model
        )
        # Extract the AI output embedding as a list of floats
        embedding = response.model_dump_json(
            indent=2
        )  # response["data"][0]["embedding"]
        return embedding

    def find_closest_time(
        self, unprocessableEntityError, logger: LoggerType, max_wait_time=60
    ) -> int:
        """Finds the closest retry time from the error details of an unprocessable entity error.

        Args:
            unprocessableEntityError (Exception): The exception object containing the error details.

        Returns:
            int: The closest retry time in seconds if it is less than or equal to the maximum wait time.
             Returns the maximum wait time if the closest retry time exceeds the maximum wait time.

        """
        try:
            error_details = json.loads(
                unprocessableEntityError.response.content.decode("utf-8")
            )  # .args[0]
            filtered_time_list = [
                obj["retryAfter"]
                for obj in error_details["debugInfo"]["allBackends"]
                if obj["deployment"]
                == error_details["debugInfo"]["requestedDeployment"]
            ]

            # Get the current time in UTC
            current_time = datetime.datetime.now(datetime.UTC)

            # Initialize variables to store the minimum difference and the closest time
            wait_times = []

            # Iterate through the list of times
            for time_str in filtered_time_list:
                # Parse the time string to a datetime object
                parsed_time = parser.isoparse(time_str)
                utc_time = (
                    parsed_time.astimezone(datetime.UTC)
                    if parsed_time.tzinfo
                    else parsed_time.replace(tzinfo=datetime.UTC)
                )

                # Calculate the absolute difference between the current time and the parsed time
                time_diff = abs(current_time - utc_time)

                # Update the minimum difference and closest time if this is the smallest difference so far
                # if min_diff is None or time_diff < min_diff:
                #     min_diff = time_diff
                if time_diff:
                    wait_times.append(time_diff.seconds)

            return min([*wait_times, max_wait_time])
        except Exception as e:
            logger.error(
                "Exception occured in check_index_exist",
                exc_info=e,
            )
            return max_wait_time
