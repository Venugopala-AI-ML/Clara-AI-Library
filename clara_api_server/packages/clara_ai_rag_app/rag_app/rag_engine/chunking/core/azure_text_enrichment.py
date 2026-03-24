import copy
import functools
import itertools
import time

import requests
from azure.ai.textanalytics import (
    CategorizedEntity,
    DocumentError,
    ExtractKeyPhrasesAction,
    ExtractKeyPhrasesResult,
    RecognizeEntitiesAction,
    RecognizeEntitiesResult,
    TextAnalyticsClient,
)
from azure.core.exceptions import HttpResponseError
from azure.identity import DefaultAzureCredential
from beartype.typing import Any, Generator, Optional, Union

from clara_ai.api_utils.logging.ray_log_handler import RayLogHandler

logger, log_handler = RayLogHandler.get_handled_logger(fallback_name=__name__)


@functools.lru_cache
def get_detect_endpoint_url(endpoint: str) -> str:
    """Gets base endpoint url base from app configs and constructs the full url for using the language detect feature.

    Returns:
        str: complete URL to use to interact with laguage detection endpoint

    """
    return f"{endpoint}/detect?api-version=3.0"


@functools.lru_cache
def get_translate_endpoint_url(ai_multi_endpoint: str) -> str:
    """Gets base endpoint url base from app configs and constructs the full url for using the language translation feature.

    Returns:
        str: complete URL to use to interact with language translation endpoint

    """
    return f"{ai_multi_endpoint}/translate?api-version=3.0"


@functools.lru_cache
def get_enrich_endpoint_url(ai_multi_endpoint: str) -> str:
    """Gets base endpoint url base from app configs and constructs the full url for using the text analytics features.

    Returns:
        str: complete URL to use to interact with text analytics endpoint

    """
    return f"{ai_multi_endpoint}/language/:analyze-text?api-version=2024-11-01"


def call_endpoint_generic(
    headers: dict[str, str],
    url: str,
    payload: Any,
    params: Any = None,
    retries: int = 0,
    wait_time: int = 0,
) -> requests.Response:
    """Provide the shared logic of performing a post request with parameters and returning the response.

    Args:
        headers (dict[str, str]): headers to use for the request
        url (str): Url to send post request to
        payload (Any): data to use for the request
        params (Any, optional): Parameters to supply along with the data. Defaults to None.
        retries (int, optional): number of retries to attempt if response code indicates failure. Defaults to 0.
        wait_time (int, optional): time to wait between attempts in seconds. Defaults to 0.

    Raises:
        ValueError: for invalid values provided for wait time

    Returns:
        requests.Response: result of the post request

    """
    with requests.Session() as session:
        if not (isinstance(retries, int) and retries >= 0):
            raise ValueError("retries must be an int with a non-negative value")
        attempts_remaining = 1 + retries
        while attempts_remaining >= 0:
            response = session.post(url, headers=headers, json=payload, params=params)
            attempts_remaining -= 1
            if response.status_code == 200:
                break
            if wait_time > 0:
                time.sleep(wait_time)
        return response


def call_detect_endpoint(
    payload: Any, ai_multi_endpoint: str, ai_multi_key: str, retries: int = 0
) -> requests.Response:
    """Call the language detection endpoint.

    Args:
        payload (Any): input data formatted the way the endpoint expects
        retries (int, optional): Number of retries to attempt. Defaults to 0.

    Returns:
        requests.Response: response from endpoint

    """
    apiTranslateEndpoint = get_detect_endpoint_url(ai_multi_endpoint)
    headers = {
        "Ocp-Apim-Subscription-Key": ai_multi_key,
        "Content-type": "application/json",
        "Ocp-Apim-Subscription-Region": "eastus",
    }
    response = call_endpoint_generic(
        headers=headers, url=apiTranslateEndpoint, payload=payload, retries=retries
    )
    return response


