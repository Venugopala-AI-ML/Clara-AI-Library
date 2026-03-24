import logging

from doc_analyzer_apis.configs.env_config import (
    APPLICATIONINSIGHTS_CONNECTION_STRING,
    LOG_LEVEL,
    LOGGER_NAME,
)

from clara_ai_sdk_api_utils.clara_ai.api_utils.logging.app_logging import get_logger


def get_doc_analyzer_logger(extra: dict[str, str] = None):
    return get_logger(
        LOGGER_NAME,
        log_level=LOG_LEVEL,
        app_insights_conn_str=APPLICATIONINSIGHTS_CONNECTION_STRING,
        extra=extra,
    )
