import logging
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any, cast
from dataclasses import dataclass
import io
from azure.core.credentials import AzureKeyCredential
from azure.identity import DefaultAzureCredential
import aiohttp
from aiohttp import ClientResponse
import asyncio

import requests


class AzureContentUnderstandingClient:
    def __init__(
        self,
        endpoint: str,
        api_version: str,
        credential: DefaultAzureCredential | AzureKeyCredential,
        x_ms_useragent: str = "cu-sample-code",
    ) -> None:
        if isinstance(credential, DefaultAzureCredential):
            # # TODO: Provide scope for Azure content understanding here:
            token = credential.get_token("https://cognitiveservices.azure.com/.default").token
            subscription_key = None
        elif isinstance(credential, AzureKeyCredential):
            token = None
            subscription_key = credential.key
        else:
            raise ValueError("Invalid Credential")
        if not api_version:
            raise ValueError("API version must be provided")
        if not endpoint:
            raise ValueError("Endpoint must be provided")

        self._endpoint: str = endpoint.rstrip("/")
        self._api_version: str = api_version
        self._logger: logging.Logger = logging.getLogger(__name__)
        self._logger.setLevel(logging.INFO)
        
        self._headers: dict[str, str] = self._get_headers(
            subscription_key, token, x_ms_useragent
        )

    def begin_analyze(self, analyzer_id: str, file_source: str | io.BytesIO):
        """
        Begins the analysis of a file or URL using the specified analyzer.

        Args:
            analyzer_id (str): The ID of the analyzer to use.
            file_source (str): The path to the file or the URL to analyze.

        Returns:
            Response: The response from the analysis request.

        Raises:
            ValueError: If the file location is not a valid path or URL.
            HTTPError: If the HTTP request returned an unsuccessful status code.
        """
        if isinstance(file_source, io.BytesIO):
            data = file_source.getvalue()
            headers = {"Content-Type": "application/octet-stream"}
        elif Path(file_source).exists():
            with open(file_source, "rb") as file:
                data = file.read()
            headers = {"Content-Type": "application/octet-stream"}
        elif "https://" in file_source or "http://" in file_source:
            data = {"url": file_source}
            headers = {"Content-Type": "application/json"}
        else:
            raise ValueError("File location must be a valid path or URL.")

        headers.update(self._headers)
        if isinstance(data, dict):
            response = requests.post(
                url=self._get_analyze_url(
                    self._endpoint, self._api_version, analyzer_id
                ),
                headers=headers,
                json=data,
            )
        else:
            response = requests.post(
                url=self._get_analyze_url(
                    self._endpoint, self._api_version, analyzer_id
                ),
                headers=headers,
                data=data,
            )

        response.raise_for_status()
        self._logger.info(
            f"Analyzing file with analyzer: {analyzer_id}"
        )
        return response

    def poll_result(
        self,
        response: requests.Response,
        timeout_seconds: int = 120,
        polling_interval_seconds: int = 2,
    ) -> dict[str, Any]:  # pyright: ignore[reportExplicitAny]
        """
        Polls the result of an asynchronous operation until it completes or times out.

        Args:
            response (Response): The initial response object containing the operation location.
            timeout_seconds (int, optional): The maximum number of seconds to wait for the operation to complete. Defaults to 120.
            polling_interval_seconds (int, optional): The number of seconds to wait between polling attempts. Defaults to 2.

        Raises:
            ValueError: If the operation location is not found in the response headers.
            TimeoutError: If the operation does not complete within the specified timeout.
            RuntimeError: If the operation fails.

        Returns:
            dict: The JSON response of the completed operation if it succeeds.
        """
        operation_location = response.headers.get("operation-location", "")
        if not operation_location:
            raise ValueError("Operation location not found in response headers.")

        headers = {"Content-Type": "application/json"}
        headers.update(self._headers)

        start_time = time.time()
        while True:
            elapsed_time = time.time() - start_time
            self._logger.info(
                "Waiting for service response", extra={"elapsed": elapsed_time}
            )
            if elapsed_time > timeout_seconds:
                raise TimeoutError(
                    f"Operation timed out after {timeout_seconds:.2f} seconds."
                )

            response = requests.get(operation_location, headers=self._headers)
            response.raise_for_status()
            result = cast(dict[str, str], response.json())
            status = result.get("status", "").lower()
            if status == "succeeded":
                self._logger.info(
                    f"Request result is ready after {elapsed_time:.2f} seconds."
                )
                return response.json()  # pyright: ignore[reportAny]
            elif status == "failed":
                self._logger.error(f"Request failed. Reason: {response.json()}")
                raise RuntimeError("Request failed.")
            else:
                self._logger.info(
                    f"Request {operation_location.split('/')[-1].split('?')[0]} in progress ..."
                )
            time.sleep(polling_interval_seconds)

    def _get_analyze_url(self, endpoint: str, api_version: str, analyzer_id: str):
        return f"{endpoint}/contentunderstanding/analyzers/{analyzer_id}:analyze?api-version={api_version}"

    def _get_headers(
        self, subscription_key: str | None, api_token: str | None, x_ms_useragent: str
    ) -> dict[str, str]:
        """Returns the headers for the HTTP requests.
        Args:
            subscription_key (str): The subscription key for the service.
            api_token (str): The API token for the service.
            enable_face_identification (bool): A flag to enable face identification.
        Returns:
            dict: A dictionary containing the headers for the HTTP requests.
        """
        headers = (
            {"Ocp-Apim-Subscription-Key": subscription_key}
            if subscription_key
            else {"Authorization": f"Bearer {api_token}"}
        )
        headers["x-ms-useragent"] = x_ms_useragent
        return headers
    