def call_translate_endpoint(
    payload: Any,
    params: Any,
    ai_multi_endpoint: str,
    ai_multi_key: str,
    retries: int = 0,
) -> requests.Response:
    """This function calls the language translation endpoint

    Args:
        payload (Any): Input Data formatted as the endpoint expects
        params (Any): Parameters formatted as the endpoint expects
        retries (int, optional): Number of retries to attempt. Defaults to 0.

    Returns:
        requests.Response: [description]

    """
    apiTranslateEndpoint = get_translate_endpoint_url(ai_multi_endpoint)
    headers = {
        "Ocp-Apim-Subscription-Key": ai_multi_key,
        "Content-type": "application/json",
        "Ocp-Apim-Subscription-Region": "eastus",
    }
    response = call_endpoint_generic(
        headers=headers,
        params=params,
        url=apiTranslateEndpoint,
        payload=payload,
        retries=retries,
    )
    return response


def use_lang_detect_endpoint(
    chunk_list: list[dict[str, Any]],
    ai_multi_endpoint: str,
    ai_multi_key: str,
    
    retries=0,
) -> Optional[str]:
    """This function uses the language endpoint on a given input and returns the results.

    Args:
        chunk_list (list[dict[str, Any]]): List of chunks
        retries (int, optional): Number of retries to attempt. Defaults to 0.

    Returns:
        Optional[str]: detected language on success, None for failure.

    """
    logger.debug("use_lang_detect_endpoint - Starting language detection.")

    # for this one, collect all chunk data into one object to use as payload
    def construct_payload(chunk_list, character_limit=5000):
        text_content = "\n".join([x["text"] for x in chunk_list])
        data = [{"text": text_content[0:500]}]
        return data

    response = call_detect_endpoint(
        payload=construct_payload(chunk_list),
        ai_multi_endpoint=ai_multi_endpoint,
        ai_multi_key=ai_multi_key,
        retries=retries,
    )

    if response.status_code == 200:
        result = response.json()[0]["language"]
        logger.debug(f"use_lang_detect_endpoint - detected language of text is {result}.")
    else:
        logger.error(
            f"use_lang_detect_endpoint - Language Detect Failure: {response.content}"
        )
        result = None
    logger.debug("use_lang_detect_endpoint - language detection completed.")
    return result


def use_translation_endpoint(
    chunk_list: list[dict[str, Any]],
    detected_language: str,
    targetTranslationLanguage: str,
    ai_multi_endpoint: str,
    ai_multi_key: str,
    
    retries: int = 0,
) -> list[Optional[str]]:
    """This function uses the translation endpoint on a given input and returns the results.

    Args:
        chunk_list (list[dict[str, Any]]): List of chunks
        detected_language (str): language code indicating current language of the chunks
        targetTranslationLanguage (str): language code indicating desired language for output
        retries (int, optional): number of retries to attempt. Defaults to 0.

    Returns:
        list[Optional[str]]: For each input chunk, either the translation result for success, or None for failure.

    """
    logger.debug("use_translation_endpoint - Starting translation of chunks.")
    params = {"from": detected_language, "to": targetTranslationLanguage}
    translated_chunks = []
    for chunk in chunk_list:
        # for chunk in tqdm(chunk_list, desc="Translation"):
        data = [{"text": chunk["text"]}]
        response = call_translate_endpoint(
            payload=data,
            params=params,
            ai_multi_endpoint=ai_multi_endpoint,
            ai_multi_key=ai_multi_key,
            retries=retries,
        )
        if response.status_code == 200:
            translated_content = response.json()[0]["translations"][0]["text"]
            translated_chunks.append(translated_content)
        else:
            logger.error(
                f"use_translation_endpoint - Language Translation Failure: {response.content}"
            )
            translated_chunks.append(None)
    logger.debug("use_translation_endpoint - translation of chunks completed.")
    return translated_chunks


