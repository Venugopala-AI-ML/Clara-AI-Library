from beartype.typing import Tuple
from fastapi import FastAPI

from rag_app.configs.env_config import app_config
from rag_app.rag.rag_controller import rag_fastapi_app

# make this app discoverable by the top-layer deployment logic.
rag_app: Tuple[FastAPI, str] = (
    rag_fastapi_app, 
    app_config.API_SERVICE_URL
)
