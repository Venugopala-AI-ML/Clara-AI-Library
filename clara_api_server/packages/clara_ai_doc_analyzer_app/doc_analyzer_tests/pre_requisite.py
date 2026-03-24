import json
import asyncio
from os import environ as env
from azure.ai.documentintelligence.aio import (
    DocumentIntelligenceClient as AsyncDocumentIntelligenceClient,
)
from azure.identity import DefaultAzureCredential
from azure.ai.documentintelligence.models import AnalyzeResult
from azure.storage.blob.aio import BlobServiceClient as AsyncBlobServiceClient
from io import BufferedReader
import os

output_container_name = "doc-analyzer-input"
default_credential = DefaultAzureCredential()

async def fetch_document_intelligence_result(file: BufferedReader) -> AnalyzeResult:
    async with AsyncDocumentIntelligenceClient(
        endpoint=env.get("DI_ENDPOINT", ""), credential=default_credential
    ) as document_intelligence_client:
        poller = await document_intelligence_client.begin_analyze_document(
            "prebuilt-layout",
            body=file,
            content_type="application/octet-stream",
            output=None
        )
        return await poller.result()


async def main():
    file_name = None
    result = None
    with open(env.get("FILE_PATH", "./input.pdf"), "rb") as file:
        file_path = file.name
        print("Calling document intelligence...", end="")
        result = await fetch_document_intelligence_result(file)
        print("Done")

    svc = AsyncBlobServiceClient(
        account_url=env.get("BLOB_ENDPOINT"),
        credential=default_credential,
    )
    file_name, _ = os.path.splitext(file_path.split("/")[-1])
    blob_client = svc.get_blob_client(container=output_container_name, blob=f"{file_name}.json")
    print("Uploading file to blob...", end="")
    await blob_client.upload_blob(json.dumps(result.as_dict()), overwrite=True)
    print("Done")

if __name__ == "__main__":
    asyncio.run(main())