def call_enrichment_endpoint(
    func_kind: str,
    payload: Any,
    ai_multi_endpoint: str,
    ai_multi_key: str,
    add_model_params: Optional[dict[str, Any]] = None,
    retries: int = 0,
) -> requests.Response:
    """Calls the text analytics endpoint.

    Args:
        func_kind (str): specifies the function/method within the endpoint to apply.
        payload (Any): input data formatted the way the endpoint expects it
        add_model_params (Optional[dict[str, Any]], optional): Additional Model params. Defaults to None.
        retries (int, optional): number of retries when attempting to communicate with endpoint. Defaults to 0.

    Returns:
        requests.Response: response received from endpoint.

    """
    enrich_endpoint = get_enrich_endpoint_url(ai_multi_endpoint)
    headers = {
        "Ocp-Apim-Subscription-Key": ai_multi_key,
        "Content-type": "application/json",
        "Ocp-Apim-Subscription-Region": "eastus",
    }
    params = {"to": "en"}
    enrich_data = {
        "kind": func_kind,
        "parameters": {"modelVersion": "latest"},
        "analysisInput": {
            "documents": [{"id": "1", "language": "en", "text": payload}]
        },
    }
    if add_model_params is not None:
        for key, value in add_model_params.items():
            enrich_data["parameters"][key] = value
    response = call_endpoint_generic(
        headers=headers,
        params=params,
        url=enrich_endpoint,
        payload=enrich_data,
        retries=retries,
        wait_time=60,
    )
    return response


def get_headings_and_content_string(chunk: dict[str, Any]) -> str:
    """Combines headings by joining on newline and appends the text content to the end.

    Args:
        chunk (dict[str, Any]): The chunk to generate text for

    Returns:
        str: Generated text

    """
    return "\n".join(chunk["headings"] + [chunk["text"]])


def use_entity_detection_endpoint(
    chunk_list: list[dict[str, Any]],
    ai_multi_endpoint: str,
    ai_multi_key: str,
    
    retries: int = 0,
) -> Optional[list[list[dict[str, Any]]]]:
    """Apply entity detection endpoint to the chunks

    Args:
        chunk_list (list[dict[str, Any]]): input chunks
        retries (int, optional): number of retries for endpoint communication. Defaults to 0.

    Returns:
        Optional[list[list[dict[str, Any]]]]: List of Lists of detected entities, grouped by category

    """
    logger.debug("use_entity_detection_endpoint - Starting entity detection.")
    entity_detection_results = []
    for chunk in chunk_list:
        # for chunk in tqdm(chunk_list, desc="Entity Detection"):
        content_text = get_headings_and_content_string(chunk)
        response = call_enrichment_endpoint(
            func_kind="EntityRecognition",
            payload=content_text,
            ai_multi_endpoint=ai_multi_endpoint,
            ai_multi_key=ai_multi_key,
            retries=retries,
            add_model_params={
                "exclusionList": ["Number", "NumberRange", "Numeric", "Ordinal"]
            },
        )
        if response.status_code == 200:
            try:
                entities = response.json()["results"]["documents"][0]["entities"]
            except:
                entities = []
            entity_detection_results.append(entities)
        else:
            logger.error(
                f"use_entity_detection_endpoint - Entity Detection Failure: {response.content}"
            )
            return None
    logger.debug("use_entity_detection_endpoint - entity detection completed.")
    return entity_detection_results


