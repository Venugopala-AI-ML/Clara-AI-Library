from os import environ as env

import pytest
from beartype.door import is_bearable
from pydantic import ValidationError

from clara_ai.datamodels.requests.configs import AzureBlobStorageConfig
from clara_ai.openai.openai_utils import AzureOpenAiApi
from rag_app.configs.env_config import app_config
from rag_app.rag_engine.extraction.core.partitioning import (
    DocumentPartitioner as partitioner,
)
from rag_app.tests.ingest_testcase.mock_data import get_file_data


@pytest.fixture
async def get_bytes():
    blob_config = AzureBlobStorageConfig(
        endpoint=env["BLOB_ENDPOINT"],
        source_blob_container="testing-document-ragapp",
        source_blob_path="test-image-file\mock_image.png",
    )
    file = await get_file_data(blob_config)
    return file.bytes


@pytest.mark.parametrize(
    "image_type, open_ai_client, deployment_name",
    [
        # Positive test case
        (
            "png",
            AzureOpenAiApi(
                url=env["AZURE_OPENAI_ENDPOINT"],
                api_versions=app_config.AZURE_OPENAI_VERSIONS,
            ),
            env["AZURE_OPENAI_DEPLOYMENT_NAME"],
        ),
    ],
)
@pytest.mark.asyncio
async def test_positive_data_enrichment_for_image(
    image_type, open_ai_client, deployment_name, get_bytes
):
    try:
        # Act
        result = await partitioner.data_enrichment_for_image(
            data=await get_bytes,
            image_type=image_type,
            open_ai_client=open_ai_client,
            deployment_name=deployment_name,
        )

        # Assert
        if is_bearable(result, str):
            print(
                "The output from the function is a valid description of the image",
                end="\n\n",
            )
            assert True
        else:
            print(
                "The output from the function is not a valid description of the image"
            )
            assert False
    except Exception as e:
        print(f"Unexpected error: {e}", end="\n\n")
        assert False


@pytest.mark.parametrize(
    "image_type, open_ai_client, deployment_name",
    [
        # Negative test cases
        # Case 1: Invalid input
        (
            "png",
            AzureOpenAiApi(
                url=env["AZURE_OPENAI_ENDPOINT"],
                api_versions=app_config.AZURE_OPENAI_VERSIONS,
            ),
            "wrong_deployment_name",
        ),
        (
            "png",
            AzureOpenAiApi(
                url="wrong_url",
                api_versions=app_config.AZURE_OPENAI_VERSIONS,
            ),
            env["AZURE_OPENAI_DEPLOYMENT_NAME"],
        ),
        (
            "svg",
            AzureOpenAiApi(
                url=env["AZURE_OPENAI_ENDPOINT"],
                api_versions=app_config.AZURE_OPENAI_VERSIONS,
            ),
            env["AZURE_OPENAI_DEPLOYMENT_NAME"],
        ),
    ],
)
@pytest.mark.asyncio
async def test_negative_data_enrichment_for_image(
    image_type, open_ai_client, deployment_name, get_bytes
):
    try:
        # Act
        result = await partitioner.data_enrichment_for_image(
            data=await get_bytes,
            image_type=image_type,
            open_ai_client=open_ai_client,
            deployment_name=deployment_name,
        )

        # Assert
        if is_bearable(result, str):
            print("The output from the function is a string data", end="\n\n")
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
        assert "Error while generating image description" in str(e)
        assert True
    except Exception as e:
        print(f"Unexpected error: {e}", end="\n\n")
        assert True
