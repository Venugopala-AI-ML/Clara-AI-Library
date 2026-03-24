from doc_analyzer_apis.configs.env_config import API_SERVICE_URL

SWAGGER_URLS = (
    API_SERVICE_URL + "/docs",
    API_SERVICE_URL + "/openapi.json",
    API_SERVICE_URL + "/redoc",
)

DOCPILOT_WORKPAPER_TEMPLATE_FILE = 'template.xlsx'
CACHE = {}