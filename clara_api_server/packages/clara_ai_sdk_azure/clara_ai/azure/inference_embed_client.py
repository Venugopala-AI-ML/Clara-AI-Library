from beartype.typing import Iterable, List

from azure.ai.inference.aio import (
    EmbeddingsClient,
    ImageEmbeddingsClient,
)
from azure.identity import DefaultAzureCredential
from clara_ai.api_utils.logging.ray_log_handler import RayLogHandler

logger, log_handler = RayLogHandler.get_handled_logger(fallback_name=__name__)


class InferenceEmbeddingServiceApi:
    def __init__(
        self,
        url: str,
        model: str,
        to_embed_images: bool = False,  # Based on the value of this parameter, the image client will be created
    ):

        self._client = EmbeddingsClient(
            endpoint=url,
            credential=DefaultAzureCredential(
                exclude_interactive_browser_credential=False
            ),
            credential_scopes=["https://cognitiveservices.azure.com/.default"],
            model=model,
        )

        if to_embed_images:
            self._image_client = ImageEmbeddingsClient(
                endpoint=url,
                credential=DefaultAzureCredential(
                    exclude_interactive_browser_credential=False
                ),
                credential_scopes=[
                    "https://cognitiveservices.azure.com/.default"
                ],
                model=model,
            )

    def get_embeddings(self, content_list: Iterable[str]) -> list[list[float]]:
        """Generates embeddings for a list of text strings.
        """
        embeddings = self._client.embed(
            input=content_list,
        )
        return embeddings

    def get_embeddings(self, content: str) -> list[float]:
        """Generates embeddings for a list of text strings.
        """
        embeddings = self._client.embed(
            input=[content],
        )
        return embeddings

    def get_embeddings_chunks(self, input_list: List[str]):
        """Generates embeddings for a chunks.
        """
        try:
            # This will ensure that the empty strings are removed from the list, but can create a mismatch in the index and break it there.
            cleaned_list = [item for item in input_list if item.strip()]

            response = []
            embeddings = self._client.embed(input=cleaned_list)
            for data in embeddings.data:
                response.append(data.embedding)
            return response
        except Exception as e:
            logger.error(f"Error in get_embeddings_chunks: {e}")
            return None
