from doc_analyzer_apis.doc_analyzer.doc_analyzer_controller import doc_analyzer
from doc_analyzer_apis.middlewares.application_middleware import (
    ApplicationMiddleware,
)
from fastapi import FastAPI

app = FastAPI()

app.include_router(doc_analyzer)
app.add_middleware(ApplicationMiddleware)