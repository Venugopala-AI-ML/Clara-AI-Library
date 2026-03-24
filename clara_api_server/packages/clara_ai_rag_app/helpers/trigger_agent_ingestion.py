from __future__ import annotations

import argparse
import json
import logging
import os
from contextlib import contextmanager
from dataclasses import dataclass
from os import environ as env
from typing import Dict, Generator, Sequence
from uuid import uuid4

import requests
from azure.identity import ClientSecretCredential

# ── logging ────────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=env.get("LOG_LEVEL", "INFO"),
    format="%(asctime)s | %(filename)s::%(funcName)s::%(lineno)d | %(message)s",
)
logger = logging.getLogger(__name__)


# ── data classes ───────────────────────────────────────────────────────────────
@dataclass
class Error:
    error_msg: str
    error_trace: str | None = None


# ── environment / config ───────────────────────────────────────────────────────


def _refresh_globals_from_env() -> None:
    global API_ENDPOINT, AZURE_TENANT_ID, AZURE_CLIENT_ID, AZURE_CLIENT_SECRET, SVC_BUS_RETRY_INTERVAL, SVC_BUS_RETRY_LIMIT
    API_ENDPOINT = env.get("API_ENDPOINT", "http://localhost:5000/rag/api")
    AZURE_TENANT_ID = env.get("AZURE_TENANT_ID")
    AZURE_CLIENT_ID = env.get("AZURE_CLIENT_ID")
    AZURE_CLIENT_SECRET = env.get("AZURE_CLIENT_SECRET")
    SVC_BUS_RETRY_LIMIT = int(env.get("SVC_BUS_RETRY_LIMIT", 96))
    SVC_BUS_RETRY_INTERVAL = int(env.get("SVC_BUS_RETRY_INTERVAL", 10))


OPTIONAL_ENV_ARGS = {
    "--azure-tenant-id": (
        "AZURE_TENANT_ID",
        "Azure tenant ID used for authentication.",
    ),
    "--azure-client-id": (
        "AZURE_CLIENT_ID",
        "Azure client ID used for authentication.",
    ),
    "--azure-client-secret": (
        "AZURE_CLIENT_SECRET",
        "Azure client secret used for authentication.",
    ),
    "--svc-bus-retry-limit": (
        "SVC_BUS_RETRY_LIMIT",
        "Number of retries for Service Bus message retrieval.",
    ),
    "--svc-bus-retry-interval": (
        "SVC_BUS_RETRY_INTERVAL",
        "Interval (in seconds) between Service Bus message retrieval attempts.",
    ),
    "--api-endpoint": (
        "API_ENDPOINT",
        "API endpoint for the RAG ingestion service.",
    ),
    "--azure-storage-endpoint": (
        "AZURE_STORAGE_ENDPOINT",
        "Azure Storage endpoint for blob storage.",
    ),
    "--azure-storage-api-key": (
        "AZURE_STORAGE_API_KEY",
        "Azure Storage API key for authentication.",
    ),
    "--azure-storage-container": (
        "AZURE_STORAGE_CONTAINER",
        "Azure Storage container name for blob storage.",
    ),
    "--azure-storage-output-container": (
        "AZURE_STORAGE_OUTPUT_CONTAINER",
        "Azure Storage output container name for blob storage.",
    ),
    "--apply-text-analytics-enrichment": (
        "APPLY_TEXT_ANALYTICS_ENRICHMENT",
        "Apply text analytics enrichment to the ingestion process.",
    ),
    "--text-analytics-endpoint": (
        "TEXT_ANALYTICS_ENDPOINT",
        "Azure Text Analytics endpoint for enrichment.",
    ),
    "--service-bus-connection-string": (
        "SERVICE_BUS_CONNECTION_STRING",
        "Azure Service Bus connection string for messaging.",
    ),
    "--service-bus-topic-name": (
        "SERVICE_BUS_TOPIC_NAME",
        "Azure Service Bus topic name for messaging.",
    ),
    "--service-bus-transport-type": (
        "SERVICE_BUS_TRANSPORT_TYPE",
        "Transport type for Azure Service Bus (e.g., amqp_over_websockets).",
    ),
    "--service-bus-subscription-name": (
        "SERVICE_BUS_SUBSCRIPTION_NAME",
        "Azure Service Bus subscription name for messaging.",
    ),
    "--azure-openai-endpoint": (
        "AZURE_OPENAI_ENDPOINT",
        "Azure OpenAI endpoint for embedding and completion.",
    ),
    "--azure-openai-api-key": (
        "AZURE_OPENAI_API_KEY",
        "Azure OpenAI API key for authentication.",
    ),
    "--azure-openai-embedding-deployment-name": (
        "AZURE_OPENAI_EMBEDDING_DEPLOYMENT_NAME",
        "Azure OpenAI deployment name for embedding.",
    ),
    "--azure-openai-embedding-model-name": (
        "AZURE_OPENAI_EMBEDDING_MODEL_NAME",
        "Azure OpenAI model name for embedding.",
    ),
    "--azure-openai-vector-dimensions": (
        "AZURE_OPENAI_VECTOR_DIMENSIONS",
        "Azure OpenAI vector dimensions for embedding.",
    ),
    "--azure-openai-completion-deployment-name": (
        "AZURE_OPENAI_COMPLETION_DEPLOYMENT_NAME",
        "Azure OpenAI deployment name for completion.",
    ),
    "--azure-search-endpoint": (
        "AZURE_SEARCH_ENDPOINT",
        "Azure Cognitive Search endpoint for indexing.",
    ),
    "--azure-search-api-key": (
        "AZURE_SEARCH_API_KEY",
        "Azure Cognitive Search API key for authentication.",
    ),
    "--document-intelligence-endpoint": (
        "DOCUMENT_INTELLIGENCE_ENDPOINT",
        "Azure Document Intelligence endpoint for processing.",
    ),
    "--document-intelligence-api-key": (
        "DOCUMENT_INTELLIGENCE_API_KEY",
        "Azure Document Intelligence API key for authentication.",
    ),
    "--document-intelligence-model-id": (
        "DOCUMENT_INTELLIGENCE_MODEL_ID",
        "Azure Document Intelligence model ID for processing.",
    ),
    "--request-id": (
        "REQUEST_ID",
        "Unique identifier for the request, used for tracking.",
    ),
}


