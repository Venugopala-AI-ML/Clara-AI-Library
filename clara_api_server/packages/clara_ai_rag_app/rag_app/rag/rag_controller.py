import os

import ray
import ray.serve
from beartype.typing import List, Union
from fastapi import FastAPI, Request, Security
from fastapi.responses import RedirectResponse
from fastapi.security.api_key import APIKeyHeader

from clara_ai_sdk_datamodels.clara_ai.datamodels.document_types.chat_document import (
    SearchIndexFileContentChunkDocument,
    SearchIndexFileSectionChunkDocument,
)
from rag_app.rag.models.request_dto import (
    DeleteDocumentDTO,
    ExtractionRequestDTO,
    IngestionRequestDTO,
    RetrievalRequestDTO,
)
from rag_app.rag.rag_middleware import RagApplicationMiddleware
from rag_app.rag.rag_service import RagService
from rag_app.utilities.response_wrapper import ResponseDTO

api_key_header = APIKeyHeader(name="Authorization")
if os.environ.get("ENVIRONMENT", "local") not in {"dev", "local"}:
    rag_fastapi_app = FastAPI(dependencies=[Security(api_key_header)])
else:
    rag_fastapi_app = FastAPI()

rag_fastapi_app.add_middleware(RagApplicationMiddleware)


@ray.serve.deployment(ray_actor_options={"num_cpus": 0.1})
@ray.serve.ingress(rag_fastapi_app)
class RagAppControllerDeployment:
    """Controller for the RAG API."""
    
    def __init__(self):
        import logging

        from ray.serve import get_replica_context

        from clara_ai_sdk_api_utils.clara_ai.api_utils.logging.ray_log_handler import RayLogHandler
        replica_context = get_replica_context()

        self.logger, self.log_handler = RayLogHandler.get_handled_logger(
            fallback_name=f"RagController:{replica_context.replica_tag}",
            log_level=logging.INFO
        )
        self.logger.info("Rag App Controller Initialized")
    
    @rag_fastapi_app.get("/", include_in_schema=False)
    async def redirect_to_docs(self, request: Request) -> RedirectResponse:
        """Redirect to the API documentation."""
        from urlpath import URL
        current_url = request.url
        redirect_url = URL(
            f"{current_url.scheme}://{current_url.netloc}{current_url.path}"
        ) / "docs"
        return RedirectResponse(url=str(redirect_url))

    @rag_fastapi_app.post("/ingestion")
    async def ingest_document(
        self, payload: IngestionRequestDTO
    ) -> ResponseDTO:
        RagService.ingest_document.remote(payload, self.logger)
        return ResponseDTO()

    @rag_fastapi_app.post("/ingestion/content-extraction")
    async def extract_document(
        self, payload: ExtractionRequestDTO
    ) -> ResponseDTO:
        RagService.content_extraction.remote(payload, self.logger)
        return ResponseDTO()

    @rag_fastapi_app.post("/retrieval")
    async def retrieve_documents(
        self,
        payload: RetrievalRequestDTO,
    ) -> ResponseDTO[
        List[
            Union[
                SearchIndexFileContentChunkDocument,
                SearchIndexFileSectionChunkDocument,
            ]
        ]
    ]:
        requestId = await RagService.retrieve_chunks.remote(payload)
        return ResponseDTO(data=requestId)

    @rag_fastapi_app.delete("/documents")
    async def delete_documents(
        self,
        payload: DeleteDocumentDTO,
    ) -> ResponseDTO:
        number_chunks = await RagService.delete_chunks.remote(payload)
        return ResponseDTO(
            message=f"Succesfully deleted {number_chunks} chunks."
        )

    @rag_fastapi_app.get("/breakpoint-test")
    async def test_breakpoint(self):
        await RagService.runs_breakpoint.remote()

    @rag_fastapi_app.get("/exception-test")
    async def test_except_in_service(self):
        await RagService.raises_exception.remote()

    # rag_fastapi_app.include_router(rag_api_router)
    @rag_fastapi_app.get("/debug-test")
    async def test_except_in_controller(self):
        print("Going to raise an error in "
            "the Deployment context")
        raise NotImplementedError("This is a test exception")