def use_keyphrase_extraction_endpoint(
    chunk_list: list[dict[str, Any]],
    ai_multi_endpoint: str,
    ai_multi_key: str,
    
    retries: int = 0,
) -> Optional[list[list[str]]]:
    """Apply key phrase detection endpoint to the chunks

    Args:
        chunk_list (list[dict[str, Any]]): input chunks
        retries (int, optional): number of retires when communicating with endpoint. Defaults to 0.

    Returns:
        Optional[list[list[str]]]: extracted key phrases for each chunk.

    """
    logger.debug("use_keyphrase_extraction_endpoint - Starting key phrase extraction.")
    keyphrase_extraction_results = []
    for chunk in chunk_list:
        # for chunk in tqdm(chunk_list, desc="KeyPhrase Extraction"):
        content_text = get_headings_and_content_string(chunk)
        response = call_enrichment_endpoint(
            func_kind="KeyPhraseExtraction",
            payload=content_text,
            ai_multi_endpoint=ai_multi_endpoint,
            ai_multi_key=ai_multi_key,
            retries=retries,
        )
        if response.status_code == 200:
            try:
                key_phrases = response.json()["results"]["documents"][0]["keyPhrases"]
            except:
                key_phrases = []
            keyphrase_extraction_results.append(key_phrases)
        else:
            logger.error(
                f"use_keyphrase_extraction_endpoint - KeyPhrase Extraction Failure: {response.content}"
            )
            return None
    logger.debug("use_keyphrase_extraction_endpoint - key phrase extraction completed.")
    return keyphrase_extraction_results


def get_enrichment_from_client_for_texts(
    all_texts: list[str],
    endpoint: str,
    batch_size: int = 25,
    retries: int = 0,
) -> tuple[
    list[Optional[RecognizeEntitiesResult]], list[Optional[ExtractKeyPhrasesResult]]
]:
    """Use AI to create summary for get_enrichment_from_client_for_texts.

    Args:
        all_texts (list[str]): runs entity detection and keyphrase extraction process on texts in batches.
        endpoint (str): endpoint to use for the text analytics client.
        batch_size (int, optional): size of batches sent to azure. Defaults to 25.
        retries (int, optional): Number of retries. Defaults to 0.

    Raises:
        ValueError: if retries value is invalid.
        _http_error: If failures continue to occur beyond the retry limit.

    Returns:
        tuple[list[list[Optional[CategorizedEntity]]],list[list[Optional[str]]]]: detected entities lists and key phrase lists

    """
    with TextAnalyticsClient(endpoint, DefaultAzureCredential()) as text_analytics_client:
        if batch_size < 1 or batch_size > 25:
            raise ValueError("batch size must be between 1 and 25 (inclusive)")
        logger.info("get_enrichment_from_client_for_texts - Started")

        def batch_text_inputs(
            text_inputs: list[str], batch_size: int
        ) -> Generator[list[str], None, None]:
            """Yield batches of size 'batch_size' from the 'text_inputs' list.

            Args:
                text_inputs (list[str]): list of strings to batch
                batch_size (int): size of batch

            Yields:
                list[str]: a batch of target size or smaller (final batch)

            """
            it = iter(text_inputs)  # Convert the list into an iterator
            # Use islice to create batches of 'batch_size'
            yield from iter(
                lambda: list(itertools.islice(it, batch_size)), []
            )

        def perform_task_on_batch(
            texts: list[str],
            text_analytics_client: TextAnalyticsClient,
        ) -> tuple[list[list[str]], list[list[str]]]:
            """Use the sdk client object to carry out the analytics task on this batch of texts.

            Args:
                texts (list[str]): batch of text elements to be analyzed

            Returns:
                tuple[list[list[Optional[CategorizedEntity]]],list[list[Optional[str]]]]: tuple containing detected entities lists and key phrase lists.

            """
            analysis_actions = [RecognizeEntitiesAction(), ExtractKeyPhrasesAction()]
            result_poller = text_analytics_client.begin_analyze_actions(
                texts, analysis_actions, polling_interval=1
            )
            paged_result = result_poller.result()
            entities_results = []  # type: list[list[Optional[CategorizedEntity]]]
            keyphrases_results = []  # type: list[list[Optional[str]]]
            for result_item in paged_result:
                entities_result = result_item[0]  # type: RecognizeEntitiesResult
                keyphrases_result = result_item[1]  # type: ExtractKeyPhrasesResult

                if isinstance(entities_result, DocumentError):
                    logger.error(
                        f'"get_enrichment_from_client_for_texts - Recognize Entities Failure": {repr(DocumentError.error)}'
                    )
                    entities_results.append(None)
                else:
                    entities_results.append(entities_result.entities)
                if isinstance(keyphrases_result, DocumentError):
                    logger.error(
                        f"get_enrichment_from_client_for_texts - Extract Key Phrases Failure: {repr(DocumentError.error)}"
                    )
                    keyphrases_results.append(None)
                else:
                    keyphrases_results.append(keyphrases_result.key_phrases)
            return entities_results, keyphrases_results

        all_entities_results = []  # type: list[list[Optional[CategorizedEntity]]]
        all_keyphrases_results = []  # type: list[list[Optional[str]]]
        try:
            num_batches = len(all_texts) // batch_size + int(
                (len(all_texts) % batch_size) != 0
            )
            i = 0
            for text_batch in batch_text_inputs(all_texts, batch_size):
                logger.debug(
                    f"get_enrichment_from_client_for_texts - Batch {i + 1} of {num_batches}"
                )
                # for text_batch in tqdm(batch_text_inputs(all_texts, batch_size), total=num_batches, desc="Batched Chunk Enrichment"):
                remaining_attempts = 1 + retries
                while remaining_attempts:
                    logger.debug(
                        f"get_enrichment_from_client_for_texts - Attempts Remaining: {remaining_attempts}"
                    )
                    try:
                        logger.debug(
                            "get_enrichment_from_client_for_texts - Starting Async Task"
                        )
                        batch_entities_results, batch_keyphrases_results = (
                            perform_task_on_batch(text_batch, text_analytics_client)
                        )
                        logger.debug(
                            "get_enrichment_from_client_for_texts - Async Task Completed"
                        )
                        all_entities_results.extend(batch_entities_results)
                        all_keyphrases_results.extend(batch_keyphrases_results)
                        i += 1
                        break
                    except HttpResponseError as _http_error:
                        if remaining_attempts > 0:
                            logger.debug(
                                "get_enrichment_from_client_for_texts - Failed! Will retry in 1 min"
                            )
                            remaining_attempts - 1
                            time.sleep(60)
                            logger.debug("get_enrichment_from_client_for_texts - Retrying")
                        else:
                            raise _http_error
        except HttpResponseError as http_error:
            logger.error(
                f"get_enrichment_from_client_for_texts: HTTP Response Error {repr(http_error)}"
            )
            all_entities_results, all_keyphrases_results = None, None
        logger.info("get_enrichment_from_client_for_texts - Completed")
    return all_entities_results, all_keyphrases_results


