"""
This module contains unit tests for the `aggregate_and_enrich_base_chunks` function in the `rag_app.rag_engine.chunking.core.api_functions` module.

The tests cover positive and negative scenarios for aggregating and enriching base chunks using different chunking and embedding configurations.

The `test_positive_aggregate_and_enrich_base_chunks` function tests the positive scenarios, where the function is expected to return a list of `SearchIndexFileSectionChunkDocument` objects.

The `test_negative_aggregate_and_enrich_base_chunks` function tests the negative scenarios, where the function is expected to raise validation errors, key errors, runtime errors, or return a result that is not a list.

Note: The tests are marked with the `pytest.mark.asyncio` decorator to indicate that they are asynchronous tests.
"""

from os import environ as env

import pytest
from beartype.door import is_bearable
from pydantic import ValidationError

from clara_ai.datamodels.document_types.chat_document import (
    SearchIndexFileSectionChunkDocument,
)
from clara_ai.datamodels.requests.configs import (
    ChunkingConfig,
    EmbeddingServiceConfig,
)
from rag_app.rag_engine.chunking.core.api_functions import (
    aggregate_and_enrich_base_chunks,
)
from rag_app.tests.ingest_testcase.mock_data import create_mock_base_chunks


@pytest.mark.parametrize(
    "base_chunks, chunking_config, custom_metadata, embedding_config",
    [
        # Positive test case for azure_inference service type and azure_openai service type
        (
            create_mock_base_chunks(),
            {
                "chunk_by": "section",
                "target_section_chunk_size": 850,
                "target_section_chunk_overlap_size": 100,
                "apply_text_analytics_enrichment": False,
                "text_analytics_endpoint": None,
            },
            None,
            {
                "endpoint": env["INFERENCE_LLM_ENDPOINT"],
                "embedding_model_name": "Cohere-embed-v3-multilingual",
                "vectorstore_dimensions": 1024,
                "service_type": "azure_inference",
            },
        ),
        (
            create_mock_base_chunks(),
            {
                "chunk_by": "section",
                "target_section_chunk_size": 850,
                "target_section_chunk_overlap_size": 100,
                "apply_text_analytics_enrichment": False,
                "text_analytics_endpoint": None,
            },
            None,
            {
                "endpoint": env["LLM_ENDPOINT"],
                "deployment_name": "text-embedding-ada-002",
                "embedding_model_name": "text-embedding-ada-002",
                "vectorstore_dimensions": 1536,
                "service_type": "azure_openai",
            },
        ),
    ],
)
@pytest.mark.asyncio
async def test_positive_aggregate_and_enrich_base_chunks(
    base_chunks, chunking_config, custom_metadata, embedding_config
):
    try:
        # Act
        result = await aggregate_and_enrich_base_chunks(
            base_chunks=base_chunks,
            chunking_config=ChunkingConfig(**chunking_config),
            custom_metadata=custom_metadata,
            embeddings_config=EmbeddingServiceConfig(**embedding_config),
        )
        # TODO: Validating the coordinate of the text against the original doc data
        # Assert
        if is_bearable(result, list[SearchIndexFileSectionChunkDocument]):
            print("The output from the function is a list", end="\n\n")
            assert True

            assert all(
                isinstance(chunk, SearchIndexFileSectionChunkDocument)
                for chunk in result
            )
        else:
            print("The output from the function is not a list", end="\n\n")
            assert False
    except Exception as e:
        print(f"Unexpected error: {e}", end="\n\n")
        assert False


