import io
from time import perf_counter
from typing import Any, Dict, List

from pypdf import PdfReader

from agents_apis.common_dto import AnalyzedChunk
from agents_apis.configs.logging_config import logger as log
from agents_apis.constants.constants import (
    FILE_TYPE_PDF,
    RAG_WINDOW_SIZE,
)
from agents_apis.doc_ops.extractor.chunk.chunk_extractor import (
    ChunkExtractor,
)
from agents_apis.doc_ops.formatter.output_formatter import (
    OutputFormatter,
)
from agents_apis.utilities.azure.text_enrichment.azure_text_enrichment import (
    generate_chunk_fields_at_index,
    get_enrichment_from_client_for_texts,
)
from agents_apis.utilities.custom_exceptions import (
    InvalidRequestException,
)


class DataExtractor:
    def apply_text_enrichment_to_chunks_using_sdk(
        self,
        text_analytics_client,
        chunk_list: List[Dict[str, Any]],
        batch_size=25,
        retries=0,
    ) -> List[Dict[str, Any]]:
        """Carries out entity detection and key phrase extraction for a list of chunks using azure SDK text analytics client

        Args:
            chunk_list (List[Dict[str, Any]]): list of chunks to analyze
            retries (int, optional): number of retries. Defaults to 0.

        Returns:
            List[Dict[str, Any]]: resulting changed chunks
        """
        entities, keyphrases = get_enrichment_from_client_for_texts(
            text_analytics_client,
            [x["text"] for x in chunk_list],
            batch_size=batch_size,
            retries=retries,
        )
        for i in range(len(chunk_list)):
            # for i in tqdm(range(len(chunk_list)), desc="Chunk Enrichment Post Processing"):
            new_fields = generate_chunk_fields_at_index(
                entities, keyphrases, i
            )
            chunk_list[i].update(new_fields)
        return chunk_list

    def get_analyzed_document_dict(
        self, analyzed_chunks: list[AnalyzedChunk]
    ) -> dict[str, list]:
        log.info("get_analyzed_document_dict - START")
        result_dicts = []
        for chunk in analyzed_chunks:
            result_dict = chunk.analyzed_result.as_dict()
            for paragraph in result_dict.get("paragraphs", []):
                for bounding_region in paragraph.get("boundingRegions", []):
                    bounding_region["pageNumber"] = chunk.page_mapping[
                        bounding_region["pageNumber"] - 1
                    ]

            for table in result_dict.get("tables", []):
                for bounding_region in table.get("boundingRegions", []):
                    bounding_region["pageNumber"] = chunk.page_mapping[
                        bounding_region["pageNumber"] - 1
                    ]
            result_dicts.append(result_dict)

        aggregated_result = {
            "paragraphs": [],
            "tables": [],
            # "page_numbers": [],
            "sections": [],
        }

        for result in result_dicts:
            aggregated_result["paragraphs"].extend(
                result.get("paragraphs", [])
            )
            aggregated_result["tables"].extend(result.get("tables", []))
            # aggregated_result["page_numbers"].extend(result.get("page_numbers", []))
            aggregated_result["sections"].extend(result.get("sections", []))
        log.info("get_analyzed_document_dict - END")
        return aggregated_result

    async def async_get_extracted_data(
        self,
        file_bytes: bytes,
        file_extension,
        filename,
        form_recognizer_url,
        form_recognizer_key,
        open_ai_url,
        open_ai_key,
        analyzed_document_chunks: list[AnalyzedChunk] = [],
    ):
        """
        Here `analyzed_document_chunks` is acting as an auxiliary output.
        """
        t1 = perf_counter()
        figures_content = []

        if FILE_TYPE_PDF == file_extension.lower():
            document = PdfReader(io.BytesIO(file_bytes))
            if not analyzed_document_chunks:
                t2 = perf_counter()
                chunk_extractor = ChunkExtractor()
                analyzed_chunks = (
                    await chunk_extractor.get_analyzed_document_chunks(
                        form_recognizer_url, form_recognizer_key, document
                    )
                )
                log.info(
                    f"Time taken to get result from form recoginzer: {perf_counter() - t2}s"
                )
                analyzed_document_chunks.extend(analyzed_chunks)
            t3 = perf_counter()
            analyze_result_dict = self.get_analyzed_document_dict(
                analyzed_document_chunks
            )
            log.info(
                f"Time taken to get first formated result dict: {perf_counter() - t3}s"
            )
            t4 = perf_counter()
        else:
            raise InvalidRequestException("File type not supported")

        log.info(
            f"Total time taken to extract data using form recoginzer: {perf_counter() - t1}s"
        )
        output_formatter = OutputFormatter()
        formatted_output = output_formatter.format_output(
            analyze_result_dict,
            filename,
            RAG_WINDOW_SIZE,
            open_ai_url,
            open_ai_key,
        )

        return formatted_output

    # Extracts json from string and returns json string
    def extract_json_string(self, content: str) -> str | None:
        """
        Extracts json from string and returns json string.
        Returns `None` if no valid json found.
        """
        json_start_index = content.find("{")
        json_end_index = content.rfind("}") if json_start_index != -1 else -1
        if json_start_index != -1 and json_end_index != -1:
            return content[json_start_index : json_end_index + 1]
