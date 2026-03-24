from beartype import beartype
from beartype.typing import List, Tuple

from clara_ai_sdk_datamodels.clara_ai.datamodels.document_types.chat_document import (
    SearchIndexFileContentChunkDocument,
)
from clara_ai_sdk_openai.clara_ai.openai.openai_utils import AzureOpenAiApi
from rag_app.configs.env_config import AZURE_OPENAI_VERSIONS
from rag_app.rag.models.request_dto import (
    AzureOpenAiCompletionConfig,
    DocumentIntelligenceConfig,
)
from rag_app.rag_engine.extraction.core.document_intelligence import (
    AnalyzeResult,
    async_analyze_file,
)
from rag_app.rag_engine.extraction.core.partitioning import DocumentPartitioner
from rag_app.utilities.blob_file import BlobFile


@beartype
async def analyze_file_with_document_intelligence(
    file: BlobFile,
    document_intelligence_config: DocumentIntelligenceConfig,
    image_detection: bool = False,
) -> Tuple[AnalyzeResult, List]:
    extracted_content, figures_content = await async_analyze_file(
        file_bytes=file.bytes,
        document_intelligence_endpoint=document_intelligence_config.endpoint,
        model_id=document_intelligence_config.model_id,
        image_detection=image_detection,
    )
    return extracted_content, figures_content


@beartype
async def convert_analyze_result_to_base_chunks(
    analyze_result: AnalyzeResult,
    figures_content: List,
    interpret_images_w_llm: bool,
    filename: str,
    open_ai_config: AzureOpenAiCompletionConfig | None,
    filterable_metadata: dict[str, str] | None,
    embed_images_directly: bool,
) -> Tuple[
    List[SearchIndexFileContentChunkDocument],
    List[SearchIndexFileContentChunkDocument] | None,
]:
    if embed_images_directly:
        partitioner = DocumentPartitioner(to_embed_image=True)
    else:
        partitioner = DocumentPartitioner()

    if interpret_images_w_llm and figures_content:
        openai_client = AzureOpenAiApi(
            url=open_ai_config.endpoint, api_versions=AZURE_OPENAI_VERSIONS
        )
        for figure in figures_content:
            if not figure["is_icon"]:
                description = await partitioner.data_enrichment_for_image(
                    data=figure["data"],
                    image_type="png",
                    open_ai_client=openai_client,
                    deployment_name=open_ai_config.deployment_name,
                )
                figure["description"] = description

    base_chunks, chunks_with_only_images = (
        partitioner.format_analyze_result_into_chunks(
            analyze_result=analyze_result,
            filename=filename,
            figures_content=figures_content,
            filterable_metadata=filterable_metadata,
        )
    )
    return base_chunks, chunks_with_only_images


@beartype
async def extract_file_content_to_markdown(
    file: BlobFile,
) -> List[str]:
    partitioner = DocumentPartitioner()
    markdown_pages = partitioner.convert_file_to_markdown_pages(
        file_bytes=file.bytes,
        file_extension=file.extension,
    )
    return markdown_pages


@beartype
async def convert_markdown_pages_to_base_chunks(
    markdown_pages: List[str],
    filename: str,
    metadata: dict[str, str] | None,
) -> List[SearchIndexFileContentChunkDocument]:
    partitioner = DocumentPartitioner()
    base_chunks = partitioner.create_base_chunks_from_markdown_pages(
        markdown_pages=markdown_pages,
        filename=filename,
        metadata=metadata,
    )
    return base_chunks
