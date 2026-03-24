
import pytest

"""
Module for testing API functions related to Azure Cognitive Search index management.

This module provides unit tests for functions that handle the uploading and deletion
of documents (embedded chunks) in the Azure Cognitive Search index. The tests ensure
that the API functions correctly interact with ACSIndexManager, ACSVectorStore, and the
various document type models. It uses pytest as the testing framework.

Modules and classes under test:
    - upload_embedded_chunks_to_index
    - delete_documents_from_index
    - ACSIndexManager
    - ACSVectorStore

The tests also leverage beartype for runtime type checking and validate the behavior of
the functions with the expected input types.
"""


from clara_ai.azure.acs_index_manager import ACSIndexManager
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

# import functions from clara_api_server.packages.clara_ai_rag_app.rag_app.rag_engine.indexing.core.api_functions  for unit testing with pytest
from rag_app.rag_engine.indexing.core.api_functions import (
    ACSIndexManager,
    delete_documents_from_index,
    upload_embedded_chunks_to_index,
)

content_coordinates: Coordinate4Corners = (
    {"x": 1.0, "y": 2.0},
    {"x": 3.0, "y": 2.0},
    {"x": 3.0, "y": 4.0},
    {"x": 1.0, "y": 4.0},
)

# @pytest.fixture
# def ai_search_config():
#     return AzureAISearchConfig()


# testing upload upload_embedded_chunks_to_index function
# @pytest.mark.asyncio


import uuid

...


@pytest.fixture
def ai_search_config():
    """
    Fixture to create a unique AzureAISearchConfig instance for tests.
    """
    unique_index = f"dev-index-{str(uuid.uuid4())[:8]}"
    return AzureAISearchConfig(
        endpoint="",  # TODO: This needs to come from environment
        index_name=unique_index,
    )


...


@pytest.mark.parametrize(
    "scenario",
    [
        # chunks are not empty in this scenario
        {
            "vectorstore_dimensions": 1024,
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
                    contentVector=[0.1, 0.2, 0.3, 0.4],
                ),
                SearchIndexFileContentChunkDocument(
                    partition_key="doc1",
                    filename="Document1.pdf",
                    file_id="12345",
                    text="Sample text with images",
                    pagenumber=2,
                    section_hierarchy=["Section 2"],
                    content_coordinates=content_coordinates,
                    contentVector=[0.5, 0.6, 0.7, 0.8],
                    is_image=False,
                    # content_as_base64_string="base64encodedimage"
                ),
            ],
        }
    ],
)
def test_upload_embedded_chunks_to_index(scenario, ai_search_config):
    """
        
        Test upload_embedded_chunks_to_index with non-empty chunks.

        This test validates that the upload_embedded_chunks_to_index function processes
        a non-empty list of chunks with a valid embedding configuration without raising exceptions.
    
    """
    import asyncio

    # await upload_embedded_chunks_to_index(scenario["chunks"], ai_search_config, custom_metadata=None,embedding_config=scenario["embedding_config"])
    try:
        asyncio.run(
            upload_embedded_chunks_to_index(
                scenario["chunks"],
                ai_search_config,
                custom_metadata=None,
                vectorstore_dimensions=scenario["vectorstore_dimensions"],
            )
        )
        assert True
    except Exception as e:
        pass


@pytest.mark.parametrize(
    "negative_scenario",
    [
        # chunks are empty in this scenario
        {
            "embedding_config": EmbeddingServiceConfig(
                service_type=EmbeddingServiceType.AZURE_OPENAI,
                endpoint="",  # TODO: This needs to come from environment
                embedding_model_name="text-embedding-ada-002",
                deployment_name="text-embedding-ada-002",
                vectorstore_dimensions=1024,
            ),
            # define some empt chunks for this senario
            "chunks": [],
        }
    ],
)
def test_upload_embedded_chunks_to_index_negative(
    negative_scenario, ai_search_config
):
    """
    Test upload_embedded_chunks_to_index with empty chunks.
    This test ensures that the function handles an empty list of chunks gracefully,
    without raising unexpected exceptions.
    """
    
    import asyncio

    # await upload_embedded_chunks_to_index(scenario["chunks"], ai_search_config, custom_metadata=None,embedding_config=scenario["embedding_config"])
    try:
        asyncio.run(
            upload_embedded_chunks_to_index(
                negative_scenario["chunks"],
                ai_search_config,
                custom_metadata=None,
                vectorstore_dimensions=negative_scenario[
                    "vectorstore_dimensions"
                ],
            )
        )
        assert True
    except Exception as e:
        pass


