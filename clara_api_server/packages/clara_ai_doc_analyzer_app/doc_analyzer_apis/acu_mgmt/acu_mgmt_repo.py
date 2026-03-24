import json
from time import perf_counter
from urllib.parse import urlparse

from doc_analyzer_apis.utilities.logging_wrapper import get_doc_analyzer_logger

from clara_ai.api_utils.custom_exceptions import (
    InvalidOperationException,
    InvalidRequestException,
)
from clara_ai.api_utils.logging.logger_protocol import LoggerType
from clara_ai.azure.blob_storage import AsyncAzureContainerManager


class AcuMgmtRepo:

    def __init__(
        self,
        storage_container_sas_url: str,
        logger: LoggerType | None = None
    ):
        self._sas_url = storage_container_sas_url
        try:
            parsed_url = urlparse(self._sas_url)
            self._container_name = parsed_url.path.split("/")[1]
        except Exception as e:
            raise InvalidRequestException("Invalid SAS url")
        if not parsed_url.query:
            raise InvalidRequestException("Invalid SAS url")
        self._sas_token = parsed_url.query
        self._account_url = parsed_url.netloc
        if not logger:
            self._logger = get_doc_analyzer_logger()
        else:
            self._logger = logger

    async def fetch_analyzer_template(
        self,
        blob_name: str,
    ) -> dict:
        self._logger.info("Fetching document from blob storage...")
        async with AsyncAzureContainerManager(
            account_url=self._account_url, account_key=self._sas_token
        ) as container_manager:
            try:
                t1 = perf_counter()
                data = await container_manager.read_blob(
                    self._container_name, blob_name
                )
                self._logger.info(
                    f"Time taken to download document '{blob_name}' from blob storage: {perf_counter() - t1}s"
                )
            except Exception as e:
                error_msg = (
                    "Error reading file from blob storage using sas url failed"
                )
                self._logger.error(
                    f"{error_msg} | {type(e)}: {str(e)}", exc_info=True
                )
                raise InvalidOperationException(error_msg)
        return json.loads(data)

    async def fetch_blob_names(self) -> list[str]:
        self._logger.info("Fetching file names from blob storage...")
        async with AsyncAzureContainerManager(
            account_url=self._account_url, account_key=self._sas_token
        ) as container_manager:
            try:
                t1 = perf_counter()
                data = await container_manager.get_blob_names(self._container_name)
                self._logger.info(
                    f"Time taken to fetch blob names: {perf_counter() - t1}s"
                )
            except Exception as e:
                error_msg = "Error fetching file names from blob container"
                self._logger.error(
                    f"{error_msg} | {type(e)}: {str(e)}", exc_info=True
                )
                raise InvalidOperationException(error_msg)
        return data
