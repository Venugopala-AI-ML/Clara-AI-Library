from os import environ as env

import requests

endpoint = "http://localhost:5000/rag/api"
headers = {"Authorization": env.get("ID_TOKEN")}

def test_ingestion():
    json_data = {
        "index_partition_key": "string",
        "file_id": "some_id",
        "blob_config": {
            "endpoint": env.get("BLOB_ENDPOINT"),
            "source_blob_container": "test-rag-ingestion",
            "source_blob_path": "Impact of Quantum Computing on the IT Industry.pdf"
        },
        "search_config": {
            "endpoint": env.get("AI_SEARCH_ENDPOINT"),
            "index_name": "dev-index"
        },
        "chunking_config": {
            "chunk_by": "section"
        },
        "embedding_config": {
            "endpoint": env.get("LLM_ENDPOINT"),
            "deployment_name": "text-embedding-ada-002",
            "embedding_model_name": "text-embedding-ada-002"
        },
        "document_intelligence_config": {
            "endpoint": env.get("DI_ENDPOINT"),
            "model_id": "prebuilt-layout"
        }
    }
    response = requests.post(endpoint + "/ingestion", json=json_data, headers=headers)
    if response.status_code == 200:
        print(f"Request successful | Response: {response.json()}")
        assert True
    else:
        print(f"Request failed | Status: {response.status_code} | Response: {response.text}")
        assert False
