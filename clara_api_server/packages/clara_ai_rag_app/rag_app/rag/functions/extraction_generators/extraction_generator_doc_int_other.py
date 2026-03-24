import json

from beartype.typing import (
    AsyncGenerator,
    Optional,
)

from clara_ai.api_utils.logging import LoggerType
from clara_ai.datamodels.document_types.chat_document import (
    SearchIndexFileContentChunkDocument,
)
from clara_ai.datamodels.requests.configs import (
    OutputArtifacts,
)
from clara_ai.datamodels.requests.dto import LlmTokenUsage
from rag_app.constants.app_constants import (
    ANALYZE_RESULT_OUTPUT_DIR,
)
from rag_app.rag.models.request_dto import (
    IngestionRequestDTO,
)
from rag_app.rag_engine.extraction.core.api_functions import (
    analyze_file_with_document_intelligence,
    convert_analyze_result_to_base_chunks,
)
from rag_app.rag_engine.shared.core.api_functions import (
    upload_data_artifacts_to_blob,
    upload_image_artifacts_to_blob,
    upload_json_string_to_blob,
)
from rag_app.utilities.blob_file import BlobFile


async def get_extracted_content_nonpdf(
    payload: IngestionRequestDTO,
    rest_id: str,
    logger: LoggerType,
    file: BlobFile,
    image_chunks: Optional[list[SearchIndexFileContentChunkDocument]] = None,
    llm_usages: Optional[list[LlmTokenUsage]] = None
) -> AsyncGenerator[SearchIndexFileContentChunkDocument, None, None]:
    """Asynchronously generate extracted content for non-PDF files.
    
    Yields:
        str: The extracted content.
    
    """
    extract_figure_content = (
        payload.interpret_images_llm_vision
        or payload.embed_images_directly
    )
    (
        analyze_result,
        figures_content,
    ) = await analyze_file_with_document_intelligence(
        bytes=file.bytes,
        document_intelligence_config=payload.document_intelligence_config,
        image_detection=extract_figure_content,
    )
    # print("Analyzed file with document intelligence")
    if payload.save_analyze_result_to_json:
        analyze_dict = analyze_result.as_dict()
        json_payload = {
            "analyze_result": analyze_dict,
            "page_offset": 0,
        }
        anaylze_json = json.dumps(json_payload)
        await upload_json_string_to_blob(
            blob_config=payload.blob_config,
            output_dir=ANALYZE_RESULT_OUTPUT_DIR,
            rest_id=rest_id,
            json_string=anaylze_json,
        )

    if (
        OutputArtifacts.DOCUMENT_INTELLIGENCE
        in payload.upload_output_artifacts
    ):
        await upload_data_artifacts_to_blob(
            blob_config=payload.blob_config,
            output_dir=ANALYZE_RESULT_OUTPUT_DIR,
            rest_id=rest_id,
            data_artifacts=analyze_result,
        )
    # print("Converting analyze result to base chunks")
    (
        base_chunks,
        image_chunks,
    ) = await convert_analyze_result_to_base_chunks(
        analyze_result=analyze_result,
        figures_content=figures_content,
        interpret_images_w_llm=payload.interpret_images_llm_vision,
        filename=file.filename,
        blob_path=payload.blob_config.source_blob_path,
        is_sensitive=payload.is_sensitive,
        open_ai_config=payload.completion_config,
        filterable_metadata=payload.filterable_metadata,
        embed_images_directly=payload.embed_images_directly,
        logger=logger,
        llm_usages=llm_usages
    )
    should_del_images = True
    if payload.blob_config.save_image_to_blob:
        # image_chunks_list.extend(split_image_chunks)
        await upload_image_artifacts_to_blob(
            blob_config=payload.blob_config,
            data_artifacts=image_chunks,
        )
    if payload.embed_images_directly:
        image_chunks.extend(image_chunks)
        should_del_images = False
    
    if should_del_images:
        del image_chunks
    
    for chunk in base_chunks:
        yield chunk
