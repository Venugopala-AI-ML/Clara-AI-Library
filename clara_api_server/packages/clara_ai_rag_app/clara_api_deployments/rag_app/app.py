import ray.serve
from beartype.typing import Tuple

from rag_app.configs.env_config import API_SERVICE_URL
from rag_app.rag.rag_controller import RagAppControllerDeployment

# make this app discoverable by the top-layer deployment logic.
rag_app: Tuple[ray.serve.Deployment, str] = (
    RagAppControllerDeployment.bind(), 
    API_SERVICE_URL
)
