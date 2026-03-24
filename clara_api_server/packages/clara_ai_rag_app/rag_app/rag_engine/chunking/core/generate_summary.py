"""This module provides functionality for generating summaries of large documents using OpenAI's language models.

Important Classes:
- None

Important Functions:
- assemble_messages: Assembles messages for the LLM based on a prompt key and document text.
- async_get_summary_from_llm: Asynchronously gets a summary from the LLM for given texts.
- generate_all: Generates summaries for batches of texts.
- async_create_final_summary_from_list: Creates a final summary from a list of texts.
- batch_by_token_length_maintaining_text_order: Batches items by token length while maintaining text order.
- generate_document_summary: Generates a document summary from raw chunks.

Example Usage:
    from generate_summary import generate_document_summary, SearchIndexFileContentChunkDocument

    raw_chunks = [SearchIndexFileContentChunkDocument(text="..."), ...]
    summary = await generate_document_summary("filename.txt", "partition_key", raw_chunks)
"""

import json

from beartype import beartype
from beartype.typing import (
    Coroutine,
    Dict,
    Iterable,
    Iterator,
    List,
    Optional,
)
from tqdm.auto import tqdm, trange

from clara_ai.api_utils.logging.app_logging import (
    LoggerType,
)
from clara_ai.api_utils.tokenizer_utils import (
    TokenCounter,
    token_counters,
)
from clara_ai.datamodels.document_types.chat_document import (
    SearchIndexFileContentChunkDocument,
    SearchIndexFileSummaryChunkDocument,
)
from clara_ai.openai.openai_utils import AzureOpenAiApi
from rag_app.configs.env_config import AZURE_OPENAI_VERSIONS

summary_system_prompts = {
    "piecewise": "You are an AI assistant tasked with summarizing comprehensive reference documents related to accounting, auditing, and other business-related tasks. These documents tend to be very lengthy. Please summarize the provided text, considering that it may not be the full document because of token limits. Aim for a moderate-length summary that effectively captures important details without being overly concise. Think of this summary as the content of a long-form article. The resultant summary should be detailed enough to ensure that it can be effectively used in an Azure Search index for vector similarity and semantic similarity to match against user queries that may focus on specific sections or paragraphs.",
    "final": "As an AI assistant specializing in summarizing extensive business reference documents on accounting, auditing, and related tasks, please create a final digest from the array of previously generated summaries of smaller document chunks. Aim for a comprehensive summary that maintains the original length and detail of the smaller summaries. Remove any unnecessary introductory or concluding texts to enhance the overall flow and connection between the segments. Ensure extreme detail and thoroughness. Given that the source document may be several hundred pages long, the final digest should span several hundred to several thousand words. Long, detailed paragraphs are acceptable. This summary is intended for use in the Azure Cognitive Services search index to identify the most appropriate document for queries. Please produce the output at the maximum length possible without cutting it short, as conciseness has already been achieved in the earlier summaries.",
}


@beartype
def assemble_messages(
    prompt_key: str, document_text: str
) -> List[Dict[str, str]]:
    """Assembles messages for the LLM based on a prompt key and document text.

    Parameters
    ----------
        prompt_key (str): The key to select the appropriate system prompt.
        document_text (str): The text of the document to be summarized.

    Returns
    -------
        List[Dict[str, str]]: A list of messages formatted for the LLM.

    Example Usage:
        messages = assemble_messages('piecewise', 'This is a document text.')

    """
    return [
        {"role": "system", "content": summary_system_prompts[prompt_key]},
        {"role": "user", "content": document_text},
    ]


