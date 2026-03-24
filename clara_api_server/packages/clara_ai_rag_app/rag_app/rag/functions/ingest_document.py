from logging import Logger
import json

from clara_ai.azure.service_bus_status import AsyncServiceBusSender
from rag_app.constants.app_constants import (
    DOCUMENT_INTELLIGENCE_FILE_EXTENSIONS,
    PYTHON_EXTRACTION_FILE_EXTENSIONS,
    RECOVERABLE_EXCEPTIONS,
)
from rag_app.rag.models.request_dto import (
    IngestionRequestDTO,
)
from rag_app.rag.models.status_dto import StatusUpdateDTO
from rag_app.rag_engine.chunking.core.api_functions import (
    aggregate_and_enrich_base_chunks,
)
from rag_app.rag_engine.embedding.core.api_functions import (
    embed_chunks,
    process_images_and_generate_embeddings,
)
from rag_app.rag_engine.extraction.core.api_functions import (
    analyze_file_with_document_intelligence,
    convert_analyze_result_to_base_chunks,
    convert_markdown_pages_to_base_chunks,
    extract_file_content_to_markdown,
)
from rag_app.rag_engine.indexing.core.api_functions import (
    upload_embedded_chunks_to_index,
)
from rag_app.rag_engine.shared.core.api_functions import (
    pull_and_initialize_file_from_blob,
    upload_data_artifacts_to_blob,
    upload_json_string_to_blob,
    upload_image_artifacts_to_blob,
)


async def ingest_document(
    payload: IngestionRequestDTO, logger: Logger
) -> None:
    sender = None
    if payload.send_status_update:
        sender = AsyncServiceBusSender(
            fully_qualified_namespace=payload.service_bus_config.fully_qualified_namespace,
            topic_name=payload.service_bus_config.topic_name,
        )
    try:
        status = StatusUpdateDTO(
            on_step=0,
            total_steps=6,
            data=payload.status_message_data,
        )
        if payload.send_status_update and sender:
            status.on_step += 1
            await sender.send_message(status)
        file = await pull_and_initialize_file_from_blob(
            azure_blob_config=payload.blob_config,
        )
        if payload.send_status_update and sender:
            status.on_step += 1
            await sender.send_message(status)
        if file.extension in DOCUMENT_INTELLIGENCE_FILE_EXTENSIONS:
            extract_figure_content = (
                payload.interpret_images_llm_vision
                or payload.embed_images_directly
            )
            analyze_result, figures_content = (
                await analyze_file_with_document_intelligence(
                    file=file,
                    document_intelligence_config=payload.document_intelligence_config,
                    image_detection=extract_figure_content,
                )
            )

            if payload.save_analyze_result_to_json:
                anaylze_json = json.dumps(analyze_result.as_dict())
                await upload_json_string_to_blob(
                    blob_config=payload.blob_config,
                    output_dir="document-intelligence-analyze-result/",
                    json_string=anaylze_json,
                )

            if payload.upload_output_artifacts:
                await upload_data_artifacts_to_blob(
                    blob_config=payload.blob_config,
                    output_dir="document-intelligence-analyze-result/",
                    data_artifacts=analyze_result,
                )
            if payload.send_status_update and sender:
                status.on_step += 1
                await sender.send_message(status)
            base_chunks, image_chunks = (
                await convert_analyze_result_to_base_chunks(
                    analyze_result=analyze_result,
                    figures_content=figures_content,
                    interpret_images_w_llm=payload.interpret_images_llm_vision,
                    filename=file.filename,
                    open_ai_config=payload.completion_config,
                    filterable_metadata=payload.filterable_metadata,
                    embed_images_directly=payload.embed_images_directly,
                )
            )
        elif file.extension in PYTHON_EXTRACTION_FILE_EXTENSIONS:
            markdown_pages = await extract_file_content_to_markdown(
                file=file,
            )
            if payload.upload_output_artifacts:
                await upload_data_artifacts_to_blob(
                    blob_config=payload.blob_config,
                    output_dir="markdown-pages/",
                    data_artifacts=markdown_pages,
                )
            if payload.send_status_update and sender:
                status.on_step += 1
                await sender.send_message(status)
            base_chunks = await convert_markdown_pages_to_base_chunks(
                markdown_pages=markdown_pages,
                filename=file.filename,
                metadata=payload.filterable_metadata,
            )
            image_chunks = []
        else:
            raise ValueError(f"Unsupported file extension: {file.extension}")

        if payload.send_status_update and sender:
            status.on_step += 1
            await sender.send_message(status)
        chunks = await aggregate_and_enrich_base_chunks(
            base_chunks=base_chunks,
            chunking_config=payload.chunking_config,
            custom_metadata=payload.filterable_metadata,
            embeddings_config=payload.embedding_config,
        )

        if image_chunks:
            if payload.blob_config.save_image_to_blob:
                await upload_image_artifacts_to_blob(
                    blob_config=payload.blob_config,
                    data_artifacts=image_chunks,
                )

            # DTO validates that embedding_config.service_type is AZURE_INFERENCE
            embed_chunks_with_only_image = (
                await process_images_and_generate_embeddings(
                    image_chunks=image_chunks,
                    embed_config=payload.embedding_config,
                )
            )
            chunks.extend(embed_chunks_with_only_image)

        # Optionally upload raw artifacts
        if payload.upload_output_artifacts:
            await upload_data_artifacts_to_blob(
                blob_config=payload.blob_config,
                output_dir="raw-chunks/",
                data_artifacts=chunks,
            )
        if payload.send_status_update and sender:
            status.on_step += 1
            await sender.send_message(status)
        await embed_chunks(
            chunks=chunks,
            ai_search_config=payload.search_config,
            embed_config=payload.embedding_config,
            embed_images_directly=payload.embed_images_directly,
            logger=logger,
        )
        # Optionally upload embedded artifacts
        if payload.upload_output_artifacts:
            await upload_data_artifacts_to_blob(
                blob_config=payload.blob_config,
                output_dir="embedded-chunks/",
                data_artifacts=chunks,
            )
        if payload.send_status_update and sender:
            status.on_step += 1
            await sender.send_message(status)
        await upload_embedded_chunks_to_index(
            chunks=chunks,
            ai_search_config=payload.search_config,
            custom_metadata=payload.filterable_metadata,
            embedding_config=payload.embedding_config,
        )
        if payload.send_status_update and sender:
            status.on_step += 1
            status.is_completed = True
            await sender.send_message(status)
    except Exception as e:
        if payload.send_status_update and sender:
            if e.__class__.__name__ in RECOVERABLE_EXCEPTIONS:
                status.is_recoverable = True
            status.is_error = True
            status.error_message = str(e)
            await sender.send_message(status)
        raise e
