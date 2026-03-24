import io

from agents_apis.configs.env_config import (
    APPLICATIONINSIGHTS_CONNECTION_STRING,
)
from clara_ai.api_utils.logging import get_named_logger
from clara_ai.azure.blob_storage import SyncAzureContainerManager
from fastapi import (
    APIRouter,
    BackgroundTasks,
    File,
    Form,
    HTTPException,
    Request,
    UploadFile,
)
from fastapi.responses import StreamingResponse

from agents_apis.code_interpreter.code_interpreter_dto import (
    CodeInterpreterRequestDTO,
)
from agents_apis.code_interpreter.code_interpreter_service import (
    CodeInterpreterService,
)
from agents_apis.code_interpreter_multifiles.code_interpreter_multifiles_dto import (
    CodeInterpreterRequestDTO_MF,
)
from agents_apis.code_interpreter_multifiles.code_interpreter_multifiles_service import (
    CodeInterpreterService_MF,
)
from agents_apis.comment_extractor.comment_extractor_dto import (
    CommentExtractorRequestDTO,
)
from agents_apis.comment_extractor.comment_extractor_service import (
    CommentExtractorService,
)
from agents_apis.common_dto import (
    BlobDownloadConfig,
    BlobUploadConfig,
    BusTransportType,
    ReadSvcBusMessageDTO,
    StatusMessageData,
)
from agents_apis.communication.azure_service_bus_async import (
    get_messages_from_service_bus,
    send_message_to_service_bus,
)
from agents_apis.configs.env_config import (
    APPLICATIONINSIGHTS_CONNECTION_STRING,
)
from agents_apis.configs.logging_config import create_logger
from agents_apis.configs.logging_config import logger as log
from agents_apis.document_proofreader.proofreader_dto import (
    DocumentProofreaderRequestDTO,
)
from agents_apis.document_proofreader.proofreader_service import (
    ProofReaderService,
)
from agents_apis.file_classification.file_classification_dto import (
    FileClassificationRequestDTO,
)
from agents_apis.file_classification.file_classification_service import (
    FileClassificationService,
)
from agents_apis.summarization.summarization_dto import (
    DocumentSummarizationRequestDTO,
)
from agents_apis.summarization.summarization_service import (
    DocumentSummarizerService,
)
from agents_apis.code_executor.code_executor_dto import (
    CodeExecutorRequestDTO,
)
from agents_apis.code_executor.code_executor_service import (
    CodeExecutorService,
)
from agents_apis.web_scraper.web_scraper_service import WebScraperService
from agents_apis.utilities.response_wrapper import ResponseDTO
from agents_apis.utilities.utils import check_for_input_file_type
from agents_apis.web_scraper.web_scraper_dto import WebScraperRequestDTO
from agents_apis.web_scraper.web_scraper_service import WebScraperService
from clara_ai.api_utils.logging import get_named_logger
from clara_ai.azure.blob_storage import SyncAzureContainerManager
from agents_apis.code_executor_with_file.code_executor_dto import (
    FileCodeExecutorRequestDTO,
)
from agents_apis.code_executor_with_file.code_executor_service import (
    FileCodeExecutorService,
)

proofreader_service = ProofReaderService()
comment_extractor_service = CommentExtractorService()
document_summarizer_service = DocumentSummarizerService()
file_classification_service = FileClassificationService()
code_interpreter_service = CodeInterpreterService()
code_interpreter_service_mf = CodeInterpreterService_MF()
webscraper_service = WebScraperService()
filecode_executor_service = FileCodeExecutorService()
code_executor_service = CodeExecutorService()

skills = APIRouter(prefix="/skills", tags=["Skill"])


@skills.get("/health-check")
def health_check() -> ResponseDTO:
    return ResponseDTO(message="Ok!")


