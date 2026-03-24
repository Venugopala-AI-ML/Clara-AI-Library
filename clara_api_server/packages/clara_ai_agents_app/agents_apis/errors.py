from enum import Enum


class AgentErrors(Enum):
    AZ_BLOB_READ_ERROR = (
        "Error while reading file data from Azure Blob Storage."
    )
    ANALYZED_CHUNK_GENERATION_FAILED = (
        "Error while generating analyzed chunks."
    )
    CHUNK_EXTRACTION_FAILED = (
        "Error while extracting text from pages and tables."
    )
    ERROR_CONSOLIDATION_FAILED = (
        "Error while consolidation lang and fact errors."
    )
    DOCUMENT_ANNOTATION_FAILED = "Error while annotating document."
    AZ_BLOB_UPLOAD_ERROR = "Error while uploading file to Azure Blob Storage."
    COMMENT_EXTRACTION_FAILURE = "Error while extracting comments from file."
    FAILED_FILE_CLASSIFICATION_USING_OPENAI = "Error while classifying file."
    FILE_SUMMARIZATION_FAILURE = "Error while summarizing file."
    AZ_INVALID_BLOB_STORAGE_CREDENTIALS = (
        "Error while connecting to Azure Blob storage"
    )
    FAILED_FETCHING_LANG_FACT_ERRORS = (
        "Failed while fetching lang/fact errors."
    )
    UNSUPPORTED_DI_OUTPUT_FILE_FORMAT = "The document intelligence output file format is not supported. Supported formats are .pkl and .json"
    AZ_INVALID_SOURCE_CONTAINER = (
        "Source Container doesn't exist in the storage account."
    )
    AZ_INVALID_SOURCE_BLOB = (
        "Source Blob doesn't exist in the source container."
    )
    DI_EXECUTION_ERROR = (
        "Error while getting result from Document Intelligence."
    )
    DI_HTML_CONVERSION_ERROR = (
        "Error while converting Document Intelligence result to HTML."
    )
    OPEN_AI_CALL_ERROR = "Error while calling OpenAI API."
    OPEN_AI_JSON_PARSE_ERROR = "Error while parsing JSON response from OpenAI."
    AZ_INVALID_OUTPUT_CONTAINER = (
        "Output Container doesn't exist in the storage account."
    )
    DI_CREDENTIALS_ERROR = "Invalid Document Intelligence Credentials."
    ZIP_FILE_GENERATION_FAILURE = "Error while generating zip file."
    COMMENT_EXTRACTION_OTHER_FAILURE = (
        "Other error while extracting comments from file."
    )
    CALLING_OPENAI_IN_BATCHES_FAILURE = (
        "Error while calling OpenAI for chunk batches."
    )
    GET_REFERENCE_COORDINATES_ERROR = (
        "Error while getting reference coordinates."
    )
    BLANK_SOURCE_FILE_ERROR = (
        "Source file is either blank or no parsable content."
    )
    PREPARING_PROMPT_FAILURE = "Error while preparing prompt for OpenAI."
    CREATE_SESSION_ERROR = "Error while creating session for code interpreter."
    FUNCTION_INVOKE_ERROR = (
        "Error while invoking function in code interpreter plugin."
    )
    SESSION_POOL_FILE_UPLOAD_ERROR = (
        "Error while uploading file to session pool."
    )
    UPLOAD_FILE_CONFIG_ERROR = (
        "Configuration Error while uploading file to session pool."
    )
    EXECUTE_CODE_CONFIG_ERROR = (
        "Configuration Error while executing code in session pool."
    )
    EXECUTE_CODE_ERROR = "Error while executing code in session pool."
    SESSION_POOL_FILE_DOWNLOAD_CONFIG_ERROR = (
        "Configuration Error while downloading file from session pool."
    )
    SESSION_POOL_FILE_DOWNLOAD_ERROR = (
        "Error while downloading file from session pool."
    )