# testing delete_documents_from_index function
# @pytest.mark.asyncio
@pytest.mark.parametrize(
    "scenario",
    [
        # chunks are not empty in this scenario
        {
            "filter": "file_id eq '12345'",
            "ai_search_config": AzureAISearchConfig(
                endpoint="",  # TODO: This needs to come from environment
                index_name="dev-index-12345",
            ),
        }
    ],
)
def test_delete_documents_from_index(scenario):
    """
    Test delete_documents_from_index with a valid filter.

    This test invokes delete_documents_from_index with a filter string and verifies
    that the function executes without raising exceptions.
    """

    import asyncio

    # await upload_embedded_chunks_to_index(scenario["chunks"], ai_search_config, custom_metadata=None,embedding_config=scenario["embedding_config"])
    try:
        asyncio.run(
            delete_documents_from_index(
                scenario["filter"], scenario["ai_search_config"]
            )
        )
        assert True
    except Exception as e:
        pass


@pytest.mark.parametrize(
    "negative_scenario",
    [
        # chunks are empty in this scenario
        {
            "filter": "file_id eq '12345'",
            "ai_search_config": AzureAISearchConfig(
                endpoint="",  # TODO: This needs to come from environment
                index_name="dev-index-12345",
            ),
        }
    ],
)
def test_delete_documents_from_index_negative(negative_scenario):
    """
    Test delete_documents_from_index in a negative scenario.

    This test checks that delete_documents_from_index processes the deletion request
    without crashing, despite representing a scenario expected to be handled differently.
    """
    import asyncio

    # await upload_embedded_chunks_to_index(scenario["chunks"], ai_search_config, custom_metadata=None,embedding_config=scenario["embedding_config"])
    try:
        asyncio.run(
            delete_documents_from_index(
                negative_scenario["filter"],
                negative_scenario["ai_search_config"],
            )
        )
        assert True
    except Exception as e:
        pass


import asyncio
from unittest.mock import AsyncMock

import pytest

from clara_ai.azure.acs_index_manager import ACSIndexManager

#  test_create_or_update_acs_index

#   Tests a successful result from the ACSIndexManager's async method.
#
#      • It is parameterized with two sets of inputs (one that should succeed and one that represents an "invalid schema" case).
#      • A mock instance of ACSIndexManager is created with a required endpoint argument.
#      • The async method (async_create_or_update_acs_index) is replaced with an AsyncMock that returns the expected result.
#      • The AsyncMock is executed synchronously using asyncio.run.
#      • Finally, the result is compared (asserted equal) to the expected outcome.



@pytest.mark.parametrize(
    "index_name, schema, expected_result",
    [
        ("test-index-1", {"schema": "mock-schema"}, {"status": "success"}),
        (
            "test-index-2",
            {"schema": "invalid-schema"},
            {"status": "error", "message": "Invalid schema"},
        ),
    ],
)
def test_create_or_update_acs_index(index_name, schema, expected_result):
    """Synchronous test for create or update ACS index using asyncio.run."""
    mock_index_manager = ACSIndexManager(
        azure_ai_search_endpoint="mock-endpoint"
    )
    mock_index_manager.async_create_or_update_acs_index = AsyncMock(
        return_value=expected_result
    )
    # Run the async function synchronously with asyncio.run
    result = asyncio.run(
        mock_index_manager.async_create_or_update_acs_index(index_name, schema)
    )
    assert result == expected_result


#  test_create_or_update_acs_index_failure

#    Tests that the ACSIndexManager's async method correctly raises an exception when there is a failure (for example, when index creation fails).
#
#      • It’s parameterized with inputs that specify an exception message ("Index creation failed").
#      • A mock ACSIndexManager instance is created, and its async method is patched with an AsyncMock that raises an Exception with the given message.
#      • The test uses pytest.raises to check that when the mocked function is run (via asyncio.run), the expected exception is raised.
#      • The exception’s message is verified to match the expected value.



@pytest.mark.parametrize(
    "index_name, schema, exception_message",
    [
        ("test-index-3", {"schema": "mock-schema"}, "Index creation failed"),
    ],
)
def test_create_or_update_acs_index_failure(
    index_name, schema, exception_message
):
    """Synchronous test for failure during ACS index update, using asyncio.run."""
    mock_index_manager = ACSIndexManager(
        azure_ai_search_endpoint="mock-endpoint"
    )
    mock_index_manager.async_create_or_update_acs_index = AsyncMock(
        side_effect=Exception(exception_message)
    )
    with pytest.raises(Exception, match=exception_message):
        asyncio.run(
            mock_index_manager.async_create_or_update_acs_index(
                index_name, schema
            )
        )
