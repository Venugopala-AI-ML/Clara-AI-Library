import logging
import time
from dataclasses import dataclass
from os import environ as env
from sys import argv
from uuid import uuid4

import requests
from azure.identity import ClientSecretCredential

logging.basicConfig(
    level=env.get("LOG_LEVEL", "INFO"),
    format="%(asctime)s | %(filename)s::%(funcName)s::%(lineno)d | %(message)s",
)


@dataclass
class Error:
    error_msg: str
    error_trace: str | None = None


api_endpoint = env.get(
    "API_ENDPOINT", "http://localhost:5000/doc-analyzer/api/v1"
)

svc_bus_retry_limit = int(env.get("SVC_BUS_RETRY_LIMIT", 20))
svc_bus_retry_interval = int(env.get("SVC_BUS_RETRY_INTERVAL", 3))


def _get_auth_header():
    headers = {"X-Rest-Id": str(uuid4())}
    headers["Authorization"] = (
        ClientSecretCredential(
            env.get("AZ_TENANT_ID"), env.get("AZ_CLIENT_ID"), env.get("AZ_CLIENT_SECRET")
        )
        .get_token(f"{env.get('AZ_CLIENT_ID')}/.default")
        .token
    )
    return headers


def _read_svc_bus_message(rest_id: str) -> bool | Error:
    svc_input = {
        "service_bus_config": {
            "fully_qualified_namespace": env.get("SVC_BUS_CONN_STR"),
            "topic_name": env.get("SVC_BUS_TOPIC", "acu-models-status"),
            "transport_type": env.get("SVC_BUS_TRANSPORT_TYPE", "amqp"),
        },
        "subscription": env.get("SVC_BUS_SUBSCRIPTION", "acu-models-status"),
    }
    for i in range(svc_bus_retry_limit):
        response = requests.post(
            api_endpoint + "/read-svc-bus-messages",
            json=svc_input,
            headers=_get_auth_header(),
            verify=False,
        )
        if response.status_code == 200:
            messages = response.json()["data"]
            logging.info(f"Messages received: {messages}")
            for msg in messages:
                if msg.get("rest_id") == rest_id:
                    if msg.get("is_completed") and msg.get(
                        "on_step"
                    ) == msg.get("total_steps"):
                        return True
                    elif msg.get("is_error"):
                        logging.error(msg.get("error_message"))
                        return Error(msg.get("error_message"))
                    else:
                        logging.info(
                            f"In progress. Retrying in {svc_bus_retry_interval}s..."
                        )
                        time.sleep(svc_bus_retry_interval)
        else:
            logging.info(response.text)
            return Error(response.text)
    return False


def create_model(
    training_storage_container_sas_url: str,
    analyzer_id: str,
    overwrite: bool = False,
):
    logging.info("Starting model creation process...")
    t0 = time.time()
    json_data = {
        "acu_config": {
            "endpoint": env.get("ACU_ENDPOINT"),
            "api_version": env.get("ACU_API_VERSION", "2024-12-01-preview"),
            "access_key": env.get("ACU_KEY"),
        },
        "training_storage_container_sas_url": training_storage_container_sas_url,
        "overwrite": overwrite,
        "send_status_update": True,
        "service_bus_config": {
            "fully_qualified_namespace": env.get("SVC_BUS_CONN_STR"),
            "topic_name": env.get("SVC_BUS_TOPIC", "acu-models-status"),
            "transport_type": env.get("SVC_BUS_TRANSPORT_TYPE", "amqp"),
        },
    }

    create_model_inputs: list = None
    response = requests.post(
        api_endpoint + "/generate-manifest/acu",
        json=json_data,
        headers=_get_auth_header(),
        verify=False,
    )
    if response.status_code == 200:
        create_model_inputs = response.json()["data"]
        logging.info(f"Below manifest received: {create_model_inputs}")
        analyzer = next(
            (
                a
                for a in create_model_inputs
                if a.get("acu_config").get("analyzer_id") == analyzer_id
            ),
            None,
        )
        if not analyzer:
            logging.info(
                f"Model '{analyzer_id}' is already deployed. Exiting the process..."
            )
            return
    else:
        logging.info(response.text)
        raise RuntimeError(response.text)
    if not create_model_inputs:
        raise ValueError("Manifest is empty")
    rest_id = None
    logging.info(f"Submitting model creation request for '{analyzer_id}'...")
    response = requests.post(
        api_endpoint + "/create-model/acu",
        json=analyzer,
        headers=_get_auth_header(),
        verify=False,
    )
    if response.status_code == 200:
        logging.info(response.json()["message"])
        rest_id = response.headers["X-Rest-Id"]
        logging.info(f"Rest id: {rest_id}")
    else:
        logging.info(response.text)
        return Error(response.text)
    if not rest_id:
        logging.info(
            "Rest Id not present in response header. Unable to track status through service bus."
        )
        return
    res = _read_svc_bus_message(rest_id)
    if res == True:
        logging.error(f"Model '{analyzer_id}' created successfully.")
    elif isinstance(res, Error):
        logging.error(
            f"Model '{analyzer_id}' creation failed | {res.error_msg}"
        )
    logging.info(
        f"Total time taken to create {len(create_model_inputs)} models: {time.time() - t0}s"
    )


