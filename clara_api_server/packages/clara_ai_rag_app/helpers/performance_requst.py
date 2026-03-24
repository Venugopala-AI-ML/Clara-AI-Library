import abc
import logging
import time
from collections import Counter, defaultdict
from contextlib import AsyncExitStack, contextmanager
from functools import partial
from typing import Dict, Generator
from uuid import uuid4

import aioresult
import anyio
import anyio.abc
import click
import httpx
import humanfriendly
import requests
import urllib3
from azure.identity import ClientSecretCredential
from beartype.typing import Any
from pydantic import Field
from pydantic_settings import BaseSettings
from tqdm.auto import tqdm
from urlpath import URL

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
# ── logging ────────────────────────────────────────────────────────────────────
logging.basicConfig(
    level="INFO",
    format="%(asctime)s | %(filename)s::%(funcName)s::%(lineno)d | %(message)s",
)
logger = logging.getLogger(__name__)


# ── utilities ──────────────────────────────────────────────────────────────────
@contextmanager
def silence_azure_logging() -> Generator[None, None, None]:
    """Temporarily silence noisy Azure SDK loggers."""

    adjusted: Dict[str, int] = {}

    def _set_level(name: str, level: int = logging.WARNING) -> None:
        logger_ = logging.getLogger(name)
        adjusted[name] = logger_.level
        logger_.setLevel(max(logger_.level, level))

    for _name in ("azure", "urllib3", "httpx"):
        _set_level(_name)

    try:
        yield
    finally:
        for _name, prev in adjusted.items():
            logging.getLogger(_name).setLevel(prev)


# ── REST submission ────────────────────────────────────────────────────────────


