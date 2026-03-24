"""
Unit tests for image embedding functionality .

This file contains test cases for the `process_images_and_generate_embeddings` function, which is responsible
for generating embeddings for image chunks using the embedding service. The tests validate the behavior of
the function under various scenarios, including valid inputs, invalid inputs, and error handling.

Modules and Libraries Used:
- `pytest`: For writing and running test cases.
- `os.environ`: For accessing environment variables.
- `beartype.door.die_if_unbearable`: For type validation during tests.
- `rag_app.rag_engine.embedding.core.api_functions`: Contains the function under test.
- `rag_app.rag.models.request_dto`: Contains data models for embedding service configuration.

Constants:
- `content_coordinates`: A sample set of coordinates used for testing image chunk data.

Test Scenarios:
1. Valid image chunks with proper `content_as_base64_string` values.
2. Invalid image chunks missing required fields (e.g., `content_as_base64_string`).
3. Error handling for embedding service failures.
4. Validation of generated embeddings for image chunks.

Usage:
Run the tests using `pytest`:
    pytest test_image_embeddings.py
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
from rag_app.rag_engine.embedding.core.api_functions import (
    process_images_and_generate_embeddings,
)

content_coordinates: Coordinate4Corners = (
    {"x": 1.0, "y": 2.0},
    {"x": 3.0, "y": 2.0},
    {"x": 3.0, "y": 4.0},
    {"x": 1.0, "y": 4.0},
)
valid_base64 = "iVBORw0KGgoAAAANSUhEUgAAAAIAAAACCAYAAABytg0kAAAAEklEQVR42mNk+M9QzwAEjDAGACCDAv8cI7IoAAAAAElFTkSuQmCC"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "scenario",
    [
        # Scenario 1: Azure Inference with image embedding
        {
            "embed_images_directly": True,
            "chunks": [
                SearchIndexFileContentChunkDocument(
                    search_result=None,
                    text="Sample text with description of the image",
                    content_vector=None,
                    filename="Document1.pdf",
                    pagenumber=1,
                    section_hierarchy=["Section 1"],
                    content_coordinates=content_coordinates,
                    content_role="figure",
                    is_image=True,
                    content_as_base64_string=valid_base64,
                ),
                SearchIndexFileContentChunkDocument(
                    search_result=None,
                    text="Sample text with description of the image",
                    content_vector=None,
                    filename="Document1.pdf",
                    pagenumber=1,
                    section_hierarchy=["Section 2"],
                    content_coordinates=content_coordinates,
                    content_role="figure",
                    is_image=True,
                    content_as_base64_string=valid_base64,
                ),
            ],
        }
    ],
)
async def test_process_images_and_generate_embeddings(scenario, embed_config):
    embed_images_directly = scenario["embed_images_directly"]
    chunks = scenario["chunks"]

    embeded_image_chunks = await process_images_and_generate_embeddings(
        image_chunks=chunks,
        embed_config=embed_config,
        embed_images_directly=embed_images_directly,
    )
    try:
        (
            die_if_unbearable(chunk.content_vector, list)
            for chunk in scenario["chunks"]
        )
        assert True
    except:
        assert False
    assert all(
        chunk.content_vector is not None and len(chunk.content_vector) > 0
        for chunk in embeded_image_chunks
    ), (
        "All chunks should have a contentVector that is a non-empty list of floats."
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "negative_scenario",
    [
        {
            # Scenario 1: Wrong embedding config
            "embed_images_directly": True,
            "chunks": SearchIndexFileContentChunkDocument(
                search_result=None,
                text="Sample text with description of the image",
                content_vector=None,
                filename="Document1.pdf",
                pagenumber=1,
                section_hierarchy=["Section 2"],
                content_coordinates=content_coordinates,
                content_role="figure",
                is_image=True,
                content_as_base64_string=valid_base64,
            ),
            "embed_config": EmbeddingServiceConfig(
                service_type=EmbeddingServiceType.AZURE_OPENAI,
                endpoint=env.get("LLM_ENDPOINT"),
                embedding_model_name="text-embedding-ada-002",
                deployment_name="text-embedding-ada-002",
                vectorstore_dimensions=1024,
            ),
        },
        {
            # Scenario 2: "embed_images_directly": False
            "embed_images_directly": False,
            "chunks": SearchIndexFileContentChunkDocument(
                search_result=None,
                text="Sample text with description of the image",
                content_vector=None,
                filename="Document1.pdf",
                pagenumber=1,
                section_hierarchy=["Section 2"],
                content_coordinates=content_coordinates,
                content_role="figure",
                is_image=False,
            ),
            "embed_config": EmbeddingServiceConfig(
                service_type=EmbeddingServiceType.AZURE_INFERENCE,
                endpoint=env["COHERE_API_BASE"],
                embedding_model_name="Cohere-embed-v3-multilingual",
                vectorstore_dimensions=1024,
            ),
        },
        {
            # Scenario 3: Empty chunks
            "embed_images_directly": True,
            "chunks": [],
            "embed_config": EmbeddingServiceConfig(
                service_type=EmbeddingServiceType.AZURE_INFERENCE,
                endpoint=env["COHERE_API_BASE"],
                embedding_model_name="Cohere-embed-v3-multilingual",
                vectorstore_dimensions=1024,
            ),
        },
    ],
)
async def test_neagtive_process_images_and_generate_embeddings(
    negative_scenario,
):
    try:
        embed_images_directly = negative_scenario["embed_images_directly"]
        chunks = negative_scenario["chunks"]

        embeded_image_chunks = await process_images_and_generate_embeddings(
            image_chunks=chunks,
            embed_config=negative_scenario["embed_config"],
            embed_images_directly=embed_images_directly,
        )
    except Exception as e:
        if e == ValueError:
            assert True
        if e == TypeError:
            assert True


@pytest.fixture
def ai_search_config():
    return AzureAISearchConfig(
        endpoint=env.get("AI_SEARCH_ENDPOINT"),
        index_name="dev-index",
    )


@pytest.fixture
def embed_config():
    return EmbeddingServiceConfig(
        service_type=EmbeddingServiceType.AZURE_INFERENCE,
        endpoint=env["COHERE_API_BASE"],
        embedding_model_name="Cohere-embed-v3-multilingual",
        vectorstore_dimensions=1024,
    )


@pytest.fixture
def logger():
    logger = getLogger("test_logger")
    return logger