class AsyncAzureContentUnderstandingClient:
    def __init__(
        self,
        endpoint: str,
        api_version: str,
        credential: DefaultAzureCredential | AzureKeyCredential,
        x_ms_useragent: str = "cu-sample-code",
    ) -> None:
        if isinstance(credential, DefaultAzureCredential):
            # # TODO: Provide scope for Azure content understanding here:
            token = credential.get_token("https://cognitiveservices.azure.com/.default").token
            subscription_key = None
        elif isinstance(credential, AzureKeyCredential):
            token = None
            subscription_key = credential.key
        else:
            raise ValueError("Invalid Credential")
        if not api_version:
            raise ValueError("API version must be provided")
        if not endpoint:
            raise ValueError("Endpoint must be provided")

        self._endpoint: str = endpoint.rstrip("/")
        self._api_version: str = api_version
        self._logger: logging.Logger = logging.getLogger(__name__)
        self._logger.setLevel(logging.INFO)
        
        self._headers: dict[str, str] = self._get_headers(
            subscription_key, token, x_ms_useragent
        )

    async def begin_analyze(self, analyzer_id: str, file_source: str | io.BytesIO):
        """
        Begins the analysis of a file or URL using the specified analyzer.

        Args:
            analyzer_id (str): The ID of the analyzer to use.
            file_source (str): The path to the file or the URL to analyze.

        Returns:
            Response: The response from the analysis request.

        Raises:
            ValueError: If the file location is not a valid path or URL.
            HTTPError: If the HTTP request returned an unsuccessful status code.
        """
        if isinstance(file_source, io.BytesIO):
            data = file_source.getvalue()
            headers = {"Content-Type": "application/octet-stream"}
        elif Path(file_source).exists():
            with open(file_source, "rb") as file:
                data = file.read()
            headers = {"Content-Type": "application/octet-stream"}
        elif "https://" in file_source or "http://" in file_source:
            data = {"url": file_source}
            headers = {"Content-Type": "application/json"}
        else:
            raise ValueError("File location must be a valid path or URL.")

        headers.update(self._headers)
        res = None
        async with aiohttp.ClientSession() as session:
            if isinstance(data, dict):
                async with session.post(url=self._get_analyze_url(
                        self._endpoint, self._api_version, analyzer_id
                    ), headers=headers, json=data) as response:
                    res = response
            else:
                async with session.post(url=self._get_analyze_url(
                        self._endpoint, self._api_version, analyzer_id
                    ), headers=headers, data=data) as response:
                    res = response
        res.raise_for_status()
        self._logger.info(
            f"Analyzing file with analyzer: {analyzer_id}"
        )
        return res

    async def poll_result(
        self,
        response: ClientResponse,
        timeout_seconds: int = 120,
        polling_interval_seconds: int = 2,
    ) -> dict[str, Any]:  # pyright: ignore[reportExplicitAny]
        """
        Polls the result of an asynchronous operation until it completes or times out.

        Args:
            response (Response): The initial response object containing the operation location.
            timeout_seconds (int, optional): The maximum number of seconds to wait for the operation to complete. Defaults to 120.
            polling_interval_seconds (int, optional): The number of seconds to wait between polling attempts. Defaults to 2.

        Raises:
            ValueError: If the operation location is not found in the response headers.
            TimeoutError: If the operation does not complete within the specified timeout.
            RuntimeError: If the operation fails.

        Returns:
            dict: The JSON response of the completed operation if it succeeds.
        """
        operation_location = response.headers.get("operation-location", "")
        if not operation_location:
            raise ValueError("Operation location not found in response headers.")

        headers = {"Content-Type": "application/json"}
        headers.update(self._headers)

        start_time = time.time()
        while True:
            elapsed_time = time.time() - start_time
            self._logger.info(
                "Waiting for service response", extra={"elapsed": elapsed_time}
            )
            if elapsed_time > timeout_seconds:
                raise TimeoutError(
                    f"Operation timed out after {timeout_seconds:.2f} seconds."
                )

            async with aiohttp.ClientSession() as session:
                async with session.get(url=operation_location, headers=headers) as response:
                    response.raise_for_status()
                    res_json = await response.json()
                    result = cast(dict[str, str], res_json)
                    status = result.get("status", "").lower()
                    if status == "succeeded":
                        self._logger.info(
                            f"Request result is ready after {elapsed_time:.2f} seconds."
                        )
                        return res_json  # pyright: ignore[reportAny]
                    elif status == "failed":
                        self._logger.error(f"Request failed. Reason: {res_json}")
                        raise RuntimeError("Request failed.")
                    else:
                        self._logger.info(
                            f"Request {operation_location.split('/')[-1].split('?')[0]} in progress ..."
                        )
                    await asyncio.sleep(polling_interval_seconds)

    def _get_analyze_url(self, endpoint: str, api_version: str, analyzer_id: str):
        return f"{endpoint}/contentunderstanding/analyzers/{analyzer_id}:analyze?api-version={api_version}"

    def _get_headers(
        self, subscription_key: str | None, api_token: str | None, x_ms_useragent: str
    ) -> dict[str, str]:
        """Returns the headers for the HTTP requests.
        Args:
            subscription_key (str): The subscription key for the service.
            api_token (str): The API token for the service.
            enable_face_identification (bool): A flag to enable face identification.
        Returns:
            dict: A dictionary containing the headers for the HTTP requests.
        """
        headers = (
            {"Ocp-Apim-Subscription-Key": subscription_key}
            if subscription_key
            else {"Authorization": f"Bearer {api_token}"}
        )
        headers["x-ms-useragent"] = x_ms_useragent
        return headers