@skills.post("/proofread")
async def proofread(
    fastapi_request: Request,
    background_tasks: BackgroundTasks,
    request: DocumentProofreaderRequestDTO,
):
    auth_token = fastapi_request.headers.get("Authorization")
    rest_id = fastapi_request.state.rest_id
    check_for_input_file_type(request)
    logger, handler = get_named_logger(
        "Agents.proofread",
        app_insights_connection_string=APPLICATIONINSIGHTS_CONNECTION_STRING,
        rest_id=rest_id,
    )
    status_message = StatusMessageData(
        rest_id=rest_id,
        total_steps=5,
        on_step=0,
        data=request.status_message_data,
    )
    try:
        if request.send_status_update:
            fully_qualified_namespace = (
                request.service_bus_config.fully_qualified_namespace
            )
            topic_name = request.service_bus_config.topic_name
            use_amqp_over_websockets = (
                request.service_bus_config.transport_type
                == BusTransportType.WEBSOCKET
            )
            send_message_to_service_bus(
                rest_id,
                topic_name,
                status_message,
                fully_qualified_namespace,
                request.status_message_application_properties,
                use_amqp_over_websockets,
            )

    except Exception as exec:
        logger.error("Connection to service bus topic failed.")
        raise HTTPException(status_code=515, detail=str(exec))
    try:
        background_tasks.add_task(
            proofreader_service.process,
            auth_token,
            request,
            status_message,
            rest_id,
            logger,
            use_amqp_over_websockets,
        )
        return ResponseDTO(
            data={"rest_id": rest_id},
            message="Request for Document Proofreading created successfully.",
        )
    except Exception as exec:
        log.error(f"Exception occured in proofread | {type(exec)} {str(exec)}")
        raise HTTPException(status_code=500, detail=str(exec))


@skills.post("/extract-comments")
async def extract_comments(
    fastapi_request: Request,
    background_tasks: BackgroundTasks,
    request: CommentExtractorRequestDTO,
):
    auth_token = fastapi_request.headers.get("Authorization")
    rest_id = fastapi_request.state.rest_id
    check_for_input_file_type(request)
    logger, handler = get_named_logger(
        "Agents.extract_comments",
        app_insights_connection_string=APPLICATIONINSIGHTS_CONNECTION_STRING,
        rest_id=rest_id,
    )
    status_message = StatusMessageData(
        rest_id=rest_id,
        total_steps=3,
        on_step=0,
        data=request.status_message_data,
    )
    try:
        if request.send_status_update:
            namespace = request.service_bus_config.fully_qualified_namespace
            topic_name = request.service_bus_config.topic_name
            use_amqp_over_websockets = (
                request.service_bus_config.transport_type
                == BusTransportType.WEBSOCKET
            )
            send_message_to_service_bus(
                rest_id,
                topic_name,
                status_message,
                namespace,
                request.status_message_application_properties,
                use_amqp_over_websockets,
            )

    except Exception as exec:
        logger.error("Connection to service bus topic failed")
        raise HTTPException(status_code=515, detail=str(exec))
    try:
        background_tasks.add_task(
            comment_extractor_service.process,
            auth_token,
            request,
            status_message,
            rest_id,
            logger,
            request.document_intelligence_config,
            request.llm_config,
            use_amqp_over_websockets,
            request.fetch_data_snipper_coordinates,
        )
        return ResponseDTO(
            data={"rest_id": rest_id},
            message="Request for Document Comment Extraction created successfully.",
        )
    except Exception as exec:
        log.error(f"Exception occured in proofread | {type(exec)} {str(exec)}")
        raise HTTPException(status_code=500, detail=str(exec))


