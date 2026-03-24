import json
from os import environ as env

AZURE_OPENAI_VERSIONS = json.loads(
    env.get(
        "AZURE_OPENAI_VERSIONS",
        '{"inference" : "2024-12-01-preview","authoring" : "2024-10-01-preview","control" : "2024-06-01-preview"}',
    )
)
ENVIRONMENT = env.get("ENVIRONMENT", "prod").lower()
API_SERVICE_URL = env.get("API_SERVICE_URL", "/rag/api")
STATUS_SERVICE_URL = env.get("STATUS_SERVICE_URL", "/rag/status")
OAUTH_CONFIG = json.loads(env["OAUTH_CONFIG"])