@beartype
async def async_get_summary_from_llm(
    texts: List[str],
    token_limit: int,
    llm_model: str,
    openai_endpoint: str,
    logger: LoggerType,
) -> Coroutine[None, None, Optional[str]]:
    """Asynchronously gets a summary from the LLM for given texts.

    Parameters
    ----------
        texts (List[str]): A list of text chunks to summarize.
        token_limit (int): The maximum number of tokens allowed in the response.
        llm_model (str): The model name to use for summarization.

    Returns
    -------
        Coroutine[None, None, Optional[str]]: The generated summary or None if the operation fails.

    Exceptions Raised:
        openai.BadRequestError: If the LLM conversation fails due to bad output.

    Example Usage:
        summary = await async_get_summary_from_llm(['text chunk 1', 'text chunk 2'], 128000, 'GPT-4o')

    """
    token_ctr = token_counters[llm_model]
    attempt = 0
    openai_client = AzureOpenAiApi(
        url=openai_endpoint, api_versions=AZURE_OPENAI_VERSIONS
    )
    for _ in trange(4, desc="remaining_attempts"):
        try:
            messages = assemble_messages(
                prompt_key="piecewise", document_text="\n".join(texts)
            )
            while True:
                conversation_token_count = token_ctr.count_tokens(
                    json.dumps(messages)
                )
                remaining_tokens = token_limit - conversation_token_count
                if remaining_tokens > 4096:
                    max_tokens = 4096
                else:
                    max_tokens = remaining_tokens
                response = (
                    await openai_client.infer.aio.chat.completions.create(
                        messages=messages,
                        model=llm_model,
                        max_tokens=max_tokens,
                    )
                )
                response_message = response.choices[0].message.content
                return response_message
        except Exception as e:
            logger.exception(
                f"Attempt # {attempt + 1} LLM conversation eventually failed. It likely ran out of tokens trying to fix bad output.",
                exc_info=e,
            )
        attempt += 1
    return None


@beartype
async def generate_all(
    batched_texts: Iterable[List[str]], 
    token_limit: int, 
    llm_model: str
) -> Coroutine[None, None, List[str]]:
    """Generates summaries for batches of texts.

    Parameters
    ----------
        batched_texts (Iterable[List[str]]): An iterable of text batches.
        token_limit (int): The maximum number of tokens allowed in the response.
        llm_model (str): The model name to use for summarization.

    Returns
    -------
        Coroutine[None, None, List[str]]: A list of generated summaries.

    Exceptions Raised:
        RuntimeError: If unable to complete summary generation due to LLM call failure.

    Example Usage:
        summaries = await generate_all(batched_texts, 128000, 'GPT-4o')

    """
    # entities = dict()
    # phrases = set()
    summaries = []
    for text_batch in tqdm(
        batched_texts, desc="generating summaries for batches"
    ):
        loop_result = await async_get_summary_from_llm(
            texts=text_batch, token_limit=token_limit, llm_model=llm_model
        )
        if loop_result is None:
            raise RuntimeError(
                "Unable to complete summary generation. LLM call failed"
            )
        # handle_result(result=loop_result)
        summaries.append(loop_result)

    return summaries  # , entities, phrases


@beartype
async def async_create_final_summary_from_list(
    texts: List[str],
    token_limit: int,
    openai_endpoint: str,
    llm_model: str = "GPT-4o",
) -> Coroutine[None, None, str]:
    """Creates a final summary from a list of summary texts.

    Parameters
    ----------
        texts (List[str]): A list of text summaries to combine.
        token_limit (int): The maximum number of tokens allowed in the response.
        llm_model (str): The model name to use for summarization.

    Returns
    -------
        Coroutine[None, None, str]: The final combined summary.

    Example Usage:
        final_summary = await async_create_final_summary_from_list(summaries, 128000, 'GPT-4o')

    """
    token_ctr = token_counters[llm_model]
    joined_texts = "\n".join(texts)
    messages = assemble_messages(
        prompt_key="final", document_text=joined_texts
    )
    conversation_token_count = token_ctr.count_tokens(json.dumps(messages))
    remaining_tokens = token_limit - conversation_token_count
    # print(f'{remaining_tokens} tokens remain for the response')
    if remaining_tokens > 4096:
        max_tokens = 4096
    else:
        max_tokens = remaining_tokens

    openai_client = AzureOpenAiApi(
        url=openai_endpoint, api_versions=AZURE_OPENAI_VERSIONS
    )
    response = await openai_client.infer.aio.chat.completions.create(
        messages=messages,
        model=llm_model,
        max_tokens=max_tokens,
        temperature=1.0,
    )
    response_message = response.choices[0].message.content
    return response_message


