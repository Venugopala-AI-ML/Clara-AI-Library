import json
import logging
import pickle

import pandas as pd
from azure.ai.documentintelligence.models import DocumentPage
from pypdf import PdfReader

from agents_apis.common_dto import AnalyzedResultChunk
from agents_apis.constants.constants import (
    COMMENT_EXTRACTION_NULL_VALUE,
    CommentExtractionColumns,
)
from agents_apis.doc_ops.generator.analyzed_chunk_generator import (
    AnalyzedChunkGenerator,
)
from agents_apis.errors import AgentErrors
from agents_apis.utilities.custom_exceptions import (
    BlankDocumentException,
    ChunkToHTMLConversionException,
    DIOutputException,
    InvalidOperationException,
)
from agents_apis.utilities.utils import format_date, get_annotation_id
from clara_ai.azure.blob_storage import (
    AsyncAzureContainerManager,
    SyncAzureContainerManager,
)
from clara_ai.azure.document_intelligence import convert_dict_to_di_result


class PdfCommentExtractor:
    def _get_ds_cords(
        self, filename: str, page_number: int, bouding_box: tuple[float, ...]
    ):
        """returns the formula with datasnipper for search"""
        return f"DS_COORDS[{filename}|{page_number}|{bouding_box[0]}|{bouding_box[1]}|{bouding_box[2]}|{bouding_box[3]}]"

    def _get_ref_text_by_quad_points(
        self,
        page: DocumentPage,
        quad_points: tuple[float, ...],
        page_height: float,
    ) -> str | None:
        """
        In pypdf:
        x is calculated from left,
        y is calculated from bottom

        In form-recognizer result:
        x is calculated from left,
        y is calculated from top
        """
        pq = [
            q / 72.0 if i % 2 == 0 else (page_height - q) / 72.0
            for i, q in enumerate(quad_points)
        ]
        words = []
        start_index = -1
        for i, word in enumerate(page.words):
            w = word.polygon
            if (
                w[-1] >= pq[1]
                and w[1] <= pq[5]
                and w[2] >= pq[0]
                and w[0] <= pq[2]
            ):
                words.append(word.content)
                start_index = i + 1
                break
        if start_index != -1:
            for word in page.words[start_index:]:
                w = word.polygon
                if (w[-1] >= pq[-5] and w[0] >= pq[-2]) or (w[1] > pq[-1]):
                    return " ".join(words)
                words.append(word.content)

    async def extract_comments(
        self,
        logger: logging.Logger,
        document: PdfReader,
        file_bytes: bytes,
        doc_intelligence_endpoint: str,
        doc_intelligence_api_key: str,
        di_output_container: str,
        di_output_blob: str,
        blob_storage: SyncAzureContainerManager,
        open_ai_url: str,
        open_ai_key: str,
        filename: str,
        fetch_data_snipper_coordinates: False,
    ) -> pd.DataFrame:
        """
        Extracts comments in pdf in form of dataframe.
        """
        if doc_intelligence_endpoint == "" and doc_intelligence_api_key == "":
            di_output_file_bytes = blob_storage.read_blob(
                di_output_container,
                di_output_blob,
            )
            if di_output_blob.endswith(".pkl"):
                file_data = pickle.loads(di_output_file_bytes)
            elif di_output_blob.endswith(".json"):
                file_data = json.loads(di_output_file_bytes)
            else:
                logger.error(
                    f"Output format for document intelligence file {di_output_blob} is not supported.| {type(e)}: {str(e)}",
                    exc_info=True,
                )
                return
            if not (
                isinstance(file_data, dict) and "analyzedChunks" in file_data
            ):
                raise InvalidOperationException("Invalid doc structure")
            try:
                structured_doc_chunks = [
                    AnalyzedResultChunk(
                        page_offset=analyzed_chunk.get("pageOffset"),
                        analyze_result=convert_dict_to_di_result(
                            analyzed_chunk.get("analyzeResult")
                        ),
                    )
                    for analyzed_chunk in file_data.get("analyzedChunks", [])
                ]
            except Exception as e:
                raise InvalidOperationException("Error parsing json result", e)
            analyzed_result = structured_doc_chunks[0].analyze_result
        else:
            analyzed_chunk_generator = AnalyzedChunkGenerator()
            try:
                (
                    original_file_name,
                    analyzed_document_chunks,
                    source_file_bytes,
                    analyzed_result,
                ) = await analyzed_chunk_generator.generate_analyzed_chunks(
                    file_bytes,
                    filename,
                    doc_intelligence_endpoint,
                    doc_intelligence_api_key,
                    open_ai_url,
                    open_ai_key,
                )
            except DIOutputException as e:
                logger.error(
                    f"{AgentErrors.DI_EXECUTION_ERROR.value} | {type(e)}: {str(e)}",
                    exc_info=True,
                )
                return
            except ChunkToHTMLConversionException as e:
                logger.error(
                    f"{AgentErrors.DI_HTML_CONVERSION_ERROR.value} | {type(e)}: {str(e)}",
                    exc_info=True,
                )
                return
        logger.info("Generating analyzed chunks.[END]")

        logger.info("Extracting comments from pdf document..")
        df_dict: dict[str, list[str | int | None]] = {
            CommentExtractionColumns.COMMENT_ID.value: [],
            CommentExtractionColumns.COMMENT_NUM.value: [],
            CommentExtractionColumns.PAGE_NUM.value: [],
            CommentExtractionColumns.COMMENT.value: [],
            CommentExtractionColumns.REF_TEXT.value: [],
            CommentExtractionColumns.COMMENTER.value: [],
            CommentExtractionColumns.COMMENT_DATE.value: [],
            CommentExtractionColumns.IS_REPLY_TO.value: [],
        }
        comment_num = 1
        blank_doc = True
        for page_num, page in enumerate(document.pages):
            if page.extract_text().strip() == "":
                continue
            else:
                blank_doc = False
                break
        if blank_doc:
            raise BlankDocumentException(AgentErrors.BLANK_SOURCE_FILE_ERROR)
        for page_num, page in enumerate(document.pages):
            # Get annotations (comments) on the page
            annots = page.get("/Annots")
            if not annots:
                continue
            for annot in annots:
                if not annot.get("/T"):
                    continue
                annot_id = get_annotation_id(annot)
                df_dict[CommentExtractionColumns.COMMENT_ID.value].append(
                    annot_id
                )
                df_dict[CommentExtractionColumns.COMMENT_NUM.value].append(
                    comment_num
                )
                df_dict[CommentExtractionColumns.PAGE_NUM.value].append(
                    page_num + 1
                )
                df_dict[CommentExtractionColumns.COMMENT.value].append(
                    annot.get("/Contents", "")
                )
                df_dict[CommentExtractionColumns.COMMENTER.value].append(
                    annot.get("/T")
                )
                df_dict[CommentExtractionColumns.COMMENT_DATE.value].append(
                    format_date(annot.get("/CreationDate"), logger)
                )
                if annot.get("/IRT"):
                    df_dict[CommentExtractionColumns.REF_TEXT.value].append(
                        None
                    )
                    comment_found = False
                    reply_id = get_annotation_id(annot.get("/IRT"))
                    for index, comment_id in enumerate(
                        df_dict[CommentExtractionColumns.COMMENT_ID.value]
                    ):
                        if comment_id == reply_id:
                            df_dict[
                                CommentExtractionColumns.IS_REPLY_TO.value
                            ].append(
                                df_dict[
                                    CommentExtractionColumns.COMMENT_NUM.value
                                ][index]
                            )
                            comment_found = True
                            break
                    if not comment_found:
                        df_dict[
                            CommentExtractionColumns.IS_REPLY_TO.value
                        ].append(None)
                else:
                    # Get the coordinates of the annotation
                    quad_points = annot.get("/QuadPoints")
                    if quad_points:
                        page_result = analyzed_result.pages[
                            page_num
                        ]  # Page numbers are zero-indexed
                        text_near_annotation = (
                            self._get_ref_text_by_quad_points(
                                page_result, quad_points, page.mediabox.height
                            )
                        )
                        df_dict[
                            CommentExtractionColumns.REF_TEXT.value
                        ].append(text_near_annotation)
                    else:
                        df_dict[
                            CommentExtractionColumns.REF_TEXT.value
                        ].append(None)
                    df_dict[CommentExtractionColumns.IS_REPLY_TO.value].append(
                        None
                    )
                    comment_num += 1

        logger.info("Preparing excel of comments...")
        df = pd.DataFrame(df_dict)
        df.drop(
            [CommentExtractionColumns.COMMENT_ID.value], axis=1, inplace=True
        )
        df.fillna(COMMENT_EXTRACTION_NULL_VALUE, inplace=True)
        return df
