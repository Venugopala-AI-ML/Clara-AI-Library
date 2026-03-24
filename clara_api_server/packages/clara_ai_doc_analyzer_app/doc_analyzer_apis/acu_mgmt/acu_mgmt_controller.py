import io
from typing import Annotated

from doc_analyzer_apis.acu_mgmt.acu_mgmt_models import (
    AcuBulkModelCreationDTO,
    AcuModelCreationDTO,
    AcuMultiModelDeletionConfig,
    ManifestCreationDTO,
    ReadSvcBusMessageDTO,
)
from doc_analyzer_apis.acu_mgmt.acu_mgmt_repo import AcuMgmtRepo
from doc_analyzer_apis.acu_mgmt.acu_mgmt_service import AcuMgmtService
from doc_analyzer_apis.common_data_models.models import AcuConnectionConfig
from doc_analyzer_apis.configs.env_config import API_SERVICE_URL
from fastapi import APIRouter, BackgroundTasks, Form, Request, UploadFile

from clara_ai.api_utils.response_wrapper import ResponseDTO
from clara_ai.datamodels.requests.dto import StatusUpdateDTO

acu_manager = APIRouter(tags=["ACU Model Manager"], prefix=API_SERVICE_URL)


@acu_manager.post("/create-model/acu")
async def create_acu_model(
    request: Request,
    payload: AcuModelCreationDTO,
    background_tasks: BackgroundTasks,
) -> ResponseDTO:
    """
    Asynchronously handles the creation of an ACU model.

    This endpoint receives a model creation request, validates the payload,
    submits the model creation request to the ACU service,
    and schedules a background task to monitor the model creation process.
    """
    rest_id = request.state.rest_id
    logger = request.state.logger
    acu_svc = AcuMgmtService(
        AcuMgmtRepo(payload.training_storage_container_sas_url, logger),
        logger=logger,
    )
    (acu_client, operation_location) = await acu_svc.submit_acu_model_creation_request(
        payload
    )
    background_tasks.add_task(
        acu_svc.wait_for_acu_model_creation,
        payload,
        acu_client,
        operation_location,
        rest_id,
    )
    return ResponseDTO(data={'operation_location': operation_location}, 
                       message="Model creation request submitted successfully")


@acu_manager.post("/create-models/acu")
async def create_acu_models(
    request: Request,
    payload: AcuBulkModelCreationDTO,
    background_tasks: BackgroundTasks,
) -> ResponseDTO:
    """
    Asynchronously handles the creation of multiple ACU models.

    This endpoint receives a bulk model creation request, validates the payload,
    submits the model creation tasks,
    and schedules background processing to monitor the creation process.
    """
    rest_id = request.state.rest_id
    logger = request.state.logger
    acu_svc = AcuMgmtService(
        AcuMgmtRepo(payload.training_storage_container_sas_url, logger),
        logger=logger,
    )
    (acu_client, operation_locations) = (
        await acu_svc.submit_bulk_acu_model_creation_request(payload)
    )
    background_tasks.add_task(
        acu_svc.wait_for_bulk_acu_model_creation,
        payload,
        acu_client,
        operation_locations,
        rest_id,
    )
    return ResponseDTO(data={'operation_location': operation_locations},
                       message="Model creation request submitted successfully")


@acu_manager.delete("/delete-model/acu")
async def delete_acu_model(
    request: Request, payload: AcuConnectionConfig
) -> ResponseDTO:
    """
    Asynchronously deletes an ACU model based on the provided configuration.
    """
    logger = request.state.logger
    acu_svc = AcuMgmtService(
        None,
        logger=logger,
    )
    await acu_svc.delete_acu_model(payload)
    return ResponseDTO(message="Model deleted successfully")


@acu_manager.delete("/delete-models/acu")
async def delete_bulk_acu_model(
    request: Request, payload: AcuMultiModelDeletionConfig
) -> ResponseDTO:
    """
    Asynchronously deletes multiple ACU models based on the provided configuration.
    """
    logger = request.state.logger
    acu_svc = AcuMgmtService(
        None,
        logger=logger,
    )
    await acu_svc.delete_bulk_acu_model(payload)
    return ResponseDTO(message="Models deleted successfully")


@acu_manager.post("/get-models/acu")
async def get_created_acu_models(
    request: Request, payload: AcuConnectionConfig
) -> ResponseDTO[list[dict]]:
    """
    Asynchronously retrieves a list of created ACU analyzer models' basic information.
    """
    logger = request.state.logger
    acu_svc = AcuMgmtService(
        None,
        logger=logger,
    )
    deployed_models = await acu_svc.get_created_analyzers_basic_infos(payload)
    return ResponseDTO(data=deployed_models)


@acu_manager.post("/get-model/acu")
async def get_model_details(
    request: Request, payload: AcuConnectionConfig
) -> ResponseDTO[dict]:
    """
    Asynchronously retrieves details of deployed analyzer models for a given ACU connection configuration.
    """
    logger = request.state.logger
    acu_svc = AcuMgmtService(
        None,
        logger=logger,
    )
    deployed_models = await acu_svc.get_analyzer_details(payload)
    return ResponseDTO(data=deployed_models)


@acu_manager.post("/read-svc-bus-messages")
async def get_service_bus_message(
    request: Request, service_bus_config: ReadSvcBusMessageDTO
) -> ResponseDTO[list[StatusUpdateDTO]]:
    """
    Asynchronously retrieves messages from the service bus based on the provided configuration.
    """
    logger = request.state.logger
    acu_svc = AcuMgmtService(
        None,
        logger=logger,
    )
    res = await acu_svc.get_service_bus_message(service_bus_config)
    return ResponseDTO(data=res)


@acu_manager.post("/generate-manifest/acu")
async def generate_manifest(
    request: Request, payload: ManifestCreationDTO
) -> ResponseDTO[list[AcuModelCreationDTO]]:
    """
    Asynchronously generates a manifest for ACU model creation based on the provided payload.
    """
    logger = request.state.logger
    acu_svc = AcuMgmtService(
        AcuMgmtRepo(payload.training_storage_container_sas_url, logger),
        logger=logger,
    )
    res = await acu_svc.generate_manifest(payload)
    return ResponseDTO(data=res)


@acu_manager.post("/analyze-document/acu")
async def analyze_document(
    request: Request,
    file: UploadFile,
    acu_endpoint: Annotated[str, Form()],
    analyzer_id: Annotated[str, Form()],
    access_key: Annotated[str, Form()],
    api_version: Annotated[str, Form()] = "2024-12-01-preview",
) -> ResponseDTO[dict]:
    """
    Asynchronously fetches response from ACU for a document using the provided model.
    """
    logger = request.state.logger
    acu_svc = AcuMgmtService(
        None,
        logger=logger,
    )
    file_io = io.BytesIO(file.file.read())
    file_io.name = file.filename
    res = await acu_svc.analyze_document(
        file_io,
        AcuConnectionConfig(
            acu_endpoint, api_version, analyzer_id, access_key
        ),
    )
    return ResponseDTO(data=res)