def create_all_models(
    training_storage_container_sas_url: str, overwrite: bool = False
):
    logging.info("Starting all model creation process...")
    t0 = time.time()
    json_data = {
        "acu_config": {
            "endpoint": env.get("ACU_ENDPOINT"),
            "api_version": env.get("ACU_API_VERSION", "2024-12-01-preview"),
            "access_key": env.get("ACU_KEY"),
        },
        "training_storage_container_sas_url": training_storage_container_sas_url,
        "overwrite": overwrite,
        "send_status_update": True,
        "service_bus_config": {
            "fully_qualified_namespace": env.get("SVC_BUS_CONN_STR"),
            "topic_name": env.get("SVC_BUS_TOPIC", "acu-models-status"),
            "transport_type": env.get("SVC_BUS_TRANSPORT_TYPE", "amqp"),
        },
    }

    create_model_inputs: list = None
    response = requests.post(
        api_endpoint + "/generate-manifest/acu",
        json=json_data,
        headers=_get_auth_header(),
        verify=False,
    )
    if response.status_code == 200:
        create_model_inputs = response.json()["data"]
        logging.info(f"Below manifest received: {create_model_inputs}")
        logging.info(f"Proceeding to create {len(create_model_inputs)} models")
    else:
        logging.info(response.text)
        raise ValueError(response.text)
    if not create_model_inputs:
        raise ValueError("Manifest is empty")
    for item in create_model_inputs:
        rest_id = None
        analyzer_id = item.get("acu_config").get("analyzer_id")
        logging.info(
            f"Submitting model creation request for '{analyzer_id}'..."
        )
        response = requests.post(
            api_endpoint + "/create-model/acu",
            json=item,
            headers=_get_auth_header(),
            verify=False,
        )
        if response.status_code == 200:
            logging.info(response.json()["message"])
            rest_id = response.headers["X-Rest-Id"]
            logging.info(f"Rest id: {rest_id}")
        else:
            logging.info(response.text)
            raise RuntimeError(response.text)
        if not rest_id:
            logging.info(
                "Rest Id not present in response header. Unable to track status through service bus."
            )
            continue
        res = _read_svc_bus_message(rest_id)
        if res == True:
            logging.error(f"Model '{analyzer_id}' created successfully.")
        elif isinstance(res, Error):
            logging.error(
                f"Model '{analyzer_id}' creation failed | {res.error_msg}"
            )
    logging.info(
        f"Total time taken to create {len(create_model_inputs)} models: {time.time() - t0}s"
    )

def _parse_cli_args(argv: list[str]) -> list:
    args = []
    if len(argv) < 1:
        raise ValueError("Training storage container SAS url is required")
    if not argv[-1].startswith("https://"):
        raise ValueError("Invalid SAS url")
    args.append(argv[-1])
    if "--analyzer-id" in argv:
        args.append(argv[argv.index("--analyzer-id") + 1])
    if "--overwrite" in argv:
        args.append(True)
    else:
        args.append(False)
    return args
    
def _set_environment_variables(argv: list[str]):
    if "--api-endpoint" in argv:
        env["API_ENDPOINT"] = argv[argv.index("--api-endpoint") + 1]
        global api_endpoint
        api_endpoint = env["API_ENDPOINT"]
    if "--tenant-id" in argv:
        env["AZ_TENANT_ID"] = argv[argv.index("--tenant-id") + 1]
    if "--client-id" in argv:
        env["AZ_CLIENT_ID"] = argv[argv.index("--client-id") + 1]
    if "--client-secret" in argv:
        env["AZ_CLIENT_SECRET"] = argv[argv.index("--client-secret") + 1]
    if "--acu-endpoint" in argv:
        env["ACU_ENDPOINT"] = argv[argv.index("--acu-endpoint") + 1]
    if "--acu-key" in argv:
        env["ACU_KEY"] = argv[argv.index("--acu-key") + 1]
    if "--log-level" in argv:
        env["LOG_LEVEL"] = argv[argv.index("--log-level") + 1]
    if "--svc-bus-conn-str" in argv:
        env["SVC_BUS_CONN_STR"] = argv[argv.index("--svc-bus-conn-str") + 1]
    if "--svc-bus-transport-type" in argv:
        env["SVC_BUS_TRANSPORT_TYPE"] = argv[argv.index("--svc-bus-transport-type") + 1]
    if "--svc-bus-retry-interval" in argv:
        env["SVC_BUS_RETRY_INTERVAL"] = argv[argv.index("--svc-bus-retry-interval") + 1]
        global svc_bus_retry_interval
        svc_bus_retry_interval = int(env["SVC_BUS_RETRY_INTERVAL"])
    if "--svc-bus-retry-limit" in argv:
        env["SVC_BUS_RETRY_LIMIT"] = argv[argv.index("--svc-bus-retry-limit") + 1]
        global svc_bus_retry_limit
        svc_bus_retry_limit = int(env["SVC_BUS_RETRY_LIMIT"])

def main(argv: list[str]):
    argv = argv[1:]
    args = _parse_cli_args(argv)
    _set_environment_variables(argv)
    if len(args) == 3:
        create_model(*args)
    else:
        create_all_models(*args)


if __name__ == "__main__":
    main(argv)
