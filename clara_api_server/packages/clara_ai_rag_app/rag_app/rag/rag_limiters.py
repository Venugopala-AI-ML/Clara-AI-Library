from aiologic import CapacityLimiter

from clara_ai.api_utils.logging import get_named_logger
from rag_app.configs.env_config import app_config

logger, handler = get_named_logger("rag limiter module")


try:
    RAG_REQUEST_LIMITER = CapacityLimiter(
        total_tokens=app_config.RAG_REQUEST_LIMITER_TOTAL_TOKENS
    )

    RAG_LIGHT_LIMITER = CapacityLimiter(
        total_tokens=app_config.RAG_LIGHT_LIMITER_TOTAL_TOKENS
    )

    RAG_HEAVY_LIMITER = CapacityLimiter(
        total_tokens=app_config.RAG_HEAVY_LIMITER_TOTAL_TOKENS
    )

except Exception as e:
    logger.exception("Error in setting up RAG Service limiters", exc_info=e)
    raise


def log_rag_limiters() -> None:
    """Log the RAG limiters."""
    logger.info(
        f"RAG_REQUEST_LIMITER: {RAG_REQUEST_LIMITER.total_tokens}\n"
        f"RAG_HEAVY_LIMITER: {RAG_HEAVY_LIMITER.total_tokens}\n"
        f"RAG_LIGHT_LIMITER: {RAG_LIGHT_LIMITER.total_tokens}\n"
    )