class ScriptConfig(BaseSettings, abc.ABC):
    azure_tenant_id: str = Field(..., env="AZURE_TENANT_ID")
    azure_client_id: str = Field(..., env="AZURE_CLIENT_ID")
    azure_client_secret: str = Field(..., env="AZURE_CLIENT_SECRET")

    svc_bus_retry_limit: int | None = Field(3, env="SVC_BUS_RETRY_LIMIT")
    svc_bus_retry_interval: float | None = Field(
        5.0, env="SVC_BUS_RETRY_INTERVAL"
    )

    api_endpoint: str = Field(
        "http://localhost:5000/rag/api", env="API_ENDPOINT"
    )

    azure_storage_endpoint: str | None = Field(
        None, env="AZURE_STORAGE_ENDPOINT"
    )
    azure_storage_api_key: str | None = Field(
        None, env="AZURE_STORAGE_API_KEY"
    )
    azure_storage_container: str | None = Field(
        None, env="AZURE_STORAGE_CONTAINER"
    )
    azure_storage_output_container: str | None = Field(
        None, env="AZURE_STORAGE_OUTPUT_CONTAINER"
    )

    apply_text_analytics_enrichment: bool = Field(
        False, env="APPLY_TEXT_ANALYTICS_ENRICHMENT"
    )
    text_analytics_endpoint: str | None = Field(
        None, env="TEXT_ANALYTICS_ENDPOINT"
    )

    service_bus_connection_string: str | None = Field(
        None, env="SERVICE_BUS_CONNECTION_STRING"
    )
    service_bus_topic_name: str = Field(
        "notification", env="SERVICE_BUS_TOPIC_NAME"
    )
    service_bus_transport_type: str = Field(
        "amqp_over_websockets", env="SERVICE_BUS_TRANSPORT_TYPE"
    )
    service_bus_subscription_name: str | None = Field(
        None, env="SERVICE_BUS_SUBSCRIPTION_NAME"
    )

    azure_openai_endpoint: str | None = Field(
        None, env="AZURE_OPENAI_ENDPOINT"
    )
    azure_openai_api_key: str | None = Field(None, env="AZURE_OPENAI_API_KEY")
    azure_openai_embedding_deployment_name: str = Field(
        "text-embedding-3-large", env="AZURE_OPENAI_EMBEDDING_DEPLOYMENT_NAME"
    )
    azure_openai_embedding_model_name: str = Field(
        "text-embedding-3-large", env="AZURE_OPENAI_EMBEDDING_MODEL_NAME"
    )
    azure_openai_vector_dimensions: int = Field(
        3072, env="AZURE_OPENAI_VECTOR_DIMENSIONS"
    )
    azure_openai_completion_deployment_name: str | None = Field(
        None, env="AZURE_OPENAI_COMPLETION_DEPLOYMENT_NAME"
    )

    azure_search_endpoint: str | None = Field(
        None, env="AZURE_SEARCH_ENDPOINT"
    )
    azure_search_api_key: str | None = Field(None, env="AZURE_SEARCH_API_KEY")

    document_intelligence_endpoint: str | None = Field(
        None, env="DOCUMENT_INTELLIGENCE_ENDPOINT"
    )
    document_intelligence_api_key: str | None = Field(
        None, env="DOCUMENT_INTELLIGENCE_API_KEY"
    )
    document_intelligence_model_id: str = Field(
        "prebuilt-layout", env="DOCUMENT_INTELLIGENCE_MODEL_ID"
    )

    request_id: str | None = Field(None, env="REQUEST_ID")

    def get_auth_header(self) -> dict[str, str]:
        token = (
            ClientSecretCredential(
                self.azure_tenant_id,
                self.azure_client_id,
                self.azure_client_secret,
            )
            .get_token(f"{self.azure_client_id}/.default")
            .token
        )

        return {"Authorization": token}

    def to_ingestion_payload_dict(
        self, blob_path: str, index_name: str
    ) -> dict[str, Any]:
        """Convert the configuration to a dictionary suitable for payload."""
        json_data = {
            # .. unchanged payload ..
            "blob_config": {
                "endpoint": self.azure_storage_endpoint,
                "api_key": self.azure_storage_api_key,
                "source_blob_container": self.azure_storage_container,
                "source_blob_path": blob_path,
                "output_blob_container": self.azure_storage_output_container,
            },
            "chunking_config": {
                "chunk_by": "section",
                "apply_text_analytics_enrichment": self.apply_text_analytics_enrichment,
                "text_analytics_endpoint": self.text_analytics_endpoint,
            },
            "send_status_update": False,
            "service_bus_config": {
                "fully_qualified_namespace": self.service_bus_connection_string,
                "topic_name": self.service_bus_topic_name,
                "transport_type": self.service_bus_transport_type,
            },
            "embedding_config": {
                "endpoint": self.azure_openai_endpoint,
                "api_key": self.azure_openai_api_key,
                "deployment_name": self.azure_openai_embedding_deployment_name,
                "embedding_model_name": self.azure_openai_embedding_model_name,
                "vectorstore_dimensions": self.azure_openai_vector_dimensions,
            },
            "search_config": {
                "endpoint": self.azure_search_endpoint,
                "api_key": self.azure_search_api_key,
                "index_name": index_name,
            },
            "document_intelligence_config": {
                "endpoint": self.document_intelligence_endpoint,
                "api_key": self.document_intelligence_api_key,
                "model_id": self.document_intelligence_model_id,
            },
            "interpret_images_llm_vision": True,
            "completion_config": {
                "endpoint": self.azure_openai_endpoint,
                "api_key": self.azure_openai_api_key,
                "deployment_name": self.azure_openai_completion_deployment_name,
            },
        }
        return json_data

    def to_status_payload_dict(
        self, subscription: str, period_seconds: int
    ) -> dict[str, Any]:
        """Convert the configuration to a dictionary suitable for payload."""
        json_data = {
            "service_bus_config": {
                "fully_qualified_namespace": self.service_bus_connection_string,
                "topic_name": self.service_bus_topic_name,
                "transport_type": self.service_bus_transport_type,
            },
            "subscription": subscription,
            "period_seconds": period_seconds,
        }
        return json_data

    def get_ingestion_endpoint(self) -> URL:
        rag_api_url = URL(self.api_endpoint)
        ingestion_endpoint = rag_api_url / "ingestion"
        return ingestion_endpoint

    def get_status_endpoint(self) -> URL:
        rag_api_url = URL(self.api_endpoint)
        status_endpoint = rag_api_url / "read-svc-bus-messages"
        return status_endpoint


async def pbar_monitor_task(
    duration: int,
    # *,
    # task_status: anyio.abc.TaskStatus[tqdm] = anyio.TASK_STATUS_IGNORED
) -> None:
    pbar = tqdm(total=int(duration), desc="Progress", unit="s")
    # task_status.started(pbar)
    start_time = anyio.current_time()
    while True:
        time_elapsed = anyio.current_time() - start_time
        pbar.n = int(time_elapsed)
        pbar.refresh()
        if time_elapsed >= duration:
            break
        await anyio.sleep(0.25)
    pbar.close()