@skills.post("/summarization")
async def document_summarization(
    fastapi_request: Request,
    background_tasks: BackgroundTasks,
    request: DocumentSummarizationRequestDTO,
):
    auth_token = fastapi_request.headers.get("Authorization")
    rest_id = fastapi_request.state.rest_id
    check_for_input_file_type(request)
    logger, handler = get_named_logger(
        "Agents.summarization",
        app_insights_connection_string=APPLICATIONINSIGHTS_CONNECTION_STRING,
        rest_id=rest_id,
    )
    status_message = StatusMessageData(
        rest_id=rest_id,
        total_steps=4,
        on_step=0,
        data=request.status_message_data,
    )
    try:
        if request.send_status_update:
            namespace = request.service_bus_config.fully_qualified_namespace
            topic_name = request.service_bus_config.topic_name
            use_amqp_over_websockets = (
                request.service_bus_config.transport_type
                == BusTransportType.WEBSOCKET
            )
            send_message_to_service_bus(
                rest_id,
                topic_name,
                status_message,
                namespace,
                request.status_message_application_properties,
                use_amqp_over_websockets,
            )
    except Exception as exec:
        logger.error("Connection to service bus topic failed")
        raise HTTPException(status_code=515, detail=str(exec))
    try:
        background_tasks.add_task(
            document_summarizer_service.process,
            request,
            status_message,
            auth_token,
            rest_id,
            logger,
            use_amqp_over_websockets,
        )
        return ResponseDTO(
            data={"rest_id": rest_id},
            message="Request for Document Summarization created successfully.",
        )
    except Exception as exec:
        log.error(
            f"Exception occured in document_summarization | {type(exec)} {str(exec)}"
        )
        raise HTTPException(status_code=500, detail=str(exec))


@skills.post("/file-classification")
async def file_classification(
    fastapi_request: Request,
    background_tasks: BackgroundTasks,
    request: FileClassificationRequestDTO,
):
    auth_token = fastapi_request.headers.get("Authorization")
    rest_id = fastapi_request.state.rest_id
    check_for_input_file_type(request)
    logger, handler = get_named_logger(
        "Agents.classification",
        app_insights_connection_string=APPLICATIONINSIGHTS_CONNECTION_STRING,
        rest_id=rest_id,
    )
    status_message = StatusMessageData(
        rest_id=rest_id,
        total_steps=4,
        on_step=0,
        data=request.status_message_data,
    )
    try:
        if request.send_status_update:
            namespace = request.service_bus_config.fully_qualified_namespace
            topic_name = request.service_bus_config.topic_name
            use_amqp_over_websockets = (
                request.service_bus_config.transport_type
                == BusTransportType.WEBSOCKET
            )
            send_message_to_service_bus(
                rest_id,
                topic_name,
                status_message,
                namespace,
                request.status_message_application_properties,
                use_amqp_over_websockets,
            )
    except Exception as exec:
        logger.error("Connection to service bus topic failed")
        raise HTTPException(status_code=515, detail=str(exec))
    try:
        background_tasks.add_task(
            file_classification_service.process,
            request,
            status_message,
            auth_token,
            rest_id,
            logger,
            use_amqp_over_websockets,
        )
        return ResponseDTO(
            data={"rest_id": rest_id},
            message="Request for File Classification created successfully.",
        )
    except Exception as exec:
        log.error(
            f"Exception occured in file_classification | {type(exec)} {str(exec)}"
        )
        raise HTTPException(status_code=500, detail=str(exec))


@skills.post("/upload-file")
async def upload_file(
    file: UploadFile = File(...),
    data: str = Form(...),
):
    try:
        blob_config: BlobUploadConfig = BlobUploadConfig.parse_raw(data)
        # Create a BlobServiceClient using the API key
        blob_service_client = SyncAzureContainerManager(
            account_url=blob_config.endpoint, account_key=blob_config.api_key
        )

        blob_service_client.upload_blob(
            blob_config.container,
            file.filename,
            file.file,
            blob_config.overwrite,
        )
        return ResponseDTO(message=f"{file.filename} uploaded successfully.")

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@skills.post("/read-svc-bus-messages")
async def get_service_bus_message(
    request: ReadSvcBusMessageDTO,
):
    use_amqp_over_websockets = (
        request.service_bus_config.transport_type == BusTransportType.WEBSOCKET
    )
    messages = get_messages_from_service_bus(
        request.service_bus_config.topic_name,
        request.subscription,
        request.service_bus_config.fully_qualified_namespace,
        request.message_count,
        use_amqp_over_websockets,
    )
    return ResponseDTO(data=messages)


