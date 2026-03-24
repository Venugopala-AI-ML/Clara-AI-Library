import itertools
import time
from typing import Any, Dict, Generator, List, Optional, Tuple, Union

from azure.ai.textanalytics import (
    CategorizedEntity,
    DocumentError,
    ExtractKeyPhrasesAction,
    ExtractKeyPhrasesResult,
    RecognizeEntitiesAction,
    RecognizeEntitiesResult,
    TextAnalyticsClient,
)
from azure.core.credentials import AzureKeyCredential
from azure.core.exceptions import HttpResponseError

from agents_apis.configs.logging_config import logger as log


def get_text_analytics_client(
    multi_service_account_endpoint, multi_service_account_key
):
    return TextAnalyticsClient(
        multi_service_account_endpoint, AzureKeyCredential(multi_service_account_key)
    )


def get_enrichment_from_client_for_texts(
    text_analytics_client, all_texts: List[str], batch_size: int = 25, retries: int = 0
) -> Tuple[
    List[Optional[RecognizeEntitiesResult]], List[Optional[ExtractKeyPhrasesResult]]
]:
    """AI is creating summary for get_enrichment_from_client_for_texts

    Args:
        all_texts (List[str]): runs entity detection and keyphrase extraction process on texts in batches.
        batch_size (int, optional): size of batches sent to azure. Defaults to 25.
        retries (int, optional): Number of retries. Defaults to 0.

    Raises:
        ValueError: if retries value is invalid.
        _http_error: If failures continue to occur beyond the retry limit.

    Returns:
        Tuple[List[List[Optional[CategorizedEntity]]],List[List[Optional[str]]]]: detected entities lists and key phrase lists
    """
    if batch_size < 1 or batch_size > 25:
        raise ValueError(f"batch size must be between 1 and 25 (inclusive)")
    log.info(f"get_enrichment_from_client_for_texts - Started")

    def batch_text_inputs(
        text_inputs: List[str], batch_size: int
    ) -> Generator[List[str], None, None]:
        """Yield batches of size 'batch_size' from the 'text_inputs' list.

        Args:
            text_inputs (List[str]): list of strings to batch
            batch_size (int): size of batch

        Yields:
            List[str]: a batch of target size or smaller (final batch)
        """
        it = iter(text_inputs)  # Convert the list into an iterator
        # Use islice to create batches of 'batch_size'
        for batch in iter(lambda: list(itertools.islice(it, batch_size)), []):
            yield batch

    def perform_task_on_batch(
        text_analytics_client,
        texts: List[str],
    ) -> Tuple[List[List[str]], List[List[str]]]:
        """Use the sdk client object to carry out the analytics task on this batch of texts

        Args:
            texts (List[str]): batch of text elements to be analyzed

        Returns:
            Tuple[List[List[Optional[CategorizedEntity]]],List[List[Optional[str]]]]: tuple containing detected entities lists and key phrase lists.
        """
        analysis_actions = [RecognizeEntitiesAction(), ExtractKeyPhrasesAction()]
        result_poller = text_analytics_client.begin_analyze_actions(
            texts, analysis_actions, polling_interval=1
        )
        paged_result = result_poller.result()
        entities_results = []  # type: List[List[Optional[CategorizedEntity]]]
        keyphrases_results = []  # type: List[List[Optional[str]]]
        for result_item in paged_result:
            entities_result = result_item[0]  # type: RecognizeEntitiesResult
            keyphrases_result = result_item[1]  # type: ExtractKeyPhrasesResult

            if isinstance(entities_result, DocumentError):
                log.error(
                    f'"get_enrichment_from_client_for_texts - Recognize Entities Failure": {repr(DocumentError.error)}'
                )
                entities_results.append(None)
            else:
                entities_results.append(entities_result.entities)
            if isinstance(keyphrases_result, DocumentError):
                log.error(
                    f"get_enrichment_from_client_for_texts - Extract Key Phrases Failure: {repr(DocumentError.error)}"
                )
                keyphrases_results.append(None)
            else:
                keyphrases_results.append(keyphrases_result.key_phrases)
        return entities_results, keyphrases_results

    all_entities_results = []  # type: List[List[Optional[CategorizedEntity]]]
    all_keyphrases_results = []  # type: List[List[Optional[str]]]
    try:
        num_batches = len(all_texts) // batch_size + int(
            (len(all_texts) % batch_size) != 0
        )
        i = 0
        for text_batch in batch_text_inputs(all_texts, batch_size):
            log.debug(
                f"get_enrichment_from_client_for_texts - Batch {i+1} of {num_batches}"
            )
            # for text_batch in tqdm(batch_text_inputs(all_texts, batch_size), total=num_batches, desc="Batched Chunk Enrichment"):
            remaining_attempts = 1 + retries
            while remaining_attempts:
                log.debug(
                    f"get_enrichment_from_client_for_texts - Attempts Remaining: {remaining_attempts}"
                )
                try:
                    log.debug(
                        f"get_enrichment_from_client_for_texts - Starting Async Task"
                    )
                    batch_entities_results, batch_keyphrases_results = (
                        perform_task_on_batch(text_analytics_client, text_batch)
                    )
                    log.debug(
                        f"get_enrichment_from_client_for_texts - Async Task Completed"
                    )
                    all_entities_results.extend(batch_entities_results)
                    all_keyphrases_results.extend(batch_keyphrases_results)
                    i += 1
                    break
                except HttpResponseError as _http_error:
                    if remaining_attempts > 0:
                        log.debug(
                            f"get_enrichment_from_client_for_texts - Failed! Will retry in 1 min"
                        )
                        remaining_attempts - 1
                        time.sleep(60)
                        log.debug(f"get_enrichment_from_client_for_texts - Retrying")
                    else:
                        raise _http_error
    except HttpResponseError as http_error:
        log.error(
            f"get_enrichment_from_client_for_texts: HTTP Response Error {repr(http_error)}"
        )
        all_entities_results, all_keyphrases_results = None, None
    log.info(f"get_enrichment_from_client_for_texts - Completed")
    return all_entities_results, all_keyphrases_results


