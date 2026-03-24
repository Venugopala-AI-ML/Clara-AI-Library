import asyncio
import io
import os
import traceback
from dataclasses import asdict
from itertools import groupby
from time import perf_counter

from doc_analyzer_apis.acu_mgmt.acu_mgmt_models import (
    AcuBulkModelCreationDTO,
    AcuBulkModelStatus,
    AcuModelCreationDTO,
    AcuModelDeloymentStatus,
    AcuMultiModelDeletionConfig,
    ManifestCreationDTO,
    ReadSvcBusMessageDTO,
)
from doc_analyzer_apis.acu_mgmt.acu_mgmt_repo import AcuMgmtRepo
from doc_analyzer_apis.common_data_models.models import (
    AcuConnectionConfig,
    BusTransportType,
)
from doc_analyzer_apis.configs.env_config import (
    ACU_MAX_RETRIES,
    ACU_POLLING_INTERVAL,
    ACU_POLLING_TIMEOUT,
    ACU_RETRY_INITIAL_DELAY,
    ACU_RETRY_STATUS_LIST,
)
from doc_analyzer_apis.utilities.dataclass_utils import get_masked_json_str
from doc_analyzer_apis.utilities.logging_wrapper import get_doc_analyzer_logger

from clara_ai.api_utils.custom_exceptions import (
    DataNotFoundException,
    InvalidOperationException,
    InvalidRequestException,
)
from clara_ai.api_utils.logging.logger_protocol import LoggerType
from clara_ai.azure.az_content_understanding import (
    AsyncAzureContentUnderstandingClient,
)
from clara_ai.azure.service_bus_status import (
    AsyncServiceBusReceiver,
    AsyncServiceBusSender,
)
from clara_ai.datamodels.requests.dto import StatusUpdateDTO


