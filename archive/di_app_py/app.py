from typing import Annotated
from fastapi import FastAPI, Form, UploadFile
import di_processor
from response_wrapper import ResponseDTO
import json

app = FastAPI()

@app.get("/chatgpt/api/health")
async def get_di_result_rust():
    return ResponseDTO(message="Ok")

@app.post("/get-di-result/python")
async def get_di_result_python(
    file: UploadFile,
    di_endpoint: Annotated[str, Form()],
    di_key: Annotated[str, Form()]
    ):
    res = await di_processor.extract_essentials(di_endpoint, di_key, file.file.read())
    return ResponseDTO(
        data=res,
    )