def get_enrichment_from_client_for_text(
    text_analytics_client, text: str, retries: int = 0
) -> Tuple[List[Optional[CategorizedEntity]], List[Optional[str]]]:
    """Analyze given text for detected entities and extracted key phrases

    Args:
        text (str): text to analyze
        retries (int, optional): Number of retries. Defaults to 0.

    Returns:
        Tuple[List[Optional[CategorizedEntity]],List[Optional[str]]]: Tuple of detected entity results and extracted key phrases
    """
    entities_result, keyphrases_result = get_enrichment_from_client_for_texts(
        text_analytics_client, [text], retries=retries
    )
    if entities_result is None:
        entities_output = None
    else:
        entities_output = entities_result[0]
    if keyphrases_result is None:
        keyphrases_output = None
    else:
        keyphrases_output = keyphrases_result[0]
    return entities_output, keyphrases_output


def filter_entities(
    entities_list: List[CategorizedEntity], score_cutoff=0.0
) -> List[CategorizedEntity]:
    """Remove number based entities

    Args:
        entities_list (List[CategorizedEntity]): List of detected entities
        score_cutoff (float, optional): Confidence score cutoff. Items with scores below this will be removed. Defaults to 0.0.

    Returns:
        List[CategorizedEntity]: List of entities that have survived filtering
    """
    result = []
    category_blacklist = {"Number", "NumberRange", "Numeric", "Ordinal", "Quantity"}
    for item in entities_list:
        category = item["category"]
        if category in category_blacklist:
            continue
        if "subcategory" in item:
            subcategory = item["subcategory"]
            if subcategory in category_blacklist:
                continue
        if "confidence_score" in item:
            score = item["confidence_score"]
        elif "confidenceScore" in item:
            score = item["confidenceScore"]
        else:
            score = 0.0
        if score < score_cutoff:
            continue
        result.append(item)
    return result


def restructure_entities(
    ent_list: List[Dict[str, Any]], score_cutoff: float = 0.0
) -> Dict[str, Dict[str, float]]:
    """AI is creating summary for restructure_entities

    Args:
        ent_list (List[Dict[str,Any]]): entity list
        score_cutoff (float, optional): score cutoff. Defaults to 0.0.

    Raises:
        ValueError: if an invalid value is given for score_cutoff

    Returns:
        Dict[str, Dict[str, float]]: Entity values restructured into a nested dictionary. First key is category, second key is the entity value, inner value is the score
    """
    if not isinstance(score_cutoff, Union[int, float]):
        raise ValueError(
            f"score cutoff must be a number. received value: '{score_cutoff}'"
        )
    result = dict()
    for item in ent_list:
        category = item["category"]
        if "confidence_score" in item:
            score = item["confidence_score"]
        elif "confidenceScore" in item:
            score = item["confidenceScore"]
        else:
            score = 0.0
        text = item["text"]
        if category not in result:
            result[category] = dict()
        if text not in result[category]:
            result[category][text] = score
        else:
            result[category][text] = max(score, result[category][text])
    return result


