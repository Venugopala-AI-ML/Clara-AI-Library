from clara_ai.api_utils.custom_exceptions import InvalidRequestException
from doc_analyzer_apis.configs.env_config import API_SERVICE_URL
from doc_analyzer_apis.doc_analyzer.doc_analyzer_models import (
    RdeExtractionRequestDTO,
    WorkpaperRequestDTO,
)
import os
from doc_analyzer_apis.doc_analyzer.doc_analyzer_repo import (
    DocAnalyzerMasterRepo,
    DocAnalyzerRepo,
)
from doc_analyzer_apis.doc_analyzer.doc_analyzer_service import (
    DocAnalyzerService,
)
from doc_analyzer_apis.utilities.logging_wrapper import get_doc_analyzer_logger
from doc_analyzer_apis.utilities.response_wrapper import ResponseDTO
from fastapi import APIRouter, BackgroundTasks, Request
from doc_analyzer_apis.utilities.workpaper_service import (
    WorkPaperService
)

# # TODO: Remove
from azure.identity import DefaultAzureCredential


doc_analyzer = APIRouter(tags=["Document Analyzer"])
_doc_analyzer_master_repo = DocAnalyzerMasterRepo()


@doc_analyzer.get(API_SERVICE_URL + "/health-check")
def health_check():
    return ResponseDTO(message="Ok!")


@doc_analyzer.post(API_SERVICE_URL + "/extract-rdes/{extraction_method}")
async def extract_rdes(
    request: Request,
    payload: RdeExtractionRequestDTO,
    extraction_method: str,
    background_tasks: BackgroundTasks,
) -> ResponseDTO[str]:
    rest_id = request.state.rest_id
    logger = get_doc_analyzer_logger({"rest_id": rest_id})
    doc_analyzer_svc = DocAnalyzerService(
        _doc_analyzer_master_repo,
        DocAnalyzerRepo(payload.blob_config.endpoint, logger),
        WorkPaperService(logger),
        logger,
    )
    output_filename = (
        rest_id + "/" + await doc_analyzer_svc.validate_request(payload)
    )
    if extraction_method.lower() == "llm":
        background_tasks.add_task(
            doc_analyzer_svc.extract_rde_llm, payload, output_filename
        )
    elif extraction_method.lower() == "acu":
        background_tasks.add_task(
            doc_analyzer_svc.extract_rde_acu, payload, output_filename
        )
    else:
        raise InvalidRequestException(f"Invalid extraction method '{extraction_method}'")
    return ResponseDTO(
        data=output_filename,
        message="Exraction request submitted successfully",
    )


@doc_analyzer.post(API_SERVICE_URL + "/generate-workpaper")
async def generate_workpaper ( request: Request,payload: WorkpaperRequestDTO) -> ResponseDTO:
    # # TODO: To be implemented
    rest_id = request.state.rest_id
    logger = get_doc_analyzer_logger({"rest_id": rest_id})
    workpaper_svc = WorkPaperService(logger)
    doc_analyzer_svc = DocAnalyzerService(
        _doc_analyzer_master_repo,
        DocAnalyzerRepo(payload.blob_config.endpoint, workpaper_svc, logger),
        workpaper_svc,
        logger,
    )
    paths = payload.blob_config.source_blob_path.split("/")
    output_filename =rest_id + "/" + f"{'/'.join(paths[0:-1])}{os.path.splitext(paths[-1])[0]}.json"
    final_output_filename =await doc_analyzer_svc.generate_workpaper(payload, output_filename, rest_id)
    return ResponseDTO(
        data=final_output_filename,
        message="Exraction request submitted successfully",
    )


# # TODO: Remove
@doc_analyzer.get(API_SERVICE_URL + "/token")
async def get_token(scope: str):
    return ResponseDTO(DefaultAzureCredential().get_token(scope).token)
