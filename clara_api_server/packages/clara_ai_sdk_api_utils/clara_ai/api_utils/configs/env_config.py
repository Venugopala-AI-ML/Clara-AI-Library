import math
import os

import psutil
from pydantic import Field, ValidationError

from clara_ai.datamodels.pydantic.settings_model import BaseClaraAiConfig

__all__ = [
    "RagAppConfig",
    "app_config",
]


class ClaraApiUtilsConfig(BaseClaraAiConfig):
    """Configuration class for the RAG application."""

    AZURE_OPENAI_VERSIONS: dict[str, str] = Field(default={
            "inference": "2024-12-01-preview",
            "authoring": "2024-10-01-preview",
            "control": "2024-06-01-preview"
        },
        validate_default=True
    )

    ENVIRONMENT: str = Field(default="prod", validate_default=True)
    STATUS_SERVICE_URL: str = Field(default="/status/api", validate_default=True)
    OAUTH_CONFIG: dict[str, str]
    APPLICATIONINSIGHTS_CONNECTION_STRING: str | None = Field(
        default=None, validate_default=True
    )


app_config: ClaraApiUtilsConfig | None
try:
    app_config = ClaraApiUtilsConfig()
except ValidationError as e:
    from logging import getLogger
    logger = getLogger(__name__)
    logger.error(f"Failed to load configuration from environment variables. {e}", exc_info=e)
    app_config = None


def config_from_dot_env(env_file: str) -> None:
    """Set the environment configuration from a file.

    Args:
        env_file (str): Path to the environment configuration file.

    """
    import json
    global app_config
    app_config = ClaraApiUtilsConfig(_env_file=env_file)
    for name, value in app_config:
        if isinstance(value, (dict, list, set)):
            value = json.dumps(value) 
        os.environ[name] = str(value)


if __name__ == "__main__":
    print(app_config.model_dump_json(indent=2))
