from enum import Enum
from importlib.metadata import version
from typing import Final

FILE_TYPE_PDF = ".pdf"
FILE_UNSUPPORTED_ERROR = (
    "This file extension is not supported. Supported extension is/are %s"
)
PROOF_READER_CHUNK_SIZE = 1000
IGNORE_TERMS_PLACEHOLDER = (
    "Please ignore following terms from the document: %s"
)
FSA_OUTPUT_CHARACTER_REPLACEMENTS = {
    " ": "_",
    "#": "_",
    "(": "_",
    ")": "_",
    "-": "_",
}
OPEN_AI_RETRY_COUNT = 3
OPENAI_MAX_WAIT_TIME = 10
RAG_WINDOW_SIZE = 300
SECTION_AGGREGATOR_OPTIONS = {
    "target_chunk_size": 850,
    "chunk_overlap_size": 100,
}
CHUNK_ENRICHMENT_ENDPOINT_RETRIES = 3
COMMENT_EXTRACTION_NULL_VALUE = "N/A"
# STORAGE_ACCOUNT_URL = "https://%s.blob.core.windows.net"
FORMRECOGNIZER_MODEL = "prebuilt-layout"

SWAGGER_URLS = (
    "/docs",
    "/openapi.json",
    "/redoc",
)


class CommentExtractionColumns(Enum):
    COMMENT_ID = "Comment Id"
    COMMENT_NUM = "Comment #"
    PAGE_NUM = "Page #"
    COMMENT = "Comment"
    REF_TEXT = "Referenced Text"
    COMMENTER = "Comment Submitter"
    COMMENT_DATE = "Comment Date"
    IS_REPLY_TO = "Is Reply To"


# file_classification constants
FILE_CLASSIFICATION_NUM_PAGES = 10
classification_type = "transcript"

GPT_4o = "GPT-4o"
LLM_CALL_CHUNK_PAGES = 10
LLM_CALL_CHUNK_COUNT = 10
ASYNC_TASK_TIMEOUT = 270

# code interpreter constants
scope = "https://dynamicsessions.io/.default"
service_id = "sessions-tool"
SESSIONS_API_VERSION = "2024-02-02-preview"
ACA_TOKEN_ENDPOINT = "https://dynamicsessions.io/.default"
HTTP_USER_AGENT = "semantic-kernel-python"
version_info = version("semantic-kernel")
USER_AGENT: Final[str] = "User-Agent"
