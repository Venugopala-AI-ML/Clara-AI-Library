import json
from typing import Any

from agents_apis.common_dto import AnalyzedChunk
from agents_apis.constants.constants import LLM_CALL_CHUNK_PAGES
from agents_apis.doc_ops.extractor.content.data_extractor import (
    DataExtractor,
)
from agents_apis.errors import AgentErrors
from agents_apis.utilities.custom_exceptions import (
    ChunkToHTMLConversionException,
    DIOutputException,
)
from agents_apis.utilities.utils import get_file_name_and_extension
from clara_ai.azure.document_intelligence import (
    convert_di_result_to_html,
)


class AnalyzedChunkGenerator:
    async def generate_analyzed_chunks(
        self,
        source_file_bytes,
        original_file_name,
        form_recognizer_url: Any,
        form_recognizer_key: Any,
        open_ai_url,
        open_ai_key,
    ):
        """
        Asynchronously generates analyzed chunks from a source file.
        Args:
            source_file_bytes (bytes): The bytes of the source file to be analyzed.
            original_file_name (str): The original name of the source file.
            form_recognizer_url (Any): The URL for the form recognizer service.
            form_recognizer_key (Any): The key for the form recognizer service.
            multi_service_account_endpoint (Any): The endpoint for the multi-service account.
            multi_service_account_key (Any): The key for the multi-service account.
        Returns:
            tuple: A tuple containing the original file name, a list of analyzed chunks, and the source file bytes.
        """

        filename_without_extension, file_extension = (
            get_file_name_and_extension(original_file_name)
        )
        file_extension = file_extension.lower()
        analyzed_document_chunks: list[AnalyzedChunk] = []
        # TODO take these from configs
        data_extractor = DataExtractor()
        try:
            await data_extractor.async_get_extracted_data(
                source_file_bytes,
                file_extension,
                original_file_name,
                form_recognizer_url,
                form_recognizer_key,
                open_ai_url,
                open_ai_key,
                analyzed_document_chunks,
            )
        except Exception as e:
            raise DIOutputException(
                AgentErrors.DI_EXECUTION_ERROR.value, e, str(e)
            )
        # output = {
        #     "filename": "1 Invoice.pdf",
        #     "analyzedChunks": [analyzed_document_chunks[0].analyzed_result.__dict__],
        #     "pageOffset": 0,
        # }

        # with open("di_result.json", "w") as f:
        #     json.dump(output, f)

        try:
            content_chunks = [
                html_pages
                for html_pages in convert_di_result_to_html(
                    analyzed_document_chunks[0].analyzed_result,
                    LLM_CALL_CHUNK_PAGES,
                )
            ]
            return (
                original_file_name,
                content_chunks,
                source_file_bytes,
                analyzed_document_chunks[0].analyzed_result,
            )
        except Exception as e:
            raise ChunkToHTMLConversionException(
                AgentErrors.DI_HTML_CONVERSION_ERROR.value, e, str(e)
            )