def get_enrichment_from_client_for_text(
    text: str, retries: int = 0
) -> tuple[list[Optional[CategorizedEntity]], list[Optional[str]]]:
    """Analyze given text for detected entities and extracted key phrases

    Args:
        text (str): text to analyze
        retries (int, optional): Number of retries. Defaults to 0.

    Returns:
        tuple[list[Optional[CategorizedEntity]],list[Optional[str]]]: Tuple of detected entity results and extracted key phrases

    """
    entities_result, keyphrases_result = get_enrichment_from_client_for_texts(
        [text], retries=retries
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
    entities_list: list[CategorizedEntity], score_cutoff=0.0
) -> list[CategorizedEntity]:
    """Remove number based entities

    Args:
        entities_list (list[CategorizedEntity]): List of detected entities
        score_cutoff (float, optional): Confidence score cutoff. Items with scores below this will be removed. Defaults to 0.0.

    Returns:
        list[CategorizedEntity]: List of entities that have survived filtering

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
    ent_list: list[dict[str, Any]], score_cutoff: float = 0.0
) -> dict[str, dict[str, float]]:
    """AI is creating summary for restructure_entities

    Args:
        ent_list (list[dict[str,Any]]): entity list
        score_cutoff (float, optional): score cutoff. Defaults to 0.0.

    Raises:
        ValueError: if an invalid value is given for score_cutoff

    Returns:
        dict[str, dict[str, float]]: Entity values restructured into a nested dictionary. First key is category, second key is the entity value, inner value is the score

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
    entities_for_chunks: list[list[dict[str, Any]]], score_cutoff=0.0
) -> list[dict[str, dict[str, float]]]:
    """AI is creating summary for restructure_all_entities

    Args:
        entities_for_chunks (list[list[dict[str,Any]]]): entity lists detected in each chunk
        score_cutoff (float, optional): score cutoff. Defaults to 0.0.

    Returns:
        list[dict[str, dict[str, float]]]: List of results from restructure_entities on each chunk

    """
    result = []
    for item in entities_for_chunks:
        result.append(restructure_entities(item, score_cutoff=score_cutoff))
    return result


