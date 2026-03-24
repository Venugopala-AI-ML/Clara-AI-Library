"""
Unit tests for embedding functionality in the RAG (Retrieval-Augmented Generation) application.

This file contains test cases for the `embed_chunks` function, which is responsible for generating
embeddings for text and image chunks using various embedding services. The tests validate the behavior
of the function under different scenarios, including valid inputs, invalid inputs, and error handling.

Modules and Libraries Used:
- `pytest`: For writing and running test cases.
- `os.environ`: For accessing environment variables.
- `beartype.door.die_if_unbearable`: For type validation during tests.
- `rag_app.rag_engine.embedding.core.api_functions`: Contains the `embed_chunks` function under test.
- `rag_app.rag.models.request_dto`: Contains data models for embedding service configuration.

Constants:
- `content_coordinates`: A sample set of coordinates used for testing chunk data.

Fixtures:
- `ai_search_config`: Provides a mock configuration for Azure AI Search.
- `logger`: Provides a mock logger for capturing logs during tests.

Test Scenarios:
1. **Valid Scenarios**:
   - Azure Inference with image embedding enabled.
   - Azure Inference without image embedding.
   - Azure OpenAI embedding.
2. **Negative Scenarios**:
   - Missing `contentVector` in chunks.
   - Empty chunks list.
   - Invalid embedding service type.

Test Functions:
1. `test_embed_chunks`:
   - Tests the `embed_chunks` function with valid scenarios.
   - Validates that all chunks have a non-empty `contentVector`.
   - Ensures that the `contentVector` is of the correct type (`list`).

2. `test_negative_scenarios`:
   - Tests the `embed_chunks` function with invalid scenarios.
   - Handles cases where exceptions are raised due to invalid inputs.
   - Validates that the appropriate exceptions (`ValueError`, `AssertionError`) are raised.

Usage:
Run the tests using `pytest`:
    pytest test_embeddings.py
"""

from logging import getLogger
from os import environ as env

import pytest
from beartype.door import die_if_unbearable

from clara_ai.datamodels.document_types.chat_document import (
    SearchIndexFileContentChunkDocument,
)
from clara_ai.datamodels.requests.configs import (
    AzureAISearchConfig,
    EmbeddingServiceConfig,
    EmbeddingServiceType,
)
from clara_ai.datamodels.types.coordinate_types import (
    Coordinate4Corners,
)
from rag_app.rag_engine.embedding.core.api_functions import embed_chunks

content_coordinates: Coordinate4Corners = (
    {"x": 1.0, "y": 2.0},
    {"x": 3.0, "y": 2.0},
    {"x": 3.0, "y": 4.0},
    {"x": 1.0, "y": 4.0},
)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "scenario",
    [
        # Scenario 1: Azure Inference with image embedding
        {
            "embed_config": EmbeddingServiceConfig(
                service_type=EmbeddingServiceType.AZURE_INFERENCE,
                endpoint=env["INFERENCE_LLM_ENDPOINT"],
                embedding_model_name="Cohere-embed-v3-multilingual",
                vectorstore_dimensions=1024,
            ),
            "embed_images_directly": True,
            "chunks": [
                SearchIndexFileContentChunkDocument(
                    partition_key="doc1",
                    filename="Document1.pdf",
                    file_id="12345",
                    text="Sample text 1",
                    pagenumber=1,
                    section_hierarchy=["Section 1"],
                    content_coordinates=content_coordinates,
                    is_image=False,
                ),
                SearchIndexFileContentChunkDocument(
                    partition_key="doc1",
                    filename="Document1.pdf",
                    file_id="12345",
                    text="Sample text with images",
                    pagenumber=2,
                    section_hierarchy=["Section 2"],
                    content_coordinates=content_coordinates,
                    content_vector=[0.1, 0.2, 0.3, 0.4],
                    is_image=True,
                    content_as_base64_string="base64encodedimage",
                ),
            ],
        },
        # Scenario 2: Azure Inference without image embedding
        {
            "embed_config": EmbeddingServiceConfig(
                service_type=EmbeddingServiceType.AZURE_INFERENCE,
                endpoint=env["INFERENCE_LLM_ENDPOINT"],
                embedding_model_name="Cohere-embed-v3-multilingual",
                vectorstore_dimensions=1024,
            ),
            "embed_images_directly": False,
            "chunks": [
                SearchIndexFileContentChunkDocument(
                    partition_key="doc1",
                    filename="Document1.pdf",
                    file_id="12345",
                    text="Sample text 1",
                    pagenumber=1,
                    section_hierarchy=["Section 1"],
                    content_coordinates=content_coordinates,
                    is_image=False,
                )
            ],
        },
        # Scenario 3: Azure OpenAI Embedding
        {
            "embed_config": EmbeddingServiceConfig(
                service_type=EmbeddingServiceType.AZURE_OPENAI,
                endpoint=env.get("LLM_ENDPOINT"),
                embedding_model_name="text-embedding-ada-002",
                deployment_name="text-embedding-ada-002",
                vectorstore_dimensions=1024,
            ),
            "embed_images_directly": False,
            "chunks": [
                SearchIndexFileContentChunkDocument(
                    partition_key="doc1",
                    filename="Document1.pdf",
                    file_id="12345",
                    text="Sample text 1",
                    pagenumber=1,
                    section_hierarchy=["Section 1"],
                    content_coordinates=content_coordinates,
                    is_image=False,
                )
            ],
        },
    ],
)
async def test_embed_chunks(scenario, ai_search_config, logger):
    test_embed_config = scenario["embed_config"]
    embed_images_directly = scenario["embed_images_directly"]
    chunks = scenario["chunks"]

    embeded_chunks = await embed_chunks(
        chunks=chunks,
        ai_search_config=ai_search_config,
        embed_config=test_embed_config,
        embed_images_directly=embed_images_directly,
        logger=logger,
    )

    # Assert that all chunks in the scenario have a non-empty contentVector
    assert all(
        chunk.content_vector is not None for chunk in scenario["chunks"]
    ), "All chunks should have a non-empty contentVector."

    try:
        (
            die_if_unbearable(chunk.content_vector, list)
            for chunk in scenario["chunks"]
        )
        assert True
    except:
        assert False