async def collect_ingestion_status(
    status_endpoint: URL,
    payload: dict[Any, Any],
    headers: dict[str, str],
    client: httpx.AsyncClient | None = None,
    silence_logging: bool = False,
) -> list[dict[str, Any]]:
    """Submit the status listener request and return the list of messages."""
    if not silence_logging:
        logger.info(
            f"Submitting status listener request to {status_endpoint} with payload: {payload}"
        )

    response: httpx.Response
    if client:
        response = await client.post(
            url=str(status_endpoint),
            json=payload,
            headers=headers,
            timeout=3600,
        )
    else:
        async with httpx.AsyncClient(verify=False, timeout=60) as client:
            response = await client.post(
                url=str(status_endpoint),
                json=payload,
                headers=headers,
                timeout=3600,
            )

    if response.status_code != 200:
        logger.error("Failed to submit status request: %s", response.text)
        return []

    try:
        return response.json().get("data", [])
    except ValueError:
        logger.error("Invalid JSON in status response: %s", response.text)
        return []


async def submit_ingestion_request(
    ingestion_endpoint: URL,
    payload: dict[Any, Any],
    headers: dict[str, str],
    client: httpx.AsyncClient | None = None,
    silence_logging: bool = False,
) -> tuple[bool, str]:
    """Submit the ingestion job and return the corresponding Rest-ID."""
    if not silence_logging:
        logger.info(
            f"Submitting ingestion request to {ingestion_endpoint} with payload: {payload}"
        )

    response: httpx.Response
    if client:
        response = await client.post(
            url=str(ingestion_endpoint),
            json=payload,
            headers=headers,
            timeout=60,
        )
    else:
        async with httpx.AsyncClient(verify=False, timeout=60) as client:
            response = await client.post(
                url=str(ingestion_endpoint),
                json=payload,
                headers=headers,
                timeout=60,
            )

    if response.status_code != 200:
        if not silence_logging:
            logger.error(
                "Failed to submit ingestion request: %s", response.text
            )
        return False, ""

    return response.status_code == 200, response.headers.get("x-rest-id", "")


async def performance_spike(
    payload: dict[Any, Any],
    headers: dict[str, str],
    ingestion_endpoint: URL,
    interval: float,
    duration: int,
    client: httpx.AsyncClient,
    tg: anyio.abc.TaskGroup,
):
    futures: list[aioresult.ResultCapture[bool]] = []
    i: int = 0
    start_time = anyio.current_time()
    while anyio.current_time() - start_time < duration:
        cycle_start = anyio.current_time()
        i += 1
        pfunc = partial(
            submit_ingestion_request,
            ingestion_endpoint=ingestion_endpoint,
            payload=payload,
            headers=headers,
            client=client,
            silence_logging=True,
        )
        fut: aioresult.ResultCapture[bool] = (
            aioresult.ResultCapture.start_soon(
                tg, pfunc, suppress_exception=True
            )
        )
        futures.append(fut)
        cycle_elapsed = anyio.current_time() - cycle_start
        sleep_time = interval - cycle_elapsed
        if sleep_time > 0:
            await anyio.sleep(sleep_time)
        else:
            await anyio.sleep(0)
    success_count = 0
    rest_map: dict[str, dict] = {}
    fut: aioresult.ResultCapture[bool]
    for fut in futures:
        try:
            await fut.wait_done()
            status, rest_id = fut.result()
            if status:
                rest_map[rest_id] = {
                    "rest_id": rest_id,
                    "is_completed": None,
                    "is_failed": None,
                    "error_message": None,
                }

                success_count += 1
        except Exception:
            pass
    return i, success_count, rest_map