@skills.post("/read-file-from-blob")
async def read_file(blob_config: BlobDownloadConfig):
    try:
        # Create a BlobServiceClient using the API key
        blob_service_client = SyncAzureContainerManager(
            account_url=blob_config.endpoint, account_key=blob_config.api_key
        )

        stream = blob_service_client.read_blob(
            blob_config.container, blob_config.filename
        )

        # Return the file content as a StreamingResponse
        return StreamingResponse(
            io.BytesIO(stream),
            media_type="application/octet-stream",
            headers={
                "Content-Disposition": f"attachment; filename={blob_config.filename}"
            },
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@skills.post("/code-interpreter")
async def code_interpreter(
    fastapi_request: Request,
    background_tasks: BackgroundTasks,
    request: CodeInterpreterRequestDTO,
):
    rest_id = fastapi_request.state.rest_id
    logger, handler = get_named_logger(
        "Agents.code_interpretor",
        app_insights_connection_string=APPLICATIONINSIGHTS_CONNECTION_STRING,
        rest_id=rest_id,
    )
    status_message = StatusMessageData(
        rest_id=rest_id,
        total_steps=2,
        on_step=0,
        data=request.status_message_data,
    )
    try:
        if request.send_status_update:
            namespace = request.service_bus_config.fully_qualified_namespace
            topic_name = request.service_bus_config.topic_name
            use_amqp_over_websockets = (
                request.service_bus_config.transport_type
                == BusTransportType.WEBSOCKET
            )
            send_message_to_service_bus(
                rest_id,
                topic_name,
                status_message,
                namespace,
                request.status_message_application_properties,
                use_amqp_over_websockets,
            )
    except Exception as exec:
        logger.error("Connection to service bus topic failed")
        raise HTTPException(status_code=515, detail=str(exec))
    try:
        background_tasks.add_task(
            code_interpreter_service.process,
            request,
            status_message,
            rest_id,
            logger,
            use_amqp_over_websockets,
        )
        return ResponseDTO(
            data={"rest_id": rest_id},
            message="Request for Code Interpreter created successfully.",
        )
    except Exception as exec:
        log.error(
            f"Exception occured in code_interpreter API call | {type(exec)} {str(exec)}"
        )
        raise HTTPException(status_code=500, detail=str(exec))


@skills.post("/web-scraper")
async def web_scraping(
    fastapi_request: Request,
    background_tasks: BackgroundTasks,
    request: WebScraperRequestDTO,
):
    rest_id = fastapi_request.state.rest_id
    logger, handler = get_named_logger(
        "Agents.web_scraper",
        app_insights_connection_string=APPLICATIONINSIGHTS_CONNECTION_STRING,
        rest_id=rest_id,
    )
    status_message = StatusMessageData(
        rest_id=rest_id,
        total_steps=2,
        on_step=0,
        data=request.status_message_data,
    )
    try:
        if request.send_status_update:
            namespace = request.service_bus_config.fully_qualified_namespace
            topic_name = request.service_bus_config.topic_name
            use_amqp_over_websockets = (
                request.service_bus_config.transport_type
                == BusTransportType.WEBSOCKET
            )
            send_message_to_service_bus(
                rest_id,
                topic_name,
                status_message,
                namespace,
                request.status_message_application_properties,
                use_amqp_over_websockets,
            )
    except Exception as exec:
        log.error("Connection to service bus topic failed")
        raise HTTPException(status_code=515, detail=str(exec))
    try:
        background_tasks.add_task(
            webscraper_service.process,
            request,
            status_message,
            rest_id,
            logger,
            use_amqp_over_websockets,
        )
        return ResponseDTO(
            data={"rest_id": rest_id},
            message="Request for Web scraping  created successfully.",
        )
    except Exception as exec:
        log.error(
            f"Exception occured in web_scraper API call | {type(exec)} {str(exec)}"
        )
        raise HTTPException(status_code=500, detail=str(exec))


@skills.post("/v2/code-interpreter")
async def code_interpreter_multifiles(
    fastapi_request: Request,
    background_tasks: BackgroundTasks,
    request: CodeInterpreterRequestDTO_MF,
):
    rest_id = fastapi_request.state.rest_id
    logger, handler = get_named_logger(
        "Agents.code_interpreter_multiple_files",
        app_insights_connection_string=APPLICATIONINSIGHTS_CONNECTION_STRING,
        rest_id=rest_id,
    )
    status_message = StatusMessageData(
        rest_id=rest_id,
        total_steps=2,
        on_step=0,
        data=request.status_message_data,
    )
    try:
        if request.send_status_update:
            namespace = request.service_bus_config.fully_qualified_namespace
            topic_name = request.service_bus_config.topic_name
            use_amqp_over_websockets = (
                request.service_bus_config.transport_type
                == BusTransportType.WEBSOCKET
            )
            send_message_to_service_bus(
                rest_id,
                topic_name,
                status_message,
                namespace,
                request.status_message_application_properties,
                use_amqp_over_websockets,
            )
    except Exception as exec:
        logger.error("Connection to service bus topic failed")
        raise HTTPException(status_code=515, detail=str(exec))
    try:
        background_tasks.add_task(
            code_interpreter_service_mf.process,
            request,
            status_message,
            rest_id,
            logger,
            use_amqp_over_websockets,
        )
        return ResponseDTO(
            data={"rest_id": rest_id},
            message="Request for Code Interpreter created successfully.",
        )
    except Exception as exec:
        log.error(
            f"Exception occured in code_interpreter API call | {type(exec)} {str(exec)}"
        )
        raise HTTPException(status_code=500, detail=str(exec))


@skills.post("/code-executor")
async def execute_code(
    fastapi_request: Request,
    background_tasks: BackgroundTasks,
    request: CodeExecutorRequestDTO,
):
    rest_id = fastapi_request.state.rest_id
    logger = create_logger(rest_id)
    status_message = StatusMessageData(
        rest_id=rest_id,
        total_steps=1,
        on_step=0,
        data=request.status_message_data,
    )
    try:
        if request.send_status_update:
            namespace = request.service_bus_config.fully_qualified_namespace
            topic_name = request.service_bus_config.topic_name
            use_amqp_over_websockets = (
                request.service_bus_config.transport_type
                == BusTransportType.WEBSOCKET
            )
            send_message_to_service_bus(
                rest_id,
                topic_name,
                status_message,
                namespace,
                request.status_message_application_properties,
                use_amqp_over_websockets,
            )
    except Exception as exec:
        log.error("Connection to service bus topic failed")
        raise HTTPException(status_code=515, detail=str(exec))

    try:
        background_tasks.add_task(
            code_executor_service.process,
            request,
            status_message,
            rest_id,
            logger,
            use_amqp_over_websockets,
        )
        return ResponseDTO(
            data={"rest_id": rest_id},
            message="Request for code execution created successfully.",
        )
    except Exception as exec:
        log.error(
            f"Exception occured in code_executor API call | {type(exec)} {str(exec)}"
        )
        raise HTTPException(status_code=500, detail=str(exec))


@skills.post("/inputfile-code-executor")
async def execute_input_file_code(
    fastapi_request: Request,
    background_tasks: BackgroundTasks,
    request: FileCodeExecutorRequestDTO,
):
    rest_id = fastapi_request.state.rest_id
    logger = create_logger(rest_id)
    status_message = StatusMessageData(
        rest_id=rest_id,
        total_steps=1,
        on_step=0,
        data=request.status_message_data,
    )
    try:
        if request.send_status_update:
            namespace = request.service_bus_config.fully_qualified_namespace
            topic_name = request.service_bus_config.topic_name
            use_amqp_over_websockets = (
                request.service_bus_config.transport_type
                == BusTransportType.WEBSOCKET
            )
            send_message_to_service_bus(
                rest_id,
                topic_name,
                status_message,
                namespace,
                request.status_message_application_properties,
                use_amqp_over_websockets,
            )
    except Exception as exec:
        log.error("Connection to service bus topic failed")
        raise HTTPException(status_code=515, detail=str(exec))

    try:
        background_tasks.add_task(
            filecode_executor_service.process,
            request,
            status_message,
            rest_id,
            logger,
            use_amqp_over_websockets,
        )
        return ResponseDTO(
            data={"rest_id": rest_id},
            message="Request for code execution created successfully.",
        )
    except Exception as exec:
        log.error(
            f"Exception occured in code_executor API call | {type(exec)} {str(exec)}"
        )
        raise HTTPException(status_code=500, detail=str(exec))