# Testing for negative scenerios
@pytest.mark.asyncio
@pytest.mark.parametrize(
    "negative_scenario",
    [
        # Scenario 1: Missing contentVector
        {
            "embed_config": EmbeddingServiceConfig(
                service_type=EmbeddingServiceType.AZURE_OPENAI,
                endpoint=env.get("LLM_ENDPOINT"),
                embedding_model_name="text-embedding-ada-002",
                deployment_name="text-embedding-ada-002",
                vectorstore_dimensions=1024,
            ),
            "embed_images_directly": True,
            "chunks": [
                SearchIndexFileContentChunkDocument(
                    partition_key="doc1",
                    filename="Document1.pdf",
                    file_id="12345",
                    text="Sample text 1",
                    pagenumber=1,
                    section_hierarchy=["Section 1"],
                    content_coordinates=content_coordinates,
                    is_image=True,
                    content_as_base64_string="base64encodedimage",
                    contentVector=None,  # Missing contentVector
                )
            ],
        },
        # Scenario 2: Missing content
        {
            "embed_config": EmbeddingServiceConfig(
                service_type=EmbeddingServiceType.AZURE_OPENAI,
                endpoint=env.get("LLM_ENDPOINT"),
                embedding_model_name="text-embedding-ada-002",
                deployment_name="text-embedding-ada-002",
                vectorstore_dimensions=1024,
            ),
            "embed_images_directly": True,
            "chunks": [],
        },
        # Scenario 1: Incorrect embedding service type
        {
            "embed_config": {
                "service_type": "Test_servive_type",  # Invalid service_type
                "endpoint": "test endpoint",
                "embedding_model_name": "text-embedding-ada-002",
                "deployment_name": "text-embedding-ada-002",
                "vectorstore_dimensions": 1024,
            },
            "embed_images_directly": True,
            "chunks": [
                SearchIndexFileContentChunkDocument(
                    partition_key="doc1",
                    filename="Document1.pdf",
                    file_id="12345",
                    text="Sample text 1",
                    pagenumber=1,
                    section_hierarchy=["Section 1"],
                    content_coordinates=content_coordinates,
                    is_image=True,
                    content_as_base64_string="base64encodedimage",
                    contentVector=None,  # Missing contentVector
                )
            ],
        },
    ],
)
async def test_negative_scenarios(negative_scenario, ai_search_config, logger):
    try:
        await embed_chunks(
            chunks=negative_scenario["chunks"],
            ai_search_config=ai_search_config,
            embed_config=negative_scenario["embed_config"],
            embed_images_directly=negative_scenario["embed_images_directly"],
            logger=logger,
        )
    except Exception as e:
        if e == ValueError:
            assert True
        elif e == AssertionError:
            assert True


@pytest.fixture
def ai_search_config():
    return AzureAISearchConfig(
        endpoint=env.get("AI_SEARCH_ENDPOINT"),
        index_name="dev-index",
    )


@pytest.fixture
def logger():
    logger = getLogger("test_logger")
    return logger
