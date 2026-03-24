import pytest

# @pytest.fixture(scope="module")
# def auth_token() -> str:
#     return input("Enter authentication token for this module: ")


@pytest.fixture(scope="module", autouse=True)
def set_up_ray_serve() -> None:
    """Set up Ray Serve for testing."""
    import ipaddress

    from clara_ai.api_utils.cli_utils.ray_main import (
        ray_main_setup,
        ray_main_teardown,
    )
    from clara_api_deployments.rag_app.app import rag_app
    ray_main_setup(
        host=ipaddress.ip_address("0.0.0.0"),
        port=5000,
        dash_host=ipaddress.ip_address("0.0.0.0"),
        dash_port=8265,
        apps=[
            (
                rag_app[0],
                "rag_app",
                rag_app[1],
            ),
        ],
        pytest_fixture_mode=True
    )
    yield
    ray_main_teardown(pytest_mode=True)


@pytest.mark.parametrize(
        "test_with_remote_worker", [False, True]
)
def test_health(test_with_remote_worker):
    from urlpath import URL

    base = URL("http://localhost:5000")
    base_rag = base / "rag" / "status"
    health = base_rag / "health-check"
    # headers = {"Authorization": auth_token}
    r = health.post(json={'test_with_remote_worker': test_with_remote_worker})
    assert r.status_code == 200
    assert r.json() == {
        "message": "Health check completed successfully",
        'data': True,
        "success": True,
    }

# Example use of parametrize:
# @pytest.parametrize(
#     "item1, item2, result",
#     [
#         (1, 2, 3),
#         (3, 4, 7),
#         (5, 6, 11),
#     ],
# )
# def test_whatever(item1, item2, result):
#     assert(item1 + item2 == result)


def test_ingestion():
    from urlpath import URL

    base = URL("http://localhost:5000")
    base_rag = base / "rag" / "api"
    ingestion = base_rag / "ingestion"
    # TODO: change your inputs above using paramatrize, and use them to build the request body below
    req_body = {
        "index_partition_key": "string",
        "blob_config": {
            "endpoint": "https://nprdprchtgpthlxblobsa.blob.core.windows.net",
            "source_blob_container": "test-rag-ingestion",
            "source_blob_path": "Impact of Quantum Computing on the IT Industry.pdf",
        },
        "search_config": {
            "endpoint": "https://nprd-pr-chtgpt-hlx-srch-ch.search.windows.net",
            "index_name": "dev-index",
        },
        "chunking_config": {"chunk_by": "section"},
        "embedding_config": {
            "endpoint": "https://nprd-pr-chtgpt-hlx-cns-openai-2.openai.azure.com/",
            "deployment_name": "text-embedding-ada-002",
            "embedding_model_name": "text-embedding-ada-002",
        },
        "document_intelligence_config": {
            "endpoint": "https://nprd-pr-chtgpt-hlx-cns-ch-form-recognizer-1.cognitiveservices.azure.com/",
            "model_id": "prebuilt-layout",
        },
    }
    r = ingestion.post(json=req_body)
    assert r.status_code == 200
    # TODO: test for any further updates / pubsub style transmissions from the executing process