class AcuMgmtService:

    def __init__(
        self,
        repo: AcuMgmtRepo,
        logger: LoggerType | None = None
    ):
        self._repo = repo

        if not logger:
            self._logger = get_doc_analyzer_logger()
        else:
            self._logger = logger

    async def submit_acu_model_creation_request(
        self, acu_model_request: AcuModelCreationDTO
    ) -> tuple[AsyncAzureContentUnderstandingClient, str]:
        self._logger.info(f"Payload: {get_masked_json_str(acu_model_request)}")
        # # This has been taken from
        # # https://github.com/Azure-Samples/azure-ai-content-understanding-python/blob/main/notebooks/analyzer_training.ipynb
        self._logger.info("Submitting model creation request to ACU...")
        try:
            t0 = perf_counter()
            client = AsyncAzureContentUnderstandingClient(
                acu_model_request.acu_config.endpoint,
                acu_model_request.acu_config.api_version,
                access_key=(
                    acu_model_request.acu_config
                    and acu_model_request.acu_config.access_key
                ),
                logger=self._logger,
                retry_status_list=ACU_RETRY_STATUS_LIST,
                retry_initial_delay=ACU_RETRY_INITIAL_DELAY,
                max_retries=ACU_MAX_RETRIES
            )
            if acu_model_request.overwrite:
                await client.delete_analyzer(
                    acu_model_request.acu_config.analyzer_id
                )
                self._logger.info("ACU model deleted before creating again.")

            analyzer_template = await self._repo.fetch_analyzer_template(
                acu_model_request.analyzer_template_blob_path
            )
            operation_location = await client.begin_create_analyzer(
                acu_model_request.acu_config.analyzer_id,
                analyzer_template=analyzer_template,
                training_storage_container_sas_url=acu_model_request.training_storage_container_sas_url,
                training_storage_container_path_prefix=acu_model_request.training_data_path_prefix,
            )
            self._logger.info(
                f"Time taken to submit model creation request: {perf_counter() - t0}s"
            )
            return (client, operation_location)
        except Exception as e:
            self._logger.error(
                f"Model creation request failed | {type(e)}: {str(e)}",
                exc_info=True,
            )
            raise InvalidOperationException("Model creation request failed.")

    async def wait_for_acu_model_creation(
        self,
        acu_model_request: AcuModelCreationDTO,
        acu_client: AsyncAzureContentUnderstandingClient,
        operation_locations: str,
        rest_id: str,
    ):
        self._logger.info("Waiting for model creation...")
        t0 = perf_counter()
        sender: AsyncServiceBusSender = None
        if acu_model_request.send_status_update:
            sender = AsyncServiceBusSender(
                fully_qualified_namespace=acu_model_request.service_bus_config.fully_qualified_namespace,
                topic_name=acu_model_request.service_bus_config.topic_name,
                use_amqp_over_websockets=(
                    True
                    if acu_model_request.service_bus_config
                    and acu_model_request.service_bus_config.transport_type
                    == BusTransportType.WEBSOCKET
                    else False
                ),
                named_access_key=acu_model_request.service_bus_config
                and acu_model_request.service_bus_config.named_access_key,
            )
        status = StatusUpdateDTO(
            rest_id=rest_id,
            on_step=0,
            total_steps=2,
        )
        try:
            # Step 1: Poll model creation request
            if acu_model_request.send_status_update:
                status.on_step = 1
                await sender.send_message(
                    message=asdict(status), session_id=rest_id
                )
            result = await acu_client.poll_result(operation_locations)
            if (
                result is not None
                and "status" in result
                and result["status"] == "Succeeded"
            ):
                self._logger.info(
                    f"Model '{result['result']['analyzerId']}' created successfully"
                )
            else:
                raise InvalidOperationException(
                    "Check your service please, may be some issues in configuration and deployment"
                )
            # Step 2: Mark Completed
            if acu_model_request.send_status_update:
                status.on_step = 2
                status.is_completed = True
                await sender.send_message(
                    message=asdict(status), session_id=rest_id
                )

            self._logger.info(
                f"Total time taken to create the model: '{perf_counter() - t0}'s"
            )

        except Exception as e:
            error_message = f"ACU model creation request failed | Error: {type(e)}: {str(e)} | Trace: {traceback.format_exc()}"
            if acu_model_request.send_status_update:
                status.is_completed = True
                status.is_error = True
                status.error_message = error_message
                await sender.send_message(
                    message=asdict(status), session_id=rest_id
                )
            self._logger.error(error_message, exc_info=True)
        finally:
            if sender:
                await sender.aclose()

    async def submit_bulk_acu_model_creation_request(
        self, acu_bulk_model_request: AcuBulkModelCreationDTO
    ) -> tuple[AsyncAzureContentUnderstandingClient, list[str]]:
        self._logger.info(f"Payload: {get_masked_json_str(acu_bulk_model_request)}")
        # # This has been taken from
        # # https://github.com/Azure-Samples/azure-ai-content-understanding-python/blob/main/notebooks/analyzer_training.ipynb
        self._logger.info("Submitting model creation request to ACU...")
        try:
            t0 = perf_counter()
            client = AsyncAzureContentUnderstandingClient(
                acu_bulk_model_request.acu_config.endpoint,
                acu_bulk_model_request.acu_config.api_version,
                access_key=(
                    acu_bulk_model_request.acu_config
                    and acu_bulk_model_request.acu_config.access_key
                ),
                logger=self._logger,
                retry_status_list=ACU_RETRY_STATUS_LIST,
                retry_initial_delay=ACU_RETRY_INITIAL_DELAY,
                max_retries=ACU_MAX_RETRIES
            )

            if acu_bulk_model_request.overwrite:
                await asyncio.gather(
                    *[
                        client.delete_analyzer(a.analyzer_id)
                        for a in acu_bulk_model_request.analyzer_data_configs
                    ]
                )
                self._logger.info("ACU models deleted before creating again.")

            analyzer_templates = await asyncio.gather(
                *[
                    self._repo.fetch_analyzer_template(
                        c.analyzer_template_blob_path
                    )
                    for c in acu_bulk_model_request.analyzer_data_configs
                ]
            )

            operation_locations = await asyncio.gather(
                *[
                    client.begin_create_analyzer(
                        c.analyzer_id,
                        analyzer_template=analyzer_templates[i],
                        training_storage_container_sas_url=acu_bulk_model_request.training_storage_container_sas_url,
                        training_storage_container_path_prefix=c.training_data_path_prefix,
                    )
                    for i, c in enumerate(
                        acu_bulk_model_request.analyzer_data_configs
                    )
                ]
            )
            self._logger.info(
                f"Time taken to submit bulk model creation request: {perf_counter() - t0}s"
            )
            return (client, operation_locations)
        except Exception as e:
            self._logger.error(
                f"Bulk model creation request failed | {type(e)}: {str(e)}",
                exc_info=True,
            )
            raise InvalidOperationException(
                "Bulk model creation request failed."
            )

    async def wait_for_bulk_acu_model_creation(
        self,
        acu_bulk_model_request: AcuBulkModelCreationDTO,
        acu_client: AsyncAzureContentUnderstandingClient,
        operation_locations: list[str],
        rest_id: str,
    ):
        self._logger.info("Waiting for bulk model creation...")
        t0 = perf_counter()
        sender: AsyncServiceBusSender = None
        if acu_bulk_model_request.send_status_update:
            sender = AsyncServiceBusSender(
                fully_qualified_namespace=acu_bulk_model_request.service_bus_config.fully_qualified_namespace,
                topic_name=acu_bulk_model_request.service_bus_config.topic_name,
                use_amqp_over_websockets=(
                    True
                    if acu_bulk_model_request.service_bus_config
                    and acu_bulk_model_request.service_bus_config.transport_type
                    == BusTransportType.WEBSOCKET
                    else False
                ),
                named_access_key=acu_bulk_model_request.service_bus_config
                and acu_bulk_model_request.service_bus_config.named_access_key,
            )
        models_status = AcuBulkModelStatus(
            status_list=[
                AcuModelDeloymentStatus(a.analyzer_id, False)
                for a in acu_bulk_model_request.analyzer_data_configs
            ]
        )
        status = StatusUpdateDTO(
            rest_id=rest_id, on_step=0, total_steps=2, data=models_status
        )

        async def poll_acu_response(
            index, response
        ) -> tuple[int, dict | Exception]:
            try:
                return (index, await acu_client.poll_result(response))
            except Exception as exc:
                return (index, exc)

        try:
            # Step 1: Poll model creation request
            if acu_bulk_model_request.send_status_update:
                status.on_step = 1
                await sender.send_message(
                    message=asdict(status), session_id=rest_id
                )
            polling_tasks = [
                asyncio.create_task(poll_acu_response(i, r))
                for i, r in enumerate(operation_locations)
            ]
            for task in asyncio.as_completed(polling_tasks):
                i, result = await task
                if (
                    result is not None
                    and "status" in result
                    and result["status"] == "Succeeded"
                ):
                    status.data.status_list[i].success = True
                    self._logger.info(
                        f"Model '{result['result']['analyzerId']}' created successfully"
                    )
                elif isinstance(result, Exception):
                    status.data.status_list[i].error = (
                        f"{type(result)}: {str(result)}"
                    )
                else:
                    status.data.status_list[i].error = (
                        "Check your service please, may be some issues in configuration and deployment"
                    )
                if acu_bulk_model_request.send_status_update:
                    status.on_step = 1
                    await sender.send_message(
                        message=asdict(status), session_id=rest_id
                    )
            self._logger.info(
                f"Total time taken to create {len(acu_bulk_model_request.analyzer_data_configs)} models: '{perf_counter() - t0}'s"
            )
            # Step 2: Mark Completed
            if acu_bulk_model_request.send_status_update:
                status.on_step = 2
                status.is_completed = True
                await sender.send_message(
                    message=asdict(status), session_id=rest_id
                )

        except Exception as e:
            error_message = f"ACU model creation request failed | Error: {type(e)}: {str(e)} | Trace: {traceback.format_exc()}"
            if acu_bulk_model_request.send_status_update:
                status.is_completed = True
                status.is_error = True
                status.error_message = error_message
                await sender.send_message(
                    message=asdict(status), session_id=rest_id
                )
            self._logger.error(error_message, exc_info=True)
        finally:
            if sender:
                await sender.aclose()

    async def delete_acu_model(self, acu_config: AcuConnectionConfig):
        self._logger.info(f"Payload: {get_masked_json_str(acu_config)}")
        if not acu_config.analyzer_id:
            raise InvalidRequestException("Analyzer id required")
        client = AsyncAzureContentUnderstandingClient(
            acu_config.endpoint,
            acu_config.api_version,
            access_key=acu_config.access_key,
            logger=self._logger,
            retry_status_list=ACU_RETRY_STATUS_LIST,
            retry_initial_delay=ACU_RETRY_INITIAL_DELAY,
            max_retries=ACU_MAX_RETRIES
        )
        try:
            await client.delete_analyzer(acu_config.analyzer_id)
        except Exception as e:
            self._logger.error(
                f"Delete analyzer failed | {type(e)}: {str(e)}", exc_info=True
            )
            raise InvalidOperationException("Delete analyzer failed")

    async def delete_bulk_acu_model(
        self, acu_config: AcuMultiModelDeletionConfig
    ):
        client = AsyncAzureContentUnderstandingClient(
            acu_config.acu_config.endpoint,
            acu_config.acu_config.api_version,
            access_key=acu_config.acu_config.access_key,
            logger=self._logger,
            retry_status_list=ACU_RETRY_STATUS_LIST,
            retry_initial_delay=ACU_RETRY_INITIAL_DELAY,
            max_retries=ACU_MAX_RETRIES
        )
        try:
            await asyncio.gather(
                *[client.delete_analyzer(a) for a in acu_config.analyzer_ids]
            )
        except Exception as e:
            self._logger.error(
                f"Delete analyzer failed | {type(e)}: {str(e)}", exc_info=True
            )
            raise InvalidOperationException("Delete analyzer failed")

    async def get_created_analyzers_basic_infos(
        self, acu_config: AcuConnectionConfig
    ) -> list[dict]:
        self._logger.info(f"Payload: {get_masked_json_str(acu_config)}")
        client = AsyncAzureContentUnderstandingClient(
            acu_config.endpoint,
            acu_config.api_version,
            access_key=acu_config.access_key,
            logger=self._logger,
            retry_status_list=ACU_RETRY_STATUS_LIST,
            retry_initial_delay=ACU_RETRY_INITIAL_DELAY,
            max_retries=ACU_MAX_RETRIES
        )
        try:
            analyzers = await client.get_all_analyzers()
            return [
                {
                    "analyzerId": analyzer.get("analyzerId"),
                    "createdAt": analyzer.get("createdAt"),
                    "trainingData": analyzer.get("trainingData"),
                    "status": analyzer.get("status"),
                }
                for analyzer in analyzers
            ]
        except Exception as e:
            self._logger.error(
                f"Fetching created analyzers failed | {type(e)}: {str(e)}",
                exc_info=True,
            )
            raise InvalidOperationException(
                "Fetching created analyzers failed"
            )

    async def get_analyzer_details(
        self, acu_config: AcuConnectionConfig
    ) -> dict:
        self._logger.info(f"Payload: {get_masked_json_str(acu_config)}")
        if not acu_config.analyzer_id:
            raise InvalidRequestException("Analyzer Id is required")
        client = AsyncAzureContentUnderstandingClient(
            acu_config.endpoint,
            acu_config.api_version,
            access_key=acu_config.access_key,
            logger=self._logger,
            retry_status_list=ACU_RETRY_STATUS_LIST,
            retry_initial_delay=ACU_RETRY_INITIAL_DELAY,
            max_retries=ACU_MAX_RETRIES
        )
        try:
            analyzers = await client.get_all_analyzers()
            for analyzer in analyzers:
                if analyzer.get("analyzerId") == acu_config.analyzer_id:
                    return analyzer
            raise DataNotFoundException(
                f"Analyzer with id '{acu_config.analyzer_id}' not found"
            )
        except Exception as e:
            self._logger.error(
                f"Fetching created analyzers failed | {type(e)}: {str(e)}",
                exc_info=True,
            )
            raise InvalidOperationException(
                "Fetching created analyzers failed"
            )

    async def get_service_bus_message(
        self, payload: ReadSvcBusMessageDTO
    ) -> list[StatusUpdateDTO]:
        self._logger.info(f"Payload: {get_masked_json_str(payload)}")
        receiver = AsyncServiceBusReceiver(
            fully_qualified_namespace=payload.service_bus_config.fully_qualified_namespace,
            topic_name=payload.service_bus_config.topic_name,
            use_amqp_over_websockets=(
                True
                if payload.service_bus_config.transport_type
                == BusTransportType.WEBSOCKET
                else False
            ),
            named_access_key=payload.service_bus_config.named_access_key,
        )
        return await receiver.read_messages(payload.subscription)

    async def generate_manifest(
        self, payload: ManifestCreationDTO
    ) -> list[AcuModelCreationDTO]:
        """
        Generates manifest json for all models deployment from a blob storage container.
        Both the `analyzer.json` and `train` folder should be placed under any child path
        of analyzer-id named folder.
        """
        self._logger.info(f"Payload: {get_masked_json_str(payload)}")
        if payload.overwrite:
            existing_analyzer_ids = []
        else:
            client = AsyncAzureContentUnderstandingClient(
                payload.acu_config.endpoint,
                payload.acu_config.api_version,
                access_key=payload.acu_config.access_key,
                logger=self._logger,
                retry_status_list=ACU_RETRY_STATUS_LIST,
                retry_initial_delay=ACU_RETRY_INITIAL_DELAY,
                max_retries=ACU_MAX_RETRIES
            )
            existing_analyzers = await client.get_all_analyzers()
            existing_analyzer_ids = [
                a.get("analyzerId") for a in existing_analyzers
            ]
        blob_names = await self._repo.fetch_blob_names()
        blob_names.sort()
        output = []
        analyzer_id = None
        training_data_path_prefix = None
        analyzer_template_path = None
        grouped = groupby(blob_names, lambda x: x[0 : x.find("/")])
        for analyzer_id, grp in grouped:
            if analyzer_id in existing_analyzer_ids:
                continue
            for blob_name in grp:
                if blob_name.endswith("/analyzer.json"):
                    analyzer_template_path = blob_name
                elif "/train/" in blob_name:
                    training_data_path_prefix = os.path.dirname(blob_name)
                if analyzer_template_path and training_data_path_prefix:
                    output.append(
                        AcuModelCreationDTO(
                            acu_config=AcuConnectionConfig(
                                endpoint=payload.acu_config.endpoint,
                                api_version=payload.acu_config.api_version,
                                analyzer_id=analyzer_id,
                                access_key=payload.acu_config.access_key,
                            ),
                            training_storage_container_sas_url=payload.training_storage_container_sas_url,
                            analyzer_template_blob_path=analyzer_template_path,
                            training_data_path_prefix=training_data_path_prefix,
                            overwrite=payload.overwrite,
                            send_status_update=payload.send_status_update,
                            service_bus_config=payload.service_bus_config,
                        )
                    )
                    analyzer_template_path = None
                    training_data_path_prefix = None
                    break
        return output

    async def analyze_document(
        self, file: io.BytesIO, acu_conn_config: AcuConnectionConfig
    ) -> dict:
        self._logger.info(f"Payload: {get_masked_json_str(acu_conn_config)}")
        client = AsyncAzureContentUnderstandingClient(
            acu_conn_config.endpoint,
            acu_conn_config.api_version,
            access_key=acu_conn_config.access_key,
            logger=self._logger,
            retry_status_list=ACU_RETRY_STATUS_LIST,
            retry_initial_delay=ACU_RETRY_INITIAL_DELAY,
            max_retries=ACU_MAX_RETRIES
        )
        t1 = perf_counter()
        operation_location = await client.begin_analyze(
            acu_conn_config.analyzer_id,
            file,
        )
        response = await client.poll_result(
            operation_location,
            timeout_seconds=ACU_POLLING_TIMEOUT,
            polling_interval_seconds=ACU_POLLING_INTERVAL,
        )
        self._logger.info(
            f"Time taken to get ACU's response: {perf_counter() - t1}s"
        )
        return response