async def perform_load_test(
    payload: dict[Any, Any],
    headers: dict[str, str],
    ingestion_endpoint: URL,
    status_endpoint: URL,
    status_payload: dict[Any, Any],
    listener_overtime: float,
    spike_interval: float,
    spike_duration: float,
    number_of_spikes: int = 1,
    spike_cooldown: float = 0.0,
) -> dict[str, Any]:
    total_duration = (
        number_of_spikes * (spike_duration + spike_cooldown)
    ) - spike_cooldown
    async with AsyncExitStack() as stack:
        tg: anyio.abc.TaskGroup = await stack.enter_async_context(
            anyio.create_task_group()
        )
        tg.start_soon(pbar_monitor_task, total_duration)
        client: httpx.AsyncClient = await stack.enter_async_context(
            httpx.AsyncClient(verify=False, timeout=180)
        )
        test_total_requests = 0
        test_successful_submits = 0
        test_rest_map: dict[str, dict] = {}
        for i in range(number_of_spikes):
            is_last_spike = i == (number_of_spikes - 1)
            total_requests, successful_submits, rest_map = (
                await performance_spike(
                    payload=payload,
                    headers=headers,
                    ingestion_endpoint=ingestion_endpoint,
                    interval=spike_interval,
                    duration=spike_duration,
                    client=client,
                    tg=tg,
                )
            )
            test_total_requests += total_requests
            test_successful_submits += successful_submits
            test_rest_map.update(rest_map)
            if not is_last_spike:
                await anyio.sleep(spike_cooldown)  # Cooldown between spikes
        await anyio.sleep(1)  # Give some time for the requests to settle
        # -------- existing code ends here --------
        logger.info(
            f"sleeping for {listener_overtime} seconds before pulling status messages"
        )
        await anyio.sleep(listener_overtime)

        logger.info(f"Pulling status messages from service bus...")
        status_future = aioresult.ResultCapture.start_soon(
            tg,  # same TaskGroup
            collect_ingestion_status,  # your status function
            status_endpoint,
            status_payload,
            headers,
            client,
            True,  # silence logging for this call
            suppress_exception=False,  # let errors propagate if you want
        )
        await status_future.wait_done()  # wait for it to finish
        status_report = status_future.result()

        valid_ids = set(test_rest_map)
        filtered_status = [
            m for m in status_report if m["rest_id"] in valid_ids
        ]

        # group every status row we received
        by_request: defaultdict[str, list[dict]] = defaultdict(list)
        for msg in filtered_status:
            by_request[msg["rest_id"]].append(msg)

        # collapse each request to its “final” status
        collapsed: dict[str, dict] = {}
        for rid, rows in by_request.items():
            collapsed[rid] = {
                "rest_id": rid,
                "is_completed": any(m["is_completed"] for m in rows),
                "is_error": any(m["is_error"] for m in rows),
                "error_message": next(
                    (
                        m["error_message"]
                        for m in reversed(rows)
                        if m["error_message"]
                    ),
                    None,
                ),
            }

        # replace the old per-submit map with the collapsed one
        test_rest_map = collapsed
        failed_to_submit = test_total_requests - test_successful_submits
        completed_processing = sum(
            1 for entry in test_rest_map.values() if entry["is_completed"]
        )
        failed_processing = sum(
            1 for entry in test_rest_map.values() if entry["is_error"]
        )
        explicit_results = completed_processing + failed_processing
        status_unknown = test_successful_submits - explicit_results

        error_counts = Counter(
            entry["error_message"]
            for entry in test_rest_map.values()
            if entry["error_message"]
        )

        summary = {
            "total_requests": test_total_requests,
            "successful_submits": test_successful_submits,
            "failed_to_submit": failed_to_submit,
            "explicitly_completed_processing": completed_processing,
            "explicitly_failed_processing": failed_processing,
            "status_unknown": status_unknown,
            "error_summary": dict(error_counts),
        }
        return summary


