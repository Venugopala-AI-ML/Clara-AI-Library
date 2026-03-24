import asyncio
import io
import json
import logging
import time
from pathlib import Path
from typing import Any, cast
import random

import aiohttp
import requests

from azure.core.credentials import AzureKeyCredential
from azure.identity import DefaultAzureCredential
from clara_ai.api_utils.logging.app_logging import LoggerType, get_logger


class AzureContentUnderstandingClient:
    """
    AzureContentUnderstandingClient is a client for interacting with the Azure Content Understanding service.
    This client provides methods to analyze content, manage analyzers, and retrieve results from the Azure Content Understanding service.

    This has been taken from:
    https://github.com/Azure-Samples/azure-ai-content-understanding-python/blob/main/python/content_understanding_client.py

    """

    def __init__(
        self,
        endpoint: str,
        api_version: str,
        access_key: str | None = None,
        x_ms_useragent: str = "cu-sample-code",
        logger: LoggerType | None = None,
        retry_status_list: list[int] = [429, 500, 502, 503, 504],
        retry_initial_delay: float = 5.0,
        max_retries: int = 3,
    ) -> None:
        if not api_version:
            raise ValueError("API version must be provided")
        if not endpoint:
            raise ValueError("Endpoint must be provided")

        self._credential = (
            AzureKeyCredential(access_key)
            if access_key
            else DefaultAzureCredential()
        )
        self._endpoint: str = endpoint.rstrip("/")
        self._api_version: str = api_version
        if logger is None:
            self._logger = get_logger(__name__, log_level=logging.DEBUG)
        else:
            self._logger = logger
        self._x_user_agent_hdr = x_ms_useragent
        self._retry_status_list = retry_status_list
        self._retry_initial_delay = retry_initial_delay
        self._max_retries = max_retries

    def begin_analyze(
        self, analyzer_id: str, file_source: str | io.BytesIO
    ) -> str:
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

        headers.update(
            self._get_headers(self._credential, self._x_user_agent_hdr)
        )
        if isinstance(data, dict):
            response = self._request(
                url=self._get_analyze_url(
                    self._endpoint, self._api_version, analyzer_id
                ),
                method="post",
                headers=headers,
                json=data,
            )
        else:
            response = self._request(
                url=self._get_analyze_url(
                    self._endpoint, self._api_version, analyzer_id
                ),
                method="post",
                headers=headers,
                data=data,
            )
        if response.status_code >= 400:
            raise RuntimeError(
                f"ACU begin analyze request failed | Response Body: {response.text} | Response Headers: {response.headers}"
            )
        self._logger.info(
            f"Analyze content request submitted. Request-id: {response.headers.get('request-id')}"
        )
        return response.headers.get("operation-location", "")

    def poll_result(
        self,
        operation_location: str,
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
        self._logger.info(
            f"Polling at operation-location: {operation_location}"
        )
        operation_id = operation_location.split("/")[-1].split("?")[0]

        headers = self._get_headers(self._credential, self._x_user_agent_hdr)

        start_time = time.time()
        while True:
            elapsed_time = time.time() - start_time
            self._logger.info(
                "Waiting for service response", extra={"elapsed": elapsed_time}
            )
            if elapsed_time > timeout_seconds:
                raise TimeoutError(
                    f"Operation timed out after {timeout_seconds:.2f} seconds. Operation-id: {operation_id}"
                )

            response = self._request(url=operation_location, headers=headers)
            if response.status_code >= 400:
                raise RuntimeError(
                    f"ACU request failed | Response Body: {response.text} | Response Headers: {response.headers}"
                )
            result = cast(dict[str, str], response.json())
            status = result.get("status", "").lower()
            if status == "succeeded":
                self._logger.info(
                    f"Request result is ready after {elapsed_time:.2f} seconds."
                )
                return response.json()  # pyright: ignore[reportAny]
            elif status == "failed":
                raise RuntimeError(
                    f"Request failed. Reason: {response.json()} | Response Headers: {response.headers}"
                )
            time.sleep(polling_interval_seconds)

    def begin_create_analyzer(
        self,
        analyzer_id: str,
        analyzer_template: dict = None,
        analyzer_template_path: str = "",
        training_storage_container_sas_url: str = "",
        training_storage_container_path_prefix: str = "",
    ) -> str:
        """
        Initiates the creation of an analyzer with the given ID and schema.

        Args:
            analyzer_id (str): The unique identifier for the analyzer.
            analyzer_template (dict, optional): The schema definition for the analyzer. Defaults to None.
            analyzer_template_path (str, optional): The file path to the analyzer schema JSON file. Defaults to "".
            training_storage_container_sas_url (str, optional): The SAS URL for the training storage container. Defaults to "".
            training_storage_container_path_prefix (str, optional): The path prefix within the training storage container. Defaults to "".

        Raises:
            ValueError: If neither `analyzer_template` nor `analyzer_template_path` is provided.
            requests.exceptions.HTTPError: If the HTTP request to create the analyzer fails.

        Returns:
            str: Operation location for polling.
        """
        if analyzer_template_path and Path(analyzer_template_path).exists():
            with open(analyzer_template_path, "r") as file:
                analyzer_template = json.load(file)

        if not analyzer_template:
            raise ValueError("Analyzer schema must be provided.")

        if (
            training_storage_container_sas_url
            and training_storage_container_path_prefix
        ):  # noqa
            analyzer_template["trainingData"] = self._get_training_data_config(
                training_storage_container_sas_url,
                training_storage_container_path_prefix,
            )

        headers = {"Content-Type": "application/json"}
        headers.update(
            self._get_headers(self._credential, self._x_user_agent_hdr)
        )
        response = self._request(
            url=self._get_analyzer_url(
                self._endpoint, self._api_version, analyzer_id
            ),
            method="put",
            headers=headers,
            json=analyzer_template,
        )
        if response.status_code >= 400:
            raise RuntimeError(
                f"ACU create analyzer request failed | Response Body: {response.text} | Response Headers: {response.headers}"
            )
        self._logger.info(
            f"Analyzer {analyzer_id} create request accepted. Request-id: {response.headers.get('request-id')}"
        )
        return response.headers.get("operation-location", "")

    def get_all_analyzers(self) -> dict[str, Any]:
        """
        Retrieves a list of all available analyzers from the content understanding service.

        This method sends a GET request to the service endpoint to fetch the list of analyzers.
        It raises an HTTPError if the request fails.

        Returns:
            dict: A dictionary containing the JSON response from the service, which includes
                  the list of available analyzers.

        Raises:
            requests.exceptions.HTTPError: If the HTTP request returned an unsuccessful status code.
        """
        response = self._request(
            url=self._get_analyzer_list_url(self._endpoint, self._api_version),
            headers=self._get_headers(
                self._credential, self._x_user_agent_hdr
            ),
        )
        if response.status_code >= 400:
            raise RuntimeError(
                f"ACU get all analyzers request failed | Response Body: {response.text} | Response Headers: {response.headers}"
            )
        return response.json()

    def delete_analyzer(self, analyzer_id: str) -> requests.Response:
        """
        Deletes an analyzer with the specified analyzer ID.

        Args:
            analyzer_id (str): The ID of the analyzer to be deleted.

        Returns:
            response: The response object from the delete request.

        Raises:
            HTTPError: If the delete request fails.
        """
        response = self._request(
            url=self._get_analyzer_url(
                self._endpoint, self._api_version, analyzer_id
            ),
            method="delete",
            headers=self._get_headers(
                self._credential, self._x_user_agent_hdr
            ),
        )
        if response.status_code >= 400:
            raise RuntimeError(
                f"ACU delete analyzer request failed | Response Body: {response.text} | Response Headers: {response.headers}"
            )
        self._logger.info(
            f"Analyzer {analyzer_id} deleted. Request-id: {response.headers.get('request-id')}"
        )
        return response

    def _get_training_data_config(
        self, storage_container_sas_url, storage_container_path_prefix
    ) -> dict[str, str]:
        return {
            "containerUrl": storage_container_sas_url,
            "kind": "blob",
            "prefix": storage_container_path_prefix,
        }

    def _get_analyze_url(
        self, endpoint: str, api_version: str, analyzer_id: str
    ) -> str:
        return f"{endpoint}/contentunderstanding/analyzers/{analyzer_id}:analyze?api-version={api_version}"

    def _get_analyzer_url(
        self, endpoint: str, api_version: str, analyzer_id: str
    ) -> str:
        return f"{endpoint}/contentunderstanding/analyzers/{analyzer_id}?api-version={api_version}"

    def _get_analyzer_list_url(self, endpoint, api_version) -> str:
        return f"{endpoint}/contentunderstanding/analyzers?api-version={api_version}"

    def _get_headers(
        self,
        credential: DefaultAzureCredential | AzureKeyCredential,
        x_ms_useragent: str,
    ) -> dict[str, str]:
        """Returns the headers for the HTTP requests.
        Args:
            subscription_key (str): The subscription key for the service.
            api_token (str): The API token for the service.
            enable_face_identification (bool): A flag to enable face identification.
        Returns:
            dict: A dictionary containing the headers for the HTTP requests.
        """
        if isinstance(credential, AzureKeyCredential):
            headers = {"Ocp-Apim-Subscription-Key": credential.key}
        elif isinstance(credential, DefaultAzureCredential):
            headers = {
                "Authorization": f"Bearer {credential and credential.get_token('https://cognitiveservices.azure.com/.default').token}"
            }
        headers["x-ms-useragent"] = x_ms_useragent
        return headers

    def _get_retry_wait_time(self, retry_count) -> float:
        return self._retry_initial_delay * (2**retry_count) + random.uniform(
            0.1, 0.5
        )

    def _request(
        self, url: str, method: str = "get", **kwargs
    ) -> requests.Response:
        retry_count = 0
        res: requests.Response
        while retry_count < self._max_retries:
            res = requests.request(method=method, url=url, **kwargs)
            if res.status_code in self._retry_status_list:
                backoff_jitter_waittime = self._get_retry_wait_time(
                    retry_count
                )
                self._logger.info(
                    f"Request failed with status '{res.status_code}'. Retrying in {backoff_jitter_waittime}s..."
                )
                time.sleep(backoff_jitter_waittime)
                retry_count += 1
            else:
                break
        return res


class AsyncAzureContentUnderstandingClient(AzureContentUnderstandingClient):
    """
    AsyncAzureContentUnderstandingClient is an asynchronous client for interacting with Azure's Content Understanding service.
    This client provides methods to analyze files or URLs, create analyzers, poll for operation results, delete analyzers,
    and retrieve a list of all available analyzers. It leverages aiohttp for asynchronous HTTP requests.
    """

    def __init__(
        self,
        endpoint: str,
        api_version: str,
        access_key: str | None = None,
        x_ms_useragent: str = "cu-sample-code",
        logger: LoggerType | None = None,
        retry_status_list: list[int] = [429, 500, 502, 503, 504],
        retry_initial_delay: float = 5.0,
        max_retries: int = 3,
    ) -> None:
        super().__init__(
            endpoint,
            api_version,
            access_key,
            x_ms_useragent,
            logger,
            retry_status_list,
            retry_initial_delay,
            max_retries,
        )

    async def begin_analyze(
        self, analyzer_id: str, file_source: str | io.BytesIO
    ) -> str:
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

        headers.update(
            self._get_headers(self._credential, self._x_user_agent_hdr)
        )
        if isinstance(data, dict):
            json_data = {"json": data}
        else:
            json_data = {"data": data}
        async with aiohttp.ClientSession() as session:
            response = await self._request(
                session,
                method="post",
                url=self._get_analyze_url(
                    self._endpoint, self._api_version, analyzer_id
                ),
                headers=headers,
                **json_data,
            )
            async with response:
                if response.status >= 400:
                    raise RuntimeError(
                        f"ACU begin analyzer request failed | Response Body: {await response.text()} | Response Headers: {response.headers}"
                    )
                self._logger.info(
                    f"Analyze content request submitted. Request-id: {response.headers.get('request-id')}"
                )
                return response.headers.get("operation-location", "")

    async def begin_create_analyzer(
        self,
        analyzer_id: str,
        analyzer_template: dict = None,
        analyzer_template_path: str = "",
        training_storage_container_sas_url: str = "",
        training_storage_container_path_prefix: str = "",
    ) -> str:
        """
        Initiates the creation of an analyzer with the given ID and schema.

        Args:
            analyzer_id (str): The unique identifier for the analyzer.
            analyzer_template (dict, optional): The schema definition for the analyzer. Defaults to None.
            analyzer_template_path (str, optional): The file path to the analyzer schema JSON file. Defaults to "".
            training_storage_container_sas_url (str, optional): The SAS URL for the training storage container. Defaults to "".
            training_storage_container_path_prefix (str, optional): The path prefix within the training storage container. Defaults to "".

        Raises:
            ValueError: If neither `analyzer_template` nor `analyzer_template_path` is provided.
            requests.exceptions.HTTPError: If the HTTP request to create the analyzer fails.

        Returns:
            str: Operation location for polling.
        """
        if analyzer_template_path and Path(analyzer_template_path).exists():
            with open(analyzer_template_path, "r") as file:
                analyzer_template = json.load(file)

        if not analyzer_template:
            raise ValueError("Analyzer schema must be provided.")

        if (
            training_storage_container_sas_url
            and training_storage_container_path_prefix
        ):  # noqa
            analyzer_template["trainingData"] = self._get_training_data_config(
                training_storage_container_sas_url,
                training_storage_container_path_prefix,
            )

        async with aiohttp.ClientSession() as session:
            response = await self._request(
                session,
                url=self._get_analyzer_url(
                    self._endpoint, self._api_version, analyzer_id
                ),
                method="put",
                headers=self._get_headers(
                    self._credential, self._x_user_agent_hdr
                ),
                json=analyzer_template,
            )
            async with response:
                if response.status >= 400:
                    raise RuntimeError(
                        f"ACU create analyzer request failed | Response Body: {await response.text()} | Response Headers: {response.headers}"
                    )
                self._logger.info(
                    f"Analyze content request submitted. Request-id: {response.headers.get('request-id')}"
                )
                return response.headers.get("operation-location", "")

    async def poll_result(
        self,
        operation_location: str,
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
        self._logger.info(
            f"Polling at operation-location: {operation_location}..."
        )
        operation_id = operation_location.split("/")[-1].split("?")[0]
        start_time = time.time()
        async with aiohttp.ClientSession(
            headers=self._get_headers(self._credential, self._x_user_agent_hdr)
        ) as session:
            while True:
                elapsed_time = time.time() - start_time
                self._logger.info(
                    "Waiting for service response...",
                    extra={"elapsed": elapsed_time},
                )
                if elapsed_time > timeout_seconds:
                    raise TimeoutError(
                        f"Operation timed out after {timeout_seconds:.2f} seconds. Operation-id: {operation_id}"
                    )
                response = await self._request(session, url=operation_location)
                async with response:
                    if response.status >= 400:
                        raise RuntimeError(
                            f"ACU request failed. Response Body: {await response.text()} | Response Headers: {response.headers}"
                        )
                    res_json = await response.json()
                    result = cast(dict[str, str], res_json)
                    status = result.get("status", "").lower()
                    if status == "succeeded":
                        self._logger.info(
                            f"Request result is ready after {elapsed_time:.2f} seconds."
                        )
                        return res_json  # pyright: ignore[reportAny]
                    elif status == "failed":
                        raise RuntimeError(
                            f"Request failed. Reason: {res_json} | Response Headers: {response.headers}"
                        )
                    await asyncio.sleep(polling_interval_seconds)

    async def delete_analyzer(
        self, analyzer_id: str
    ) -> aiohttp.ClientResponse:
        """
        Deletes an analyzer with the specified analyzer ID.

        Args:
            analyzer_id (str): The ID of the analyzer to be deleted.

        Returns:
            response: The response object from the delete request.

        Raises:
            HTTPError: If the delete request fails.
        """
        async with aiohttp.ClientSession() as session:
            response = await self._request(
                session,
                url=self._get_analyzer_url(
                    self._endpoint, self._api_version, analyzer_id
                ),
                method="delete",
                headers=self._get_headers(
                    self._credential, self._x_user_agent_hdr
                ),
            )
            async with response:
                if response.status >= 400:
                    raise RuntimeError(
                        f"ACU analyzer deletion request failed. Response Body: {await response.text()} | Response Headers: {response.headers}"
                    )
                self._logger.info(
                    f"Analyzer {analyzer_id} deleted. Request-id: {response.headers.get('request-id')}"
                )
                return response

    async def get_all_analyzers(self) -> list[dict[str, Any]]:
        """
        Retrieves a list of all available analyzers from the content understanding service.

        This method sends a GET request to the service endpoint to fetch the list of analyzers.
        It raises an HTTPError if the request fails.

        Returns:
            dict: A dictionary containing the JSON response from the service, which includes
                  the list of available analyzers.

        Raises:
            requests.exceptions.HTTPError: If the HTTP request returned an unsuccessful status code.
        """
        result: list = []
        res = {
            "nextLink": self._get_analyzer_list_url(
                self._endpoint, self._api_version
            ),
        }
        while res.get("nextLink"):
            async with aiohttp.ClientSession() as session:
                response = await self._request(
                    session,
                    url=res.get("nextLink", ""),
                    headers=self._get_headers(
                        self._credential, self._x_user_agent_hdr
                    ),
                )
                async with response:
                    if response.status >= 400:
                        raise RuntimeError(
                            f"Get all analyzers request from ACU failed | Response Body: {await response.text()} | Response Headers: {response.headers}"
                        )
                    res = await response.json()
                    result.extend(res.get("value"))
        return result

    async def _request(
        self,
        session: aiohttp.ClientSession,
        url: str,
        method: str = "get",
        **kwargs,
    ) -> aiohttp.ClientResponse:
        retry_count = 0
        res: aiohttp.ClientResponse
        while retry_count < self._max_retries:
            res = await session.request(method=method, url=url, **kwargs)
            if res.status in self._retry_status_list:
                backoff_jitter_waittime = self._get_retry_wait_time(
                    retry_count
                )
                self._logger.info(
                    f"Request failed with status '{res.status}'. Retrying in {backoff_jitter_waittime}s..."
                )
                await asyncio.sleep(backoff_jitter_waittime)
                retry_count += 1
            else:
                break
        return res
