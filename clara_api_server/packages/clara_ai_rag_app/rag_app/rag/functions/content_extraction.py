import json
from logging import Logger

from rag_app.constants.app_constants import (
    DOCUMENT_INTELLIGENCE_FILE_EXTENSIONS,
    PYTHON_EXTRACTION_FILE_EXTENSIONS,
)
from rag_app.rag.models.request_dto import ExtractionRequestDTO
from rag_app.rag_engine.extraction.core.api_functions import (
    analyze_file_with_document_intelligence,
    extract_file_content_to_markdown,
)
from rag_app.rag_engine.shared.core.api_functions import (
    pull_and_initialize_file_from_blob,
    upload_json_string_to_blob,
)


async def content_extraction(
    payload: ExtractionRequestDTO, logger: Logger
) -> None:
    # breakpoint()
    file = await pull_and_initialize_file_from_blob(
        azure_blob_config=payload.blob_config,
    )
    if file.extension in DOCUMENT_INTELLIGENCE_FILE_EXTENSIONS:
        analyze_result, figures_content = (
            await analyze_file_with_document_intelligence(
                file=file,
                document_intelligence_config=payload.document_intelligence_config,
            )
        )
        anaylze_json = json.dumps(analyze_result.as_dict())
        await upload_json_string_to_blob(
            blob_config=payload.blob_config,
            output_dir="document-intelligence-analyze-result/",
            json_string=anaylze_json,
        )
    elif file.extension in PYTHON_EXTRACTION_FILE_EXTENSIONS:
        markdown_pages = await extract_file_content_to_markdown(
            file=file,
        )
        markdown_content = [
            {"page": i + 1, "content": md}
            for i, md in enumerate(markdown_pages)
        ]
        json_string = json.dumps(markdown_content, indent=2)
        await upload_json_string_to_blob(
            blob_config=payload.blob_config,
            output_dir="markdown-pages/",
            json_string=json_string,
        )
    else:
        raise ValueError(f"Unsupported file extension: {file.extension}")