def restructure_all_entities(
    entities_for_chunks: List[List[Dict[str, Any]]], score_cutoff=0.0
) -> List[Dict[str, Dict[str, float]]]:
    """AI is creating summary for restructure_all_entities

    Args:
        entities_for_chunks (List[List[Dict[str,Any]]]): entity lists detected in each chunk
        score_cutoff (float, optional): score cutoff. Defaults to 0.0.

    Returns:
        List[Dict[str, Dict[str, float]]]: List of results from restructure_entities on each chunk
    """
    result = []
    for item in entities_for_chunks:
        result.append(restructure_entities(item, score_cutoff=score_cutoff))
    return result


def generate_chunk_fields(
    i_entities: List[CategorizedEntity], i_keyphrases: List[str]
) -> Dict[str, Any]:
    """Assemble results into a dictionary to be added to chunk

    Args:
        i_entities (List[CategorizedEntity]): List of entities for the ith chunk
        i_keyphrases (List[str]): list of key phrases for the ith chunk

    Returns:
        Dict[str, Any]: key value pairs to be added to chunk
    """
    use_text = []
    _i_chunk = dict()
    filtered_i_entities = filter_entities(i_entities)
    if i_entities is not None:
        grouped_entities = restructure_entities(filtered_i_entities)
        _i_chunk["detected_entities"] = grouped_entities
        entity_group_texts = []
        for key, value in grouped_entities.items():
            entity_group_texts.append(f"{key}:[{', '.join(value.keys())}]")
        entities_text = f"Detected Entities: {'; '.join(entity_group_texts)}"
        use_text.append(entities_text)
    else:
        _i_chunk["detected_entities"] = None
    if i_keyphrases is not None:
        _i_chunk["key_phrases"] = i_keyphrases
        keyphrases_text = f"Detected Key Phrases: [{'; '.join(i_keyphrases)}]"
        use_text.append(keyphrases_text)
    else:
        _i_chunk["key_phrases"] = None
    _i_chunk["data_enrichment"] = "; ".join(use_text)
    return _i_chunk


def generate_chunk_fields_at_index(
    entities: List[List[CategorizedEntity]], keyphrases: List[List[str]], i: int
) -> Dict[str, Any]:
    """convenience function handling the loop logic for ith element generating fields to add to each chunk

    Args:
        entities (List[List[CategorizedEntity]]): entity detection results for all chunks
        keyphrases (List[List[str]]): keyphrase extraction results for all chunks
        i (int): index to generate fields for

    Returns:
        Dict[str, Any]: dictionary containing new fields as key/value pairs
    """
    if entities is not None:
        i_entities = entities[i]
    else:
        i_entities = None
    if keyphrases is not None:
        i_keyphrases = keyphrases[i]
    else:
        i_keyphrases = None
    return generate_chunk_fields(i_entities, i_keyphrases)


def apply_text_enrichment_to_chunks_using_sdk(
    text_analytics_client, chunk_list: List[Dict[str, Any]], batch_size=25, retries=0
) -> List[Dict[str, Any]]:
    """Carries out entity detection and key phrase extraction for a list of chunks using azure SDK text analytics client

    Args:
        chunk_list (List[Dict[str, Any]]): list of chunks to analyze
        retries (int, optional): number of retries. Defaults to 0.

    Returns:
        List[Dict[str, Any]]: resulting changed chunks
    """
    entities, keyphrases = get_enrichment_from_client_for_texts(
        text_analytics_client,
        [x["text"] for x in chunk_list],
        batch_size=batch_size,
        retries=retries,
    )
    for i in range(len(chunk_list)):
        # for i in tqdm(range(len(chunk_list)), desc="Chunk Enrichment Post Processing"):
        new_fields = generate_chunk_fields_at_index(entities, keyphrases, i)
        chunk_list[i].update(new_fields)
    return chunk_list
