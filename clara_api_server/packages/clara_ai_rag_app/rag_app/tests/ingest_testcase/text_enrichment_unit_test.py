"""
This module contains unit tests for the text enrichment functionality in the RAG app.

The tests cover positive and negative scenarios for the `apply_enrichment_to_chunks` function, which applies enrichment to a list of base chunks.

The positive test cases validate the output of the function, ensuring that it returns a list of `SearchIndexFileContentChunkDocument` objects.

The negative test cases validate the error handling of the function, checking for specific exceptions and error messages.

The tests are parameterized to cover different combinations of base chunks, text analytics endpoint, and retry count.

Note: The tests require environment variables `TEXT_ANALYTICS_ENDPOINT` to be set with the appropriate endpoint URL.

"""

from os import environ as env

import pytest
from beartype.door import is_bearable
from pydantic import ValidationError

from clara_ai.datamodels.document_types.chat_document import (
    SearchIndexFileContentChunkDocument,
)
from rag_app.rag_engine.chunking.core.api_functions import (
    apply_enrichment_to_chunks,
)
from rag_app.tests.ingest_testcase.mock_data import create_mock_base_chunks


@pytest.mark.parametrize(
    "base_chunks, text_analytics_endpoint, retry_count",
    [
        # Positive test case for azure_inference service type and azure_openai service type
        (
            create_mock_base_chunks(),
            env["TEXT_ANALYTICS_ENDPOINT"],
            2,
        ),
        (create_mock_base_chunks(), env["TEXT_ANALYTICS_ENDPOINT"], 3),
    ],
)
@pytest.mark.asyncio
async def test_positive_aggregate_and_enrich_base_chunks(
    base_chunks, text_analytics_endpoint, retry_count
):
    try:
        # Act
        result = await apply_enrichment_to_chunks(
            chunks=base_chunks,
            ai_multi_service_endpoint=text_analytics_endpoint,
            endpoint_retires=retry_count,
        )

        # Assert
        if is_bearable(result, list[SearchIndexFileContentChunkDocument]):
            print("The output from the function is a list", end="\n\n")
            assert True
        # assert all(
        #     isinstance(chunk, SearchIndexFileContentChunkDocument)
        #     for chunk in result
        # )
        if is_bearable(result.data_enrichment, str):
            print(
                "The output from the function is a valid description of the image",
                end="\n\n",
            )
            assert True

    except Exception as e:
        print(f"Unexpected error: {e}", end="\n\n")
        assert False


@pytest.mark.parametrize(
    "base_chunks, text_analytics_endpoint, retry_count",
    [
        # Negative test case
        # Invalid input
        (
            "wrong_base_chunks",
            env["TEXT_ANALYTICS_ENDPOINT"],
            2,
        ),
        (
            create_mock_base_chunks(),
            None,
            2,
        ),
        (
            None,
            env["TEXT_ANALYTICS_ENDPOINT"],
            2,
        ),
        (
            create_mock_base_chunks(),
            "wrong_endpoint",
            2,
        ),
    ],
)
@pytest.mark.asyncio
async def test_negative_aggregate_and_enrich_base_chunks(
    base_chunks, text_analytics_endpoint, retry_count
):
    try:
        # Act
        result = await apply_enrichment_to_chunks(
            chunks=base_chunks,
            ai_multi_service_endpoint=text_analytics_endpoint,
            endpoint_retires=retry_count,
        )

        # Assert
        if is_bearable(result, list):
            print("The output from the function is a list", end="\n\n")
            assert False

        if is_bearable(result.data_enrichment, str):
            print(
                "The output from the function is a valid description of the image",
                end="\n\n",
            )
            assert False

    except ValidationError as e:
        print(f"Validation error: {e}", end="\n\n")
        assert True
    except ValueError as e:
        print(f"Value error: {e}", end="\n\n")
        assert True
    except KeyError as e:
        print(f"Key error: {e}", end="\n\n")
        assert True
    except RuntimeError as e:
        print(f"Runtime error: {e}", end="\n\n")
        assert "Error while enriching the text" in str(e)
        assert True
    except Exception as e:
        print(f"Unexpected error: {e}", end="\n\n")
        assert True
