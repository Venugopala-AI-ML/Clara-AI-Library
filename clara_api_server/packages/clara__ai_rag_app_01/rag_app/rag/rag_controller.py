import ray
from fastapi import FastAPI,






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


        @rag_fastapi_app.post("/ingestion")
        async def ingest_document(
            self.payload:IngestionRequestDTO
        ) -> ResponseDTO:
            RagService.ingest_document.remote(payload, self.logger)
            return ResponseDTO()





    