from typing import Annotated
from fastapi import FastAPI, Form, Request, UploadFile
import di_processor
from response_wrapper import ResponseDTO
import json

app = FastAPI()


@app.get("/chatgpt/api/health")
async def get_di_result_rust():
    return ResponseDTO(message="Ok")

@app.post("/get-di-result/py-rust")
async def get_di_result_rust(
    file: UploadFile,
    di_endpoint: Annotated[str, Form()],
    di_key: Annotated[str, Form()]
    ):
    import clara_ai_rs
    res = json.loads(await clara_ai_rs.azure.di_processor.async_extract_essentials(di_endpoint, di_key, file.file.read()))
    return ResponseDTO(
        data=res,
    )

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