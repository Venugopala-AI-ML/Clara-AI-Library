import datetime
import re
from io import BytesIO

from azure.ai.documentintelligence.models import AnalyzeResult, BoundingRegion
from pypdf import PdfReader, PdfWriter
from pypdf.generic import (
    ArrayObject,
    DictionaryObject,
    FloatObject,
    NameObject,
    RectangleObject,
    TextStringObject,
)

from agents_apis.configs.logging_config import logger as log
from agents_apis.document_proofreader.proofreader_dto import Error
from clara_ai.azure.document_intelligence import (
    get_text_bounding_regions_from_paragraph,
    get_pypdf_coords
)


class DocumentAnnotator:
    def py_pdf_rect(
        self, bounding_region: BoundingRegion, page_height: float
    ) -> tuple[float, float, float, float, float, float, float, float]:
        p = bounding_region.polygon
        rect = [p[6] * 72, p[7] * 72, p[2] * 72, p[3] * 72]
        # rect = [r * 72 for r in rect]
        rect[1] = page_height - rect[1]
        rect[3] = page_height - rect[3]
        return rect

    def remove_non_alphanumeric_end(self, text):
        # Use regex to remove non-alphanumeric characters at the end of each word
        return re.sub(
            r"\b\w*\W+\b", lambda match: match.group(0).rstrip(r"\W"), text
        )

    def _get_paragraph_element_coordinates(
        self,
        element_locator: str,
        element_value: str,
        analyzed_result: AnalyzeResult,
    ) -> list[BoundingRegion] | None:
        para_index = None
        table_index = None
        if element_locator.startswith("p"):
            try:
                para_index = int(element_locator[1:])
            except ValueError as e:
                log.error(f"Invalid paragraph locator: '{element_locator}'")
                return
        elif element_locator.startswith("t"):
            # # Here it might provide table cell id "t0c0.0"
            try:
                table_index, cell_indexes = element_locator[1:].split("c")
                table_index = int(table_index)
                row_index, col_index = cell_indexes.split(".")
                row_index = int(row_index)
                col_index = int(col_index)
            except ValueError as e:
                log.error(f"Invalid table cell locator: '{element_locator}'")
                return
        else:
            log.error(f"Invalid paragraph locator '{element_locator}'")
            return
        if para_index is not None:
            bounding_regions = get_text_bounding_regions_from_paragraph(
                element_value, para_index, analyzed_result, False
            )
            if not bounding_regions:
                log.error(
                    f"Text '{element_value}' not found in para index {para_index}"
                )
                return
            return bounding_regions
        else:
            for cell in analyzed_result.tables[table_index].cells:
                if (
                    cell.row_index == row_index
                    and cell.column_index == col_index
                ):
                    if not cell.bounding_regions:
                        return
                    return cell.bounding_regions

    def _annotate_pdf_document(
        self,
        document: BytesIO,
        doc_errors: list[Error],
        analyzed_result: AnalyzeResult,
        commenter: str = "no-reply-KPMGClaraAI@kpmg.com",
    ) -> BytesIO:
        """
        Annotates document with comments provided in `doc_errors`.
        Modifies original `document`.

        Note:
        For pypdf:
        rect: (x1, y1, x2, y2) where x1, y1 are bottom-left coordinates
        and x2, y2 are top-right coordinates
        quad_points: (x1, y2, x2, y2, x1, y1, x2, y1) which means
        coordinates from top-left -> top-right -> bottom-left -> bottom-right

        For form-recognizer pdf result:
        bounding_box: A list of 4 points representing the quadrilateral bounding box
        that outlines the text. The points are listed in clockwise
        order: top-left, top-right, bottom-right, bottom-left.
        Units are in pixels for images and inches for PDF.
        """
        log.info("Annotating pdf document with error comments...")

        reader = PdfReader(document)
        writer = PdfWriter()
        for page in reader.pages:
            writer.add_page(page)
        creation_date = TextStringObject(
            datetime.datetime.now(datetime.UTC).strftime(
                "D:%Y%m%d%H%M%S+00'00'"
            )
        )
        highlight_color = ArrayObject(
            (FloatObject(n) for n in (1, 1, 0))
        )  # # yellow
        sub_type = NameObject("/Highlight")
        commenter = TextStringObject(commenter)

        # total_pages = len(reader.pages)
        for error in doc_errors:
            try:
                if error.error_text == error.corrected_text:
                    continue
                bounding_regions = self._get_paragraph_element_coordinates(
                    error.reference, error.error_text, analyzed_result
                )
                if not bounding_regions:
                    continue
                pypdf_coords = get_pypdf_coords(bounding_regions, reader.pages[
                        bounding_regions[0].page_number - 1
                    ].mediabox.height)
                comment = f'Did you mean "{error.corrected_text}"?'
                if error.explanation:
                    comment += f"\nExplanation: {error.explanation}"
                highlight_annotation = DictionaryObject(
                    {
                        NameObject("/Subtype"): sub_type,
                        NameObject("/Rect"): RectangleObject(pypdf_coords.rect),
                        NameObject("/QuadPoints"): ArrayObject(
                            [
                                FloatObject(quad_point)
                                for quad_point in pypdf_coords.quad_points
                            ]
                        ),
                        NameObject("/C"): highlight_color,
                        NameObject("/T"): commenter,
                        NameObject("/Contents"): TextStringObject(comment),
                        NameObject("/CreationDate"): creation_date,
                    }
                )
                writer.add_annotation(
                    page_number=bounding_regions[0].page_number - 1,
                    annotation=highlight_annotation,
                )
            except Exception as e:
                log.error(
                    f"Error while adding annotation | {error} | {type(e)}: {str(e)}"
                )
                continue
        buffer = BytesIO()
        writer.write(buffer)
        buffer.seek(0)
        return buffer

    def _get_reference_coordinates(
        self,
        element_locator: str,
        analyzed_result: AnalyzeResult,
    ) -> BoundingRegion | None:
        para_index = None
        table_index = None
        if element_locator.startswith("p"):
            try:
                para_index = int(element_locator[1:])
            except ValueError as e:
                log.error(f"Invalid paragraph locator: '{element_locator}'")
                return
        elif element_locator.startswith("t"):
            # # Here it might provide table cell id "t0c0.0"
            try:
                table_index, cell_indexes = element_locator[1:].split("c")
                table_index = int(table_index)
                row_index, col_index = cell_indexes.split(".")
                row_index = int(row_index)
                col_index = int(col_index)
            except ValueError as e:
                log.error(f"Invalid table cell locator: '{element_locator}'")
                return
        else:
            log.error(f"Invalid paragraph locator '{element_locator}'")
            return
        if para_index is not None:
            required_para = analyzed_result.paragraphs[para_index]
            if not (required_para and required_para.bounding_regions):
                log.error(f"Paragraph at index {para_index} is empty")
                return
            return required_para.bounding_regions[0]

        else:
            for cell in analyzed_result.tables[table_index].cells:
                if (
                    cell.row_index == row_index
                    and cell.column_index == col_index
                ):
                    if not cell.bounding_regions:
                        log.error(
                            f"Cell Bounding Region at index {table_index} is empty"
                        )
                        return
                    return cell.bounding_regions[0]