def _add_optional_env_args(parser: argparse.ArgumentParser) -> None:
    """
    Add --flag arguments whose defaults come from an ENV var of the same setting.
    """
    for flag, (env_key, help_) in OPTIONAL_ENV_ARGS.items():
        parser.add_argument(
            flag,
            dest=env_key.lower(),  # e.g. service_bus_connection_string
            default=os.getenv(
                env_key
            ),  # allow existing $ENV to be the default
            help=f"{help_} " f"(overrides ${env_key} if supplied).",
        )


def _populate_env_from_args(args: argparse.Namespace) -> None:
    """
    For every optional env arg that was explicitly passed, copy it into os.environ
    so that downstream SDKs or child processes can pick it up as usual.
    """
    for flag, (env_key, _) in OPTIONAL_ENV_ARGS.items():
        attr = env_key.lower()
        val_from_cli = getattr(args, attr)
        if val_from_cli is not None:
            os.environ[env_key] = (
                val_from_cli  # mutate the process environment
            )
            logger.debug("Set %s from CLI argument.", env_key)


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


def _get_auth_header() -> dict[str, str]:
    token = (
        ClientSecretCredential(
            AZURE_TENANT_ID, AZURE_CLIENT_ID, AZURE_CLIENT_SECRET
        )
        .get_token(f"{AZURE_CLIENT_ID}/.default")
        .token
    )

    return {"X-Rest-Id": str(uuid4()), "Authorization": token}


# ── REST submission ────────────────────────────────────────────────────────────