@click.command()
@click.option(
    "--load-test",
    is_flag=True,
    default=False,
    help="Run the script in load test mode.",
)
@click.option(
    "--req-rate-count",
    default=5,
    type=float,
    help="Number of requests per rate unit (default: 5).",
)
@click.option(
    "--req-rate-dur",
    default=1,
    type=float,
    help="Duration for the request rate (default: 1).",
)
@click.option(
    "--req-rate-unit",
    default="sec",
    type=click.Choice(["sec", "min"]),
    help="Unit for request rate duration (default: sec).",
)
@click.option(
    "--spike-duration",
    default=1,
    type=int,
    help="Duration for the script to run (default: 1).",
)
@click.option(
    "--duration-unit",
    default="min",
    type=click.Choice(["sec", "min"]),
    help="Unit for duration (default: min).",
)
@click.option(
    "--spike-cooldown",
    default=0,
    type=int,
    help="Cooldown period for spike requests (default: 0.0).",
)
@click.option(
    "--number-of-spikes",
    default=1,
    type=int,
    help="Number of spikes to simulate (default: 0.0).",
)
@click.option(
    "--azure-tenant-id",
    default=None,
    required=False,
    envvar="AZURE_TENANT_ID",
    help="Azure tenant ID used for authentication.",
)
@click.option(
    "--azure-client-id",
    default=None,
    required=False,
    envvar="AZURE_CLIENT_ID",
    help="Azure client ID used for authentication.",
)
@click.option(
    "--azure-client-secret",
    default=None,
    required=False,
    envvar="AZURE_CLIENT_SECRET",
    help="Azure client secret used for authentication.",
)
@click.option(
    "--svc-bus-retry-limit",
    default=None,
    required=False,
    envvar="SVC_BUS_RETRY_LIMIT",
    type=int,
    help="Number of retries for Service Bus message retrieval.",
)
@click.option(
    "--svc-bus-retry-interval",
    default=None,
    required=False,
    envvar="SVC_BUS_RETRY_INTERVAL",
    type=float,
    help="Interval (in seconds) between Service Bus message retrieval attempts.",
)
@click.option(
    "--api-endpoint",
    default=None,
    required=False,
    envvar="API_ENDPOINT",
    help="API endpoint for the RAG ingestion service.",
)
@click.option(
    "--azure-storage-endpoint",
    default=None,
    required=False,
    envvar="AZURE_STORAGE_ENDPOINT",
    help="Azure Storage endpoint for blob storage.",
)
@click.option(
    "--azure-storage-api-key",
    default=None,
    required=False,
    envvar="AZURE_STORAGE_API_KEY",
    help="Azure Storage API key for authentication.",
)
@click.option(
    "--azure-storage-container",
    default=None,
    required=False,
    envvar="AZURE_STORAGE_CONTAINER",
    help="Azure Storage container name for blob storage.",
)
@click.option(
    "--azure-storage-output-container",
    default=None,
    required=False,
    envvar="AZURE_STORAGE_OUTPUT_CONTAINER",
    help="Azure Storage output container name for blob storage.",
)
@click.option(
    "--apply-text-analytics-enrichment",
    default=None,
    required=False,
    envvar="APPLY_TEXT_ANALYTICS_ENRICHMENT",
    is_flag=True,
    help="Apply text analytics enrichment to the ingestion process.",
)
@click.option(
    "--text-analytics-endpoint",
    default=None,
    required=False,
    envvar="TEXT_ANALYTICS_ENDPOINT",
    help="Azure Text Analytics endpoint for enrichment.",
)
@click.option(
    "--service-bus-connection-string",
    default=None,
    required=False,
    envvar="SERVICE_BUS_CONNECTION_STRING",
    help="Azure Service Bus connection string for messaging.",
)
@click.option(
    "--service-bus-topic-name",
    default=None,
    required=False,
    envvar="SERVICE_BUS_TOPIC_NAME",
    help="Azure Service Bus topic name for messaging.",
)
@click.option(
    "--service-bus-transport-type",
    default=None,
    required=False,
    envvar="SERVICE_BUS_TRANSPORT_TYPE",
    help="Transport type for Azure Service Bus (e.g., amqp_over_websockets).",
)
@click.option(
    "--service-bus-subscription-name",
    default=None,
    required=False,
    envvar="SERVICE_BUS_SUBSCRIPTION_NAME",
    help="Azure Service Bus subscription name for messaging.",
)
@click.option(
    "--azure-openai-endpoint",
    default=None,
    required=False,
    envvar="AZURE_OPENAI_ENDPOINT",
    help="Azure OpenAI endpoint for embedding and completion.",
)
@click.option(
    "--azure-openai-api-key",
    default=None,
    required=False,
    envvar="AZURE_OPENAI_API_KEY",
    help="Azure OpenAI API key for authentication.",
)
@click.option(
    "--azure-openai-embedding-deployment-name",
    default=None,
    required=False,
    envvar="AZURE_OPENAI_EMBEDDING_DEPLOYMENT_NAME",
    help="Azure OpenAI deployment name for embedding.",
)
@click.option(
    "--azure-openai-embedding-model-name",
    default=None,
    required=False,
    envvar="AZURE_OPENAI_EMBEDDING_MODEL_NAME",
    help="Azure OpenAI model name for embedding.",
)
@click.option(
    "--azure-openai-vector-dimensions",
    default=None,
    required=False,
    envvar="AZURE_OPENAI_VECTOR_DIMENSIONS",
    type=int,
    help="Azure OpenAI vector dimensions for embedding.",
)
@click.option(
    "--azure-openai-completion-deployment-name",
    default=None,
    required=False,
    envvar="AZURE_OPENAI_COMPLETION_DEPLOYMENT_NAME",
    help="Azure OpenAI deployment name for completion.",
)
@click.option(
    "--azure-search-endpoint",
    default=None,
    required=False,
    envvar="AZURE_SEARCH_ENDPOINT",
    help="Azure Cognitive Search endpoint for indexing.",
)
@click.option(
    "--azure-search-api-key",
    default=None,
    required=False,
    envvar="AZURE_SEARCH_API_KEY",
    help="Azure Cognitive Search API key for authentication.",
)
@click.option(
    "--document-intelligence-endpoint",
    default=None,
    required=False,
    envvar="DOCUMENT_INTELLIGENCE_ENDPOINT",
    help="Azure Document Intelligence endpoint for processing.",
)
@click.option(
    "--document-intelligence-api-key",
    default=None,
    required=False,
    envvar="DOCUMENT_INTELLIGENCE_API_KEY",
    help="Azure Document Intelligence API key for authentication.",
)
@click.option(
    "--document-intelligence-model-id",
    default=None,
    required=False,
    envvar="DOCUMENT_INTELLIGENCE_MODEL_ID",
    help="Azure Document Intelligence model ID for processing.",
)
@click.option(
    "--request-id",
    default=None,
    required=False,
    envvar="REQUEST_ID",
    help="Unique identifier for the request, used for tracking.",
)
@click.option(
    "--listener-overtime",
    default=1,
    required=False,
    envvar="LISTENER_OVERTIME",
    help="Overtime duration for the listener.",
)
def main(
    load_test: bool = False,
    req_rate_count: int | float = 5,
    req_rate_dur: int | float = 1,
    req_rate_unit: str = "sec",
    spike_duration: int | float = 1,
    duration_unit: str = "min",
    listener_overtime: int | float = 1,
    spike_cooldown: int | float = 0,
    number_of_spikes: int = 1,
    **kwargs: dict[Any, Any],
) -> None:
    try:
        with silence_azure_logging():
            provided_args = {}
            for key, value in kwargs.items():
                if value is not None:
                    provided_args[key] = value
            settings = ScriptConfig(**provided_args)
            payload = settings.to_ingestion_payload_dict(
                blob_path="US_DPP_Handbook_Research_Development.pdf",
                index_name="rag-performance-test-index",
            )
            spike_duration = humanfriendly.parse_timespan(
                f"{spike_duration} {duration_unit}"
            )
            listener_overtime = humanfriendly.parse_timespan(
                f"{listener_overtime} {duration_unit}"
            )
            spike_cooldown = humanfriendly.parse_timespan(
                f"{spike_cooldown} {duration_unit}"
            )
            status_payload = settings.to_status_payload_dict(
                subscription="rag-performance-2",
                period_seconds=60,
            )
            headers = settings.get_auth_header()
            ingestion_endpoint = settings.get_ingestion_endpoint()
            status_endpoint = settings.get_status_endpoint()

            if not load_test:
                logger.info(
                    "Submitting ingestion request: manifest=%s, index=%s",
                )
                pfunc = partial(
                    submit_ingestion_request,
                    ingestion_endpoint=ingestion_endpoint,
                    payload=payload,
                    headers=headers,
                )
                result = anyio.run(pfunc)
                if result:
                    logger.info(
                        "Ingestion submitted successfully. Rest-ID: %s", result
                    )
                else:
                    logger.error("Ingestion submission failed.")
            else:
                logger.info(
                    f"request rate: {req_rate_count} req per {req_rate_dur} {req_rate_unit}"
                )
                logger.info(f"Number of spikes: {number_of_spikes}")
                logger.info(f"Spike Duration: {spike_duration} seconds")
                logger.info(f"Spike Cooldown: {spike_cooldown} seconds")
                logger.info(
                    f"Total Duration: {((spike_duration + spike_cooldown) * number_of_spikes) - spike_cooldown} seconds"
                )
                rate_duration = float(
                    humanfriendly.parse_timespan(
                        f"{req_rate_dur} {req_rate_unit}"
                    )
                )
                spike_interval = rate_duration / float(req_rate_count)
                logger.info(
                    f"Interval between requests: {spike_interval:.3f} seconds"
                )
                pfunc = partial(
                    perform_load_test,
                    payload=payload,
                    headers=headers,
                    ingestion_endpoint=ingestion_endpoint,
                    status_endpoint=status_endpoint,
                    status_payload=status_payload,
                    listener_overtime=listener_overtime,
                    spike_interval=spike_interval,
                    spike_duration=spike_duration,
                    number_of_spikes=number_of_spikes,
                    spike_cooldown=spike_cooldown,
                )
                summary = anyio.run(pfunc)
                print(f"Test completed: {summary}")
    except Exception as e:  # noqa: BLE001
        logger.exception("Unexpected error while processing request.")
        raise


if __name__ == "__main__":
    main()