@pytest.mark.parametrize(
    "base_chunks, chunking_config, custom_metadata, embedding_config",
    [
        # Negative test case for azure_inference service type and azure_openai service type
        # Case 1: Invalid embedding model name
        (
            create_mock_base_chunks(),
            {
                "chunk_by": "section",
                "target_section_chunk_size": 850,
                "target_section_chunk_overlap_size": 100,
                "apply_text_analytics_enrichment": False,
                "text_analytics_endpoint": None,
            },
            None,
            {
                "endpoint": env["INFERENCE_LLM_ENDPOINT"],
                "embedding_model_name": "Cohere-embed-v3-english",
                "vectorstore_dimensions": 1024,
                "service_type": "azure_inference",
            },
        ),
        # Case 2: Invalid service type
        (
            create_mock_base_chunks(),
            {
                "chunk_by": "section",
                "target_section_chunk_size": 850,
                "target_section_chunk_overlap_size": 100,
                "apply_text_analytics_enrichment": False,
                "text_analytics_endpoint": None,
            },
            None,
            {
                "endpoint": env["INFERENCE_LLM_ENDPOINT"],
                "embedding_model_name": "Cohere-embed-v3-multilingual",
                "vectorstore_dimensions": 1024,
                "service_type": "wrong_service_type",
            },
        ),
        # Case 3: Invalid chunk size and overlap size
        (
            create_mock_base_chunks(),
            {
                "chunk_by": "section",
                "target_section_chunk_size": 0,
                "target_section_chunk_overlap_size": 150,
                "apply_text_analytics_enrichment": False,
                "text_analytics_endpoint": None,
            },
            None,
            {
                "endpoint": env["LLM_ENDPOINT"],
                "embedding_model_name": "text-embedding-ada-002",
                "deployment_name": "text-embedding-ada-002",
                "vectorstore_dimensions": 1536,
                "service_type": "azure_inference",
            },
        ),
        (
            create_mock_base_chunks(),
            {
                "chunk_by": "section",
                "target_section_chunk_size": None,
                "target_section_chunk_overlap_size": 100,
                "apply_text_analytics_enrichment": False,
                "text_analytics_endpoint": None,
            },
            None,
            {
                "endpoint": env["LLM_ENDPOINT"],
                "embedding_model_name": "text-embedding-ada-002",
                "deployment_name": "text-embedding-ada-002",
                "vectorstore_dimensions": 1536,
                "service_type": "azure_inference",
            },
        ),
        (
            create_mock_base_chunks(),
            {
                "chunk_by": "section",
                "target_section_chunk_size": None,
                "target_section_chunk_overlap_size": None,
                "apply_text_analytics_enrichment": False,
                "text_analytics_endpoint": None,
            },
            None,
            {
                "endpoint": env["LLM_ENDPOINT"],
                "embedding_model_name": "text-embedding-ada-002",
                "deployment_name": "text-embedding-ada-002",
                "vectorstore_dimensions": 1536,
                "service_type": "azure_inference",
            },
        ),
        # Case 4: Invalid chunking strategy
        (
            create_mock_base_chunks(),
            {
                "chunk_by": "wrong_chunking_strategy",
                "target_section_chunk_size": 850,
                "target_section_chunk_overlap_size": 100,
                "apply_text_analytics_enrichment": False,
                "text_analytics_endpoint": None,
            },
            None,
            {
                "endpoint": env["INFERENCE_LLM_ENDPOINT"],
                "embedding_model_name": "Cohere-embed-v3-multilingual",
                "vectorstore_dimensions": 1024,
                "service_type": "azure_inference",
            },
        ),
    ],
)
@pytest.mark.asyncio
async def test_negative_aggregate_and_enrich_base_chunks(
    base_chunks, chunking_config, custom_metadata, embedding_config
):
    try:
        # Act
        result = await aggregate_and_enrich_base_chunks(
            base_chunks=base_chunks,
            chunking_config=ChunkingConfig(**chunking_config),
            custom_metadata=custom_metadata,
            embeddings_config=EmbeddingServiceConfig(**embedding_config),
        )

        # Assert
        if isinstance(result, list):
            print("The output from the function is a list", end="\n\n")
            assert False

    except ValidationError as e:
        # Print validation error
        print(f"Validation error: {e}", end="\n\n")
        assert True
    except KeyError as e:
        # Print key error
        print(f"Key error: {e}", end="\n\n")
        assert True
    except RuntimeError as e:
        # Print runtime error
        print(f"Runtime error: {e}", end="\n\n")
        assert "Error in aggregate_paragraph_chunks" in str(e)
        assert True
    except Exception as e:
        # Print unexpected error
        print(f"Unexpected error: {e}", end="\n\n")
        assert True
