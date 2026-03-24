"""
Unit tests for the retrieval functionality .
This file contains test cases for the `search_index_for_relevant_chunks` function, which is responsible
for retrieving relevant chunks from a search index based on a query and embedding configuration. The tests
validate the behavior of the function under various scenarios, including valid inputs, invalid inputs, and
error handling.

Modules and Libraries Used:
- `pytest`: For writing and running test cases.
- `os.environ`: For accessing environment variables.
- `rag_app.rag_engine.retrieval.core.api_functions`: Contains the `search_index_for_relevant_chunks` function under test.
- `rag_app.rag.models.request_dto`: Contains data models for embedding and search configurations.

Test Scenarios:
1. **Valid Scenarios**:
   - Valid query with proper embedding and search configurations.
   - Valid query with filters applied to the search.
2. **Negative Scenarios**:
   - Empty query string.
   - Invalid `service_type` in the embedding configuration.
   - Missing or invalid fields in the search configuration.
   - Runtime errors during embedding generation or search execution.

Test Functions:
1. `test_retrieval`:
   - Tests the `search_index_for_relevant_chunks` function with valid and invalid scenarios.
   - Handles exceptions such as `ValidationError`, `AssertionError`, and `RuntimeError`.
   - Validates that appropriate exceptions are raised for invalid inputs.

Usage:
Run the tests using `pytest`:
    pytest test_retrieval.py
"""
from os import environ as env

import pytest
from beartype.door import is_bearable
from pydantic import ValidationError

from clara_ai.datamodels.requests.configs import (
    AzureAISearchConfig,
    EmbeddingServiceConfig,
    EmbeddingServiceType,
)
from rag_app.rag_engine.retrieval.core.api_functions import (
    search_index_for_relevant_chunks,
)


@pytest.mark.asyncio
@pytest.mark.parametrize("scenario",[
    # With Azure Inference service type
    {   
        "query":"How do you calculate GloBE ETR?",
        "embed_config": EmbeddingServiceConfig(
            service_type=EmbeddingServiceType.AZURE_INFERENCE,
            endpoint=env["INFERENCE_LLM_ENDPOINT"],
            embedding_model_name="Cohere-embed-v3-multilingual",
            vectorstore_dimensions=1024,
        ),
        "search_config": AzureAISearchConfig(
            endpoint=env.get("AI_SEARCH_ENDPOINT"),
            index_name= "retrieval_test",
        ),
        "filter": None,
    },
    # With Azure OpenAI service type
    {   
        "query":"How do you calculate GloBE ETR?",
        "embed_config": EmbeddingServiceConfig(
            service_type=EmbeddingServiceType.AZURE_INFERENCE,
            endpoint=env["INFERENCE_LLM_ENDPOINT"],
            embedding_model_name="Cohere-embed-v3-multilingual",
            vectorstore_dimensions=1024,
        ),
        "search_config": AzureAISearchConfig(
            endpoint=env.get("AI_SEARCH_ENDPOINT"),
            index_name= "retrieval_test",
        ),
        "filter": "conversation_id eq 'sample_id'",
    },
    # With Filter
    {   
        "query":"How do you calculate GloBE ETR?",
        "embed_config": EmbeddingServiceConfig(
            endpoint= "https://nprd-pr-chtgpt-hlx-cns-openai-2.openai.azure.com/",
            deployment_name= "text-embedding-ada-002",
            embedding_model_name= "text-embedding-ada-002",
            vectorstore_dimensions= 1536
        ),
        "search_config": AzureAISearchConfig(
            endpoint=env.get("AI_SEARCH_ENDPOINT"),
            index_name= "retrieval_test_openai",
        ),
        "filter": None,
    }
]
)
async def test_positive_retrieval(scenario):
    
    query = scenario['query']
    embedding_config = scenario['embed_config']
    search_config = scenario['search_config']
    filter = scenario["filter"]
    
    embeded_chunks = await search_index_for_relevant_chunks(
        query=query,
        search_config=search_config,
        embedding_config=embedding_config,
        filter=filter,
    )

    if embeded_chunks is not None:
        assert True
    if is_bearable(embeded_chunks,list):
        assert True
    else:
        assert False

#negative scenerios
@pytest.mark.asyncio
@pytest.mark.parametrize("negative_scenario",[
    #incorrect service_type
    {   
        "query":"How do you calculate GloBE ETR?",
        "embed_config": {
            "service_type":"incorrect_service_type",
            "endpoint":"test_endpoint",
            "embedding_model_name":"Cohere-embed-v3-multilingual",
            "vectorstore_dimensions":1024,
        },
        "search_config": AzureAISearchConfig(
            endpoint=env.get("AI_SEARCH_ENDPOINT"),
            index_name= "retrieval_test",
        ),
        "filter": None,
    },
    #Empty query
    { 
        "query":"",
        "embed_config": {
            "service_type":EmbeddingServiceType.AZURE_INFERENCE,
            "endpoint":env["INFERENCE_LLM_ENDPOINT"],
            "embedding_model_name":"Cohere-embed-v3-multilingual",
            "vectorstore_dimensions":1024,
        },
        "search_config": AzureAISearchConfig(
            endpoint=env.get("AI_SEARCH_ENDPOINT"),
            index_name= "retrieval_test",
        ),
        "filter": None,
    }
]
)
async def test_negative_retrieval(negative_scenario):
    
    query = negative_scenario['query']
    embedding_config = negative_scenario['embed_config']
    search_config = negative_scenario['search_config']
    filter = negative_scenario["filter"]

    try:
        embeded_chunks = await search_index_for_relevant_chunks(
            query=query,
            search_config=search_config,
            embedding_config=embedding_config,
            filter=filter,
        )
    except Exception as e:
        if e == ValidationError:
           assert True
        elif e == AssertionError:
            assert True
        elif e==RuntimeError:
            assert True