@beartype
def batch_by_token_length_maintaining_text_order(
    items: List[str],
    reserve_tokens_for_response: int = 0,
    tokens_in_prompt: int = 0,
    token_limit: int = 128000,
    token_model: str = "GPT-4o",
) -> Iterator[List[str]]:
    """Batches items by token length while maintaining text order.

    Parameters
    ----------
        items (List[str]): A list of text items to batch.
        reserve_tokens_for_response (int): Tokens reserved for the response.
        tokens_in_prompt (int): Tokens used in the prompt.
        token_limit (int): The maximum number of tokens allowed in a batch.
        token_model (str): The model name to use for token counting.

    Returns
    -------
        Iterator[List[str]]: An iterator over batches of text items.

    Example Usage:
        batched_texts = list(batch_by_token_length_maintaining_text_order(items, 1000, 500, 128000, 'GPT-4o'))

    """
    token_ctr: TokenCounter = token_counters[token_model]
    i: int = 0
    next_batch: List[str] = []
    next_batch_rough_token_sum: int = 0
    tokens_remaining: int = token_limit - (
        tokens_in_prompt + reserve_tokens_for_response
    )

    def size_check(next_item: str, next_item_token_count: int) -> bool:
        if (
            next_batch_rough_token_sum + next_item_token_count + 1
            >= tokens_remaining
        ):
            accurate_token_count = token_ctr.count_joined_tokens_iterable(
                next_batch + [next_item]
            )
            check_result = accurate_token_count > tokens_remaining
            # if not check_result:
            #     print("Accurate Calculation was lower than the token limit")
            return check_result
        else:
            return False

    for i in trange(len(items), desc="batching chunks"):
        item = items[i]
        item_token_count = token_ctr.count_tokens(item)

        # i += 1
        if size_check(item, item_token_count) and len(next_batch) > 0:
            completed_batch = next_batch
            next_batch = [item]
            next_batch_rough_token_sum = item_token_count
            yield completed_batch
        else:
            next_batch.append(item)
            next_batch_rough_token_sum += item_token_count
    yield next_batch


@beartype
async def generate_document_summary(
    filename: str,
    partition_key: str,
    file_id: str,
    raw_chunks: list[SearchIndexFileContentChunkDocument],
) -> SearchIndexFileSummaryChunkDocument:
    """Generates a document summary from raw chunks.

    Parameters
    ----------
        filename (str): The name of the file being summarized.
        partition_key (str): The ID of the conversation.
        raw_chunks (list[SearchIndexFileContentChunkDocument]): A list of raw document chunks.

    Returns
    -------
        SearchIndexFileSummaryChunkDocument: The generated summary document.

    Example Usage:
        raw_chunks = [SearchIndexFileContentChunkDocument(text="..."), ...]
        summary = await generate_document_summary("filename.txt", "partition_key", raw_chunks)

    """
    llm_model = "GPT-4o"
    token_ctr = token_counters["GPT-4o"]
    token_limit = 128000
    reserved_output_tokens = int(token_limit * 0.2)
    example_messages_without_user_content = assemble_messages(
        prompt_key="piecewise", document_text=""
    )
    example_as_json = json.dumps(example_messages_without_user_content)
    chunk_texts = [chunk.text for chunk in raw_chunks]
    batched_texts = list(
        batch_by_token_length_maintaining_text_order(
            items=chunk_texts,
            tokens_in_prompt=token_ctr.count_tokens(example_as_json),
            reserve_tokens_for_response=reserved_output_tokens,
            token_limit=token_limit,
        )
    )
    summaries: List[str] = await generate_all(
        batched_texts=batched_texts,
        llm_model=llm_model,
        token_limit=token_limit,
    )
    print("generating short summary")
    short_summary: str = await async_create_final_summary_from_list(
        texts=summaries, token_limit=token_limit, llm_model=llm_model
    )
    return SearchIndexFileSummaryChunkDocument.create_instance(
        text="\n".join(summaries),
        short_summary=short_summary,
        filename=filename,
        file_id=file_id,
        partition_key=partition_key,
        data_enrichment="",
        uuid=None,
        contentVector=None,
    )
