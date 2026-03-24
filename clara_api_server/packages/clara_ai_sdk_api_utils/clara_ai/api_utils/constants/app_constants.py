from clara_ai.api_utils.configs.env_config import app_config

SWAGGER_URLS = (
    app_config.STATUS_SERVICE_URL + "/docs",
    app_config.STATUS_SERVICE_URL + "/openapi.json",
    app_config.STATUS_SERVICE_URL + "/redoc",
)
