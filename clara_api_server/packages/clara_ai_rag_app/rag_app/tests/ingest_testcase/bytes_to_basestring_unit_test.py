"""
This module contains unit tests for the conversion of bytes to base64 string in the RAG (Retrieve and Generate) application.

The tests cover various scenarios including successful conversion, invalid inputs, empty byte array, and large file data.

The module uses the pytest framework for testing and includes fixtures and test functions.
"""

from os import environ as env

# ... rest of the code
import pytest
from beartype.door import is_bearable
from pydantic import ValidationError

from clara_ai.datamodels.requests.configs import AzureBlobStorageConfig
from rag_app.tests.ingest_testcase.mock_data import get_file_data
from rag_app.utilities.utils import convert_file_to_base64


@pytest.fixture
async def input_blob():
    """Fixture to retrieve bytes from Azure Blob Storage."""
    blob_config = AzureBlobStorageConfig(
        endpoint=env["BLOB_ENDPOINT"],
        source_blob_container="testing-document-ragapp",
        source_blob_path="test-image-file/mock_image.png",  # Ensure path is correct
    )
    try:
        bytes_from_blob = await get_file_data(blob_config)
        return bytes_from_blob.bytes
    except Exception as e:
        assert False, "Failed to retrieve bytes from Azure Blob Storage."


@pytest.mark.asyncio
async def test_positive_byte_to_base64(input_blob):
    """Test case for successful conversion of bytes to base64.

    Args:
        input_blob: The input bytes to be converted to base64.

    Raises:
        AssertionError: If the result is not a valid base64 string.
        Exception: If an unexpected error occurs during the test.
    """
    try:
        # Act
        byte_obj = await input_blob
        result = convert_file_to_base64(byte_obj)

        # Assert
        assert is_bearable(result, str), (
            "The result is not a valid base64 string."
        )

    except Exception as e:
        assert False, f"Test failed due to an unexpected error: {e}"


@pytest.mark.parametrize(
    "byte_data, expected_error",
    [
        # Negative test cases
        ("wrong_data", ValueError),
        (None, TypeError),
    ],
)
@pytest.mark.asyncio
async def test_negative_byte_to_base64(byte_data, expected_error):
    """Test case for invalid inputs.

    Args:
        byte_data: The input bytes to be converted to base64.
        expected_error: The expected error type.

    Raises:
        AssertionError: If the expected exception is not raised.
        ValidationError: If a validation error occurs.
        RuntimeError: If a runtime error occurs.
        Exception: If an unexpected error occurs during the test.
    """
    try:
        # Act
        result = convert_file_to_base64(byte_data)

        assert False, "Expected exception was not raised."

    except expected_error as e:
        assert True
    except ValidationError as e:
        assert False, f"Validation error occurred: {e}"
    except RuntimeError as e:
        assert False, f"Runtime error occurred: {e}"
    except Exception as e:
        assert False, f"Test failed due to an unexpected error: {e}"


@pytest.mark.asyncio
async def test_empty_bytes():
    """Edge case: Test with empty byte array.

    Raises:
        Exception: If an unexpected error occurs during the test.
    """
    try:
        result = convert_file_to_base64(b"")
        assert result == "", (
            "Empty input should return an empty base64 string."
        )

    except Exception as e:
        assert False, f"Test failed due to an unexpected error: {e}"


@pytest.mark.asyncio
async def test_large_file():
    """Edge case: Test with large byte data.

    Raises:
        Exception: If an unexpected error occurs during the test.
    """
    try:
        # Create a large byte array (1MB)
        large_data = b"A" * (10**6)

        result = convert_file_to_base64(large_data)
        assert isinstance(result, str), (
            "Large file should return a valid base64 string."
        )

    except Exception as e:
        assert False, f"Test failed due to an unexpected error: {e}"