def _submit_batch_ingestion_request(
    manifest_blob_path: str, index_name: str
) -> str | Error:
    """Submit the batch ingestion job and return the corresponding Rest-ID."""

    json_data = {
        # .. unchanged payload ..
        "blob_config": {
            "endpoint": env.get("AZURE_STORAGE_ENDPOINT"),
            "api_key": env.get("AZURE_STORAGE_API_KEY"),
            "source_blob_container": env.get("AZURE_STORAGE_CONTAINER"),
            "source_blob_path": manifest_blob_path,
            "output_blob_container": env.get("AZURE_STORAGE_OUTPUT_CONTAINER"),
        },
        "chunking_config": {
            "chunk_by": "section",
            "apply_text_analytics_enrichment": env.get(
                "APPLY_TEXT_ANALYTICS_ENRICHMENT", "false"
            ).lower()
            == "true",
            "text_analytics_endpoint": env.get("TEXT_ANALYTICS_ENDPOINT"),
        },
        "send_status_update": True,
        "service_bus_config": {
            "fully_qualified_namespace": env.get(
                "SERVICE_BUS_CONNECTION_STRING"
            ),
            "topic_name": env.get("SERVICE_BUS_TOPIC_NAME", "notification"),
            "transport_type": env.get(
                "SERVICE_BUS_TRANSPORT_TYPE", "amqp_over_websockets"
            ),
        },
        "embedding_config": {
            "endpoint": env.get("AZURE_OPENAI_ENDPOINT"),
            "api_key": env.get("AZURE_OPENAI_API_KEY"),
            "deployment_name": env.get(
                "AZURE_OPENAI_EMBEDDING_DEPLOYMENT_NAME",
                "text-embedding-3-large",
            ),
            "embedding_model_name": env.get(
                "AZURE_OPENAI_EMBEDDING_MODEL_NAME", "text-embedding-3-large"
            ),
            "vectorstore_dimensions": int(
                env.get("AZURE_OPENAI_VECTOR_DIMENSIONS", 3072)
            ),
        },
        "search_config": {
            "endpoint": env.get("AZURE_SEARCH_ENDPOINT"),
            "api_key": env.get("AZURE_SEARCH_API_KEY"),
            "index_name": index_name,
        },
        "document_intelligence_config": {
            "endpoint": env.get("DOCUMENT_INTELLIGENCE_ENDPOINT"),
            "api_key": env.get("DOCUMENT_INTELLIGENCE_API_KEY"),
            "model_id": env.get(
                "DOCUMENT_INTELLIGENCE_MODEL_ID", "prebuilt-layout"
            ),
        },
        "upload_output_artifacts": ["embedded_chunks"],
        "interpret_images_llm_vision": True,
        "completion_config": {
            "endpoint": env.get("AZURE_OPENAI_ENDPOINT"),
            "api_key": env.get("AZURE_OPENAI_API_KEY"),
            "deployment_name": env.get(
                "AZURE_OPENAI_COMPLETION_DEPLOYMENT_NAME"
            ),
        },
    }

    response = requests.post(
        f"{API_ENDPOINT}/ingestion/batch",
        json=json_data,
        headers=_get_auth_header(),
        verify=False,
        timeout=60,
    )

    if response.status_code == 200:
        rest_id = response.headers["X-Rest-Id"]
        logger.info("%s", response.json().get("message"))
        logger.info("rest-id: %s", rest_id)
        return rest_id
    else:
        logger.error("%s", response.text)
        return Error(response.text)


def _submit_batch_migration_request(
    manifest_blob_path: str, index_name: str
) -> str | Error:
    """Submit the batch ingestion job and return the corresponding Rest-ID."""

    json_data = {
        # .. unchanged payload ..
        "blob_config": {
            "endpoint": env.get("AZURE_STORAGE_ENDPOINT"),
            "api_key": env.get("AZURE_STORAGE_API_KEY"),
            "source_blob_container": env.get("AZURE_STORAGE_CONTAINER"),
            "source_blob_path": manifest_blob_path,
            "output_blob_container": env.get("AZURE_STORAGE_OUTPUT_CONTAINER"),
        },
        "send_status_update": True,
        "service_bus_config": {
            "fully_qualified_namespace": env.get(
                "SERVICE_BUS_CONNECTION_STRING"
            ),
            "topic_name": env.get("SERVICE_BUS_TOPIC_NAME", "notification"),
            "transport_type": env.get(
                "SERVICE_BUS_TRANSPORT_TYPE", "amqp_over_websockets"
            ),
        },
        "search_config": {
            "endpoint": env.get("AZURE_SEARCH_ENDPOINT"),
            "api_key": env.get("AZURE_SEARCH_API_KEY"),
            "index_name": index_name,
        },
    }

    auth_header = _get_auth_header()
    auth_header["X-Rest-Id"] = env.get("REQUEST_ID")

    response = requests.post(
        f"{API_ENDPOINT}/ingestion/upload-chunks/batch",
        json=json_data,
        headers=auth_header,
        verify=False,
        timeout=60,
    )

    if response.status_code == 200:
        rest_id = response.headers["X-Rest-Id"]
        logger.info("%s", response.json().get("message"))
        logger.info("rest-id: %s", rest_id)
        return rest_id
    else:
        logger.error("%s", response.text)
        return Error(response.text)


