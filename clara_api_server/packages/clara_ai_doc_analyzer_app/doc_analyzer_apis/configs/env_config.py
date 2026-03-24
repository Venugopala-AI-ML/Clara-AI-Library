import json
from os import environ as env

# # Required
OAUTH_CONFIG = json.loads(env["OAUTH_CONFIG"])
MASTER_DATA_BLOB_ENDPOINT = env["MASTER_DATA_BLOB_ENDPOINT"]
LLM_ENDPOINT = env["LLM_ENDPOINT"]
ACU_ENDPOINT = env["ACU_ENDPOINT"]

# # Optional
AZURE_OPENAI_VERSIONS = json.loads(
    env.get(
        "AZURE_OPENAI_VERSIONS",
        '{"inference" : "2024-12-01-preview","authoring" : "2024-10-01-preview","control" : "2024-06-01-preview"}',
    )
)
LLM_PROMPT_PARAMETERS = json.loads(env.get("", '{"model":"GPT-4o","temperature":0, "top_p":0.95, "frequency_penalty":0, "presence_penalty":0, "stream": true, "response_format": {"type": "json_object"}}'))
ENVIRONMENT = env.get("ENVIRONMENT", "prod").lower()
API_SERVICE_URL = env.get("API_SERVICE_URL", "/doc-analyzer/api/v1")
APPLICATIONINSIGHTS_CONNECTION_STRING = env.get("APPLICATIONINSIGHTS_CONNECTION_STRING")
LOG_LEVEL = env.get("LOG_LEVEL", "ERROR").upper()
LOGGER_NAME = env.get("LOGGER_NAME", "doc-analzyer-bknd")

MASTER_DATA_CONTAINER = env.get("MASTER_DATA_CONTAINER", "doc-analyzer-master-data")
DOC_RDE_MASTER_LIST_FILE_NAME = env.get("DOC_RDE_MASTER_LIST_FILE_NAME", "doc-type-rdes.json")
LLM_PROMPT_FILE_NAME = env.get("LLM_PROMPT_FILE_NAME", "doc-analyzer-prompt.md")
# LLM_INPUT_TOKEN_LIMIT = int(env.get("LLM_INPUT_TOKEN_LIMIT", 512000))
LLM_CALL_CHUNK_PAGES = int(env.get("LLM_CALL_CHUNK_PAGES", 10))
LLM_CALL_CHUNK_COUNT = int(env.get("LLM_CALL_CHUNK_COUNT", 10))
ASYNC_TASK_TIMEOUT = int(env.get("ASYNC_TASK_TIMEOUT", 270))

ACU_API_VERSION = env.get("ACU_API_VERSION", "2024-12-01-preview")
ACU_POLLING_TIMEOUT = int(env.get("ACU_POLLING_TIMEOUT", 270))
ACU_POLLING_INTERVAL = int(env.get("ACU_POLLING_INTERVAL", 2))
