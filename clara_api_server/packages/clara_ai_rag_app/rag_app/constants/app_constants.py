from rag_app.configs.env_config import API_SERVICE_URL

SWAGGER_URLS = (
    API_SERVICE_URL + "/docs",
    API_SERVICE_URL + "/openapi.json",
    API_SERVICE_URL + "/redoc",
)

DOCUMENT_INTELLIGENCE_FILE_EXTENSIONS = [
    ".jpg",
    ".jpeg",
    ".png",
    ".bmp",
    ".tiff",
    ".heif",
    ".pdf",
]

PYTHON_EXTRACTION_FILE_EXTENSIONS = [".xls", ".xlsx", ".csv"]

IMAGE_DIMENSIONS = {
    "size_threshold": 10240,
    "dimension_threshold": (64, 64),
}

RECOVERABLE_EXCEPTIONS = ()