def _submit_index_statistics_request(
    manifest_blob_path: str, index_name: str
) -> str | Error:
    """Submit the batch ingestion job and return the corresponding Rest-ID."""

    json_data = {
        "search_config": {
            "endpoint": env.get("AZURE_SEARCH_ENDPOINT"),
            "api_key": env.get("AZURE_SEARCH_API_KEY"),
            "index_name": index_name,
        }
    }

    response = requests.post(
        f"{API_ENDPOINT}/index-statistics",
        json=json_data,
        headers=_get_auth_header(),
        verify=False,
        timeout=60,
    )

    if response.status_code == 200:
        rest_id = response.headers["X-Rest-Id"]
        response_obj = response.json()
        logger.info("%s", response_obj.get("message"))
        logger.info("rest-id: %s", rest_id)
        return response_obj.get("data")
    else:
        logger.error("%s", response.text)
        return Error(response.text)


def _delete_indexed_documents(
    index_name: str, delete_filter: str
) -> str | Error:
    """Submit the batch ingestion job and return the corresponding Rest-ID."""

    json_data = {
        "filter": delete_filter,
        "search_config": {
            "endpoint": env.get("AZURE_SEARCH_ENDPOINT"),
            "api_key": env.get("AZURE_SEARCH_API_KEY"),
            "index_name": index_name,
        },
    }

    response = requests.delete(
        f"{API_ENDPOINT}/documents",
        json=json_data,
        headers=_get_auth_header(),
        verify=False,
        timeout=60,
    )

    if response.status_code == 200:
        rest_id = response.headers["X-Rest-Id"]
        response_obj = response.json()
        logger.info("%s", response_obj.get("message"))
        logger.info("rest-id: %s", rest_id)
        return rest_id
    else:
        logger.error("%s", response.text)
        return Error(response.text)


def main(argv_in: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description="Submit a batch ingestion job for a blob manifest."
    )
    parser.add_argument(
        "manifest_blob_path",
        help="Path within the storage container to the manifest JSON/CSV file.",
    )
    parser.add_argument(
        "index_name",
        help="Name of the Azure Cognitive Search index to populate.",
    )
    parser.add_argument(
        "operation",
        choices=["ingestion", "migration", "statistics", "delete"],
        default="ingestion",
        help="Operation to perform: 'ingestion' for new data, 'migration' for moving data, or 'statistics' for index analysis.",
    )
    parser.add_argument(
        "delete_filter",
        help="Filter to apply when deleting indexed documents.",
    )

    _add_optional_env_args(parser)

    args = parser.parse_args(argv_in)
    _populate_env_from_args(args)
    _refresh_globals_from_env()

    logger.info(
        "Submitting ingestion request: manifest=%s, index=%s",
        args.manifest_blob_path,
        args.index_name,
    )

    try:
        if args.operation == "ingestion":
            with silence_azure_logging():
                result = _submit_batch_ingestion_request(
                    args.manifest_blob_path, args.index_name
                )

            if isinstance(result, Error):
                logger.error(
                    "Ingestion submission failed: %s", result.error_msg
                )
                if result.error_trace:
                    logger.debug("Traceback:\n%s", result.error_trace)
                return
            else:
                logger.info(
                    "Ingestion submitted successfully. Rest-ID: %s", result
                )
                return
        elif args.operation == "migration":
            with silence_azure_logging():
                result = _submit_batch_migration_request(
                    args.manifest_blob_path, args.index_name
                )
            if isinstance(result, Error):
                logger.error(
                    "Ingestion submission failed: %s", result.error_msg
                )
                if result.error_trace:
                    logger.debug("Traceback:\n%s", result.error_trace)
                return
            else:
                logger.info(
                    "Migration submitted successfully. Rest-ID: %s", result
                )
                return
        elif args.operation == "statistics":
            with silence_azure_logging():
                result = _submit_index_statistics_request(
                    args.manifest_blob_path, args.index_name
                )
            if isinstance(result, Error):
                logger.error("Statistics request failed: %s", result.error_msg)
                if result.error_trace:
                    logger.debug("Traceback:\n%s", result.error_trace)
                return
            else:
                logger.info(
                    "Index statistics retrieved successfully. Data:\n%s",
                    json.dumps(result, indent=2),
                )
                return
        elif args.operation == "delete":
            with silence_azure_logging():
                result = _delete_indexed_documents(
                    args.index_name, args.delete_filter
                )
            if isinstance(result, Error):
                logger.error("Delete documents request: %s", result.error_msg)
                if result.error_trace:
                    logger.debug("Traceback:\n%s", result.error_trace)
                return
            else:
                logger.info(
                    "Successfully deleted documents. Rest-ID: %s", result
                )
                return

    except Exception as e:  # noqa: BLE001
        logger.exception("Unexpected error while processing request.")
        raise


if __name__ == "__main__":
    main()