def generate_chunk_fields(
    i_entities: list[CategorizedEntity], i_keyphrases: list[str]
) -> dict[str, Any]:
    """Assemble results into a dictionary to be added to chunk

    Args:
        i_entities (list[CategorizedEntity]): List of entities for the ith chunk
        i_keyphrases (list[str]): list of key phrases for the ith chunk

    Returns:
        dict[str, Any]: key value pairs to be added to chunk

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
    entities: list[list[CategorizedEntity]], keyphrases: list[list[str]], i: int
) -> dict[str, Any]:
    """Convenience function handling the loop logic for ith element generating fields to add to each chunk

    Args:
        entities (list[list[CategorizedEntity]]): entity detection results for all chunks
        keyphrases (list[list[str]]): keyphrase extraction results for all chunks
        i (int): index to generate fields for

    Returns:
        dict[str, Any]: dictionary containing new fields as key/value pairs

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


def apply_text_enrichment_to_chunks_using_endpoints(
    chunk_list: list[dict[str, Any]],
    ai_multi_endpoint: str,
    ai_multi_key: str,
    retries: int = 0,
) -> list[dict[str, Any]]:
    """Carries out entity detection and key phrase extraction for a list of chunks using endpoints and requests functionality

    Args:
        chunk_list (list[dict[str, Any]]): list of chunks to analyze
        retries (int, optional): number of retries. Defaults to 0.

    Returns:
        list[dict[str, Any]]: resulting changed chunks

    """
    entities = use_entity_detection_endpoint(
        chunk_list,
        ai_multi_endpoint=ai_multi_endpoint,
        ai_multi_key=ai_multi_key,
        retries=retries,
    )
    keyphrases = use_keyphrase_extraction_endpoint(
        chunk_list, ai_multi_endpoint, ai_multi_key, retries=retries
    )
    for i in range(len(chunk_list)):
        new_fields = generate_chunk_fields_at_index(entities, keyphrases, i)
        chunk_list[i].update(new_fields)
    return chunk_list


def apply_text_enrichment_to_chunks_using_sdk(
    chunk_list: list[dict[str, Any]], endpoint: str, batch_size=25, retries=0
) -> list[dict[str, Any]]:
    """Carries out entity detection and key phrase extraction for a list of chunks using azure SDK text analytics client

    Args:
        chunk_list (list[dict[str, Any]]): list of chunks to analyze
        retries (int, optional): number of retries. Defaults to 0.

    Returns:
        list[dict[str, Any]]: resulting changed chunks

    """
    chunk_list_result = copy.deepcopy(chunk_list)
    entities, keyphrases = get_enrichment_from_client_for_texts(
        [x["text"] for x in chunk_list_result],
        endpoint=endpoint,
        batch_size=batch_size,
        retries=retries,
    )
    for i in range(len(chunk_list_result)):
        # for i in tqdm(range(len(chunk_list_result)), desc="Chunk Enrichment Post Processing"):
        new_fields = generate_chunk_fields_at_index(entities, keyphrases, i)
        chunk_list_result[i].update(new_fields)
    return chunk_list_result
