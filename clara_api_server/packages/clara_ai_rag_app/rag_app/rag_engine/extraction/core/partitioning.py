import csv
import os
import re
import subprocess
import tempfile
from io import BytesIO, StringIO

import openpyxl
import xlrd
from azure.ai.documentintelligence.models import (
    AnalyzeResult,
)
from beartype.typing import List, Optional, Tuple
from bs4 import BeautifulSoup
from docx import Document
from pptx import Presentation
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from clara_ai.api_utils.logging.ray_log_handler import RayLogHandler
from clara_ai.datamodels.document_types.base_document import (
    assign_ids_to_documents,
)
from clara_ai.datamodels.document_types.chat_document import (
    SearchIndexFileContentChunkDocument,
)
from clara_ai.openai.openai_utils import AzureOpenAiApi

# from rag_app.rag_engine import common_svc, application_id, prompt_service
from rag_app.utilities.utils import convert_file_to_base64

logger, log_handler = RayLogHandler.get_handled_logger(fallback_name=__name__)


def _normalize_coordinates(coordinates: List[dict | float]) -> tuple:
    """Normalize the given coordinates into a tuple of dictionaries with "x" and "y" keys.

    Args:
        coordinates (List[Union[dict, float]]):
            - If the first element is a dictionary, assumes the entire list consists of dictionaries
              and returns it as a tuple.
            - Otherwise, assumes the list contains eight float values representing four (x, y) pairs.

    Returns:
        tuple: A tuple of dictionaries, each containing "x" and "y" keys with corresponding float values.

    Example:
        >>> _normalize_coordinates([{"x": 1, "y": 2}, {"x": 3, "y": 4}])
        ({"x": 1, "y": 2}, {"x": 3, "y": 4})

        >>> _normalize_coordinates([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0])
        ({"x": 1.0, "y": 2.0}, {"x": 3.0, "y": 4.0}, {"x": 5.0, "y": 6.0}, {"x": 7.0, "y": 8.0})

    """
    if isinstance(coordinates[0], dict):
        return tuple(coordinates)
    else:
        p = coordinates
        return (
            {"x": p[0], "y": p[1]},
            {"x": p[2], "y": p[3]},
            {"x": p[4], "y": p[5]},
            {"x": p[6], "y": p[7]},
        )


class DocumentPartitioner:
    def __init__(self, to_embed_image: Optional[bool] = False):
        self.to_embed_image = to_embed_image
        pass

    def format_analyze_result_into_chunks(
        self,
        analyze_result: AnalyzeResult,
        filename: str,
        char_threshold=0,
        filterable_metadata: dict[str, str] = None,
        figures_content=(),
    ) -> Tuple[
        List[SearchIndexFileContentChunkDocument],
        List[SearchIndexFileContentChunkDocument],
    ]:
        """Formats the analyzed result into chunked documents for indexing.

        This function processes paragraphs, tables, sections, and figures extracted from the
        `analyze_result` and converts them into structured `SearchIndexFileContentChunkDocument` instances.

        Args:
            analyze_result (AnalyzeResult): The extracted analysis result containing paragraphs, tables, and sections.
            filename (str): The name of the file being processed.
            image_detection (bool): A flag indicating whether image detection should be considered.
            char_threshold (int, optional): Minimum character threshold for paragraph grouping. Defaults to 0.
            partition_key (str, optional): An optional conversation identifier for linking chunks. Defaults to None.
            file_id (str, optional): An optional file identifier for linking chunks. Defaults to None.
            figures_content (tuple, optional): Additional content related to figures. Defaults to an empty tuple.

        Returns:
            List[SearchIndexFileContentChunkDocument]:
                A list of structured chunked documents containing formatted paragraphs, tables, and sections.

        Example:
        >>> analyze_result = {"paragraphs": [...], "tables": [...], "sections": [...]}
        >>> formatted_chunks = format_analyze_result_into_chunks(analyze_result, "document.pdf", True, 50)
        >>> print(formatted_chunks)  # List of SearchIndexFileContentChunkDocument instances

        """
        paragraphs = analyze_result.get("paragraphs", [])
        tables = analyze_result.get("tables", [])
        sections = analyze_result.get("sections", [])
        # paragraphs = analyze_result_dict.get("paragraphs", [])
        # tables = analyze_result_dict.get("tables", [])
        # sections = analyze_result_dict.get("sections", [])
        figures = List(figures_content)
        processed_paragraph_indices = set()
        processed_table_indices = set()
        processed_sections = set()
        processed_figures = set()

        formatted_output: List[SearchIndexFileContentChunkDocument] = []
        image_with_base64_value: List[SearchIndexFileContentChunkDocument] = []
        data_enrichment = ""

        # Functions to process paragraphs and tables
        def process_paragraph(index, headings):
            """Processes a paragraph by extracting its content, role, and coordinates,
            and adds it to the formatted output if it meets the required conditions.

            Args:
                index (int): Index of the paragraph in the analyze result.
                headings (list): List of hierarchical section headings for the paragraph.

            """
            if index in processed_paragraph_indices:
                return
            processed_paragraph_indices.add(index)
            paragraph = paragraphs[index]
            # collect role information, exclude some of the roles
            role = paragraph.get("role", "")
            if role not in {
                "footnote",
                "pageHeader",
                "pageFooter",
                "pageNumber",
                "sectionHeading",
                "title",
            }:
                role = None
            content = paragraph["content"]
            bounding_regions = paragraph["boundingRegions"]
            bounding_region = bounding_regions[0]
            page_number = bounding_region["pageNumber"]
            polygon = _normalize_coordinates(bounding_region["polygon"])

            window_content = ""
            current_char_count = len(content)

            if current_char_count < char_threshold:
                window_content = content
                # Initialize the window indices
                start = index - 1
                end = index + 1

                # Keep adding paragraphs to the window until the threshold is reached
                while current_char_count < char_threshold and (
                    start >= 0 or end < len(paragraphs)
                ):
                    if start >= 0:
                        prev_paragraph = paragraphs[start]
                        prev_content = prev_paragraph["content"]
                        if prev_content:
                            window_content = (
                                prev_content + "\n" + window_content
                            )
                            current_char_count += len(prev_content)
                        start -= 1
                    if end < len(paragraphs):
                        next_paragraph = paragraphs[end]
                        next_content = next_paragraph["content"]
                        if next_content:
                            window_content += "\n" + next_content
                            current_char_count += len(next_content)
                        end += 1
                    else:
                        break

            if content:
                formatted_output.append(
                    SearchIndexFileContentChunkDocument.create_instance(
                        pagenumber=page_number,
                        text=content,
                        filename=filename,
                        content_coordinates=polygon,
                        data_enrichment=data_enrichment,
                        section_hierarchy=headings.copy(),
                        content_role=role,
                        custom_filter_fields=filterable_metadata,
                    )
                )

        def process_table(index, headings):
            """Processes a table from the extracted analysis result and formats it into a structured chunk document.

            This function extracts the content of a table, converts it into markdown format, and stores
            it as a `SearchIndexFileContentChunkDocument`. It also tracks referenced paragraphs to avoid duplication.

            Args:
                index (int): The index of the table in the `tables` list.
                headings (list): A list representing the hierarchical section headings for the table.

            Returns:
                list: A list of referenced paragraph indices that were used in the table.

            Side Effects:
                - Updates `processed_table_indices` to keep track of processed tables.
                - Updates `processed_paragraph_indices` with paragraphs referenced in the table.
                - Appends a `SearchIndexFileContentChunkDocument` instance to `formatted_output` if content exists.

            Example:
                >>> table_index = 0
                >>> headings = ["Section 1", "Subsection A"]
                >>> referenced_paragraphs = process_table(table_index, headings)
                >>> print(referenced_paragraphs)  # List of paragraph indices referenced in the table

            """
            if index in processed_table_indices:
                return []
            processed_table_indices.add(index)
            table = tables[index]
            content, referenced_paragraphs = self.create_markdown_table(
                table["cells"]
            )
            processed_paragraph_indices.update(referenced_paragraphs)
            bounding_regions = table["boundingRegions"]
            bounding_region = bounding_regions[0]
            page_number = bounding_region["pageNumber"]
            polygon = _normalize_coordinates(bounding_region["polygon"])
            # window_content = ""

            if content:
                formatted_output.append(
                    SearchIndexFileContentChunkDocument.create_instance(
                        pagenumber=page_number,
                        text=content,
                        filename=filename,
                        content_coordinates=polygon,
                        data_enrichment=data_enrichment,
                        section_hierarchy=headings.copy(),
                        content_role="table",
                        custom_filter_fields=filterable_metadata,
                    )
                )

            return referenced_paragraphs

        def process_figure(index, headings):
            """Processes a figure from the extracted analysis result and formats it into a structured chunk document.

            If image detection is enabled, this function extracts the figure's content, applies data enrichment (if any),
            and stores the processed data as a `SearchIndexFileContentChunkDocument`. It tracks processed figures to avoid
            duplication, and can handle both textual and image content. Additionally, if the figure is an image, it encodes
            it into a base64 string and stores that as part of the content.

            Args:
                index (int): The index of the figure in the `figures` list.
                headings (list): A list representing the hierarchical section headings for the figure.

            Returns:
                None: This function updates the `formatted_output` and `image_with_base64_value` lists.

            Side Effects:
                - Updates `processed_figures` to track processed figures, preventing duplication.
                - Calls `self.data_enrichment_for_image()` to process image data (though currently, no enrichment is applied).
                - Appends a `SearchIndexFileContentChunkDocument` instance to `formatted_output` for textual content.
                - Appends a `SearchIndexFileContentChunkDocument` instance to `image_with_base64_value` for image content (in base64 format).
                - Logs any errors encountered during processing.

            Raises:
                Exception: Logs any errors encountered while processing the figure.

            Example:
                >>> figure_index = 0
                >>> headings = ["Chapter 1", "Figure Section"]
                >>> process_figure(figure_index, headings)
                # If successful, the formatted figure content is added to `formatted_output` and/or `image_with_base64_value`.

            """
            try:
                if index in processed_figures or not figures:
                    return
                processed_figures.add(index)
                figure = figures[index]

                content = figure.get("description")

                bounding_regions = figure["details"]["boundingRegions"]
                bounding_region = bounding_regions[0]
                page_number = bounding_region["pageNumber"]
                polygon = _normalize_coordinates(bounding_region["polygon"])

                if content:
                    formatted_output.append(
                        SearchIndexFileContentChunkDocument.create_instance(
                            pagenumber=page_number,
                            text=content,
                            filename=filename,
                            content_coordinates=polygon,
                            data_enrichment="",
                            section_hierarchy=headings.copy(),
                            content_role="figure",
                            custom_filter_fields=filterable_metadata,
                        )
                    )
                if self.to_embed_image and not figure["is_icon"]:
                    content_as_base64 = convert_file_to_base64(
                        figure["data"].getvalue()
                    )
                    image_with_base64_value.append(
                        SearchIndexFileContentChunkDocument.create_instance(
                            pagenumber=page_number,
                            text=content,
                            filename=filename,
                            content_coordinates=polygon,
                            data_enrichment="",
                            section_hierarchy=headings.copy(),
                            content_role="figure",
                            is_image=True,
                            content_as_base64_string=content_as_base64,
                        )
                    )
                    if image_with_base64_value:
                        assign_ids_to_documents(image_with_base64_value)

            except Exception as e:
                logger.error(
                    f"Error Parsing with Figure | {type(e)}: {str(e)}",
                    exc_info=True,
                )
                pass

        # Simplified recursive function to process elements
        def process_elements(elements, headings):
            """Processes a list of elements (paragraphs, tables, sections, and figures)
            and organizes them into a structured format based on headings.

            This function iterates through the given `elements` list and determines
            whether each element is a paragraph, table, section, or figure. It processes
            paragraphs based on their role (e.g., headings) and groups related elements
            under the appropriate heading. It also ensures that sub-elements under
            a heading are processed before moving to the next heading.

            Args:
                elements (list): A list of element references (e.g., "/paragraphs/0", "/tables/1").
                headings (list): A list of hierarchical section headings to maintain the document structure.

            Returns:
                None: This function does not return anything but processes elements and updates global data structures.

            Side Effects:
                - Calls `process_paragraph()` to handle paragraphs.
                - Calls `process_table()` to handle tables.
                - Calls `process_section()` to handle sections.
                - Calls `process_figure()` to handle figures.
                - Updates the `headings` list dynamically to reflect hierarchical document structure.

            Example:
                >>> elements = ["/paragraphs/0", "/tables/1", "/figures/2"]
                >>> headings = []
                >>> process_elements(elements, headings)
                # Processes the elements and structures them according to headings.

            """
            i = 0
            while i < len(elements):
                element = elements[i]
                if element.startswith("/paragraphs/"):
                    para_index = int(element[len("/paragraphs/") :])
                    paragraph = paragraphs[para_index]
                    role = paragraph.get("role", "")
                    is_heading = role in ["title", "sectionHeading"]

                    if is_heading:
                        # Add the heading to the headings list
                        heading_text = paragraph["content"]
                        headings.append(heading_text)
                        # Process the heading paragraph if needed
                        process_paragraph(para_index, headings)
                        # Process the following elements under this heading
                        i += 1
                        sub_elements = []
                        while i < len(elements):
                            next_element = elements[i]
                            if next_element.startswith("/paragraphs/"):
                                next_para_index = int(
                                    next_element[len("/paragraphs/") :]
                                )
                                next_paragraph = paragraphs[next_para_index]
                                next_role = next_paragraph.get("role", "")
                                next_is_heading = next_role in [
                                    "title",
                                    "sectionHeading",
                                ]
                                if next_is_heading:
                                    # Found next heading, break to process it separately
                                    break
                                else:
                                    sub_elements.append(next_element)
                            elif next_element.startswith("/sections/"):
                                # Subsection, add it to sub_elements
                                sub_elements.append(next_element)
                            elif next_element.startswith("/tables/"):
                                # Add table to sub_elements
                                sub_elements.append(next_element)
                            elif next_element.startswith("/figures/"):
                                # Add figure to sub_elements
                                sub_elements.append(next_element)
                            else:
                                # Handle unknown element types if necessary
                                pass
                            i += 1
                        # Process collected sub-elements with the updated headings
                        if sub_elements:
                            process_elements(sub_elements, headings)
                        # After processing, remove the heading
                        headings.pop()
                    else:
                        # Not a heading, process with current headings
                        process_paragraph(para_index, headings)
                        i += 1

                elif element.startswith("/tables/"):
                    table_index = int(element[len("/tables/") :])
                    process_table(table_index, headings)
                    i += 1
                elif element.startswith("/sections/"):
                    section_index = int(element[len("/sections/") :])
                    process_section(section_index, headings)
                    i += 1
                elif element.startswith("/figures/"):
                    figure_index = int(element[len("/figures/") :])
                    process_figure(figure_index, headings)
                    i += 1
                else:
                    # Handle unknown element types if necessary
                    i += 1

        def process_section(index, headings):
            """Processes a document section by handling its nested elements (paragraphs, tables, figures, etc.).

            This function retrieves the section at the given `index`, extracts its elements,
            and processes them using `process_elements()`. It ensures each section is processed
            only once and maintains the correct document structure using `headings`.

            Args:
                index (int): The index of the section in the `sections` list.
                headings (list): A list representing the hierarchical section headings.

            Returns:
                None: This function does not return anything but processes elements and updates global data structures.

            Side Effects:
                - Updates `processed_sections` to track processed sections.
                - Calls `process_elements()` to process paragraphs, tables, and figures within the section.

            Example:
                >>> section_index = 0
                >>> headings = []
                >>> process_section(section_index, headings)
                # Processes all elements within the specified section.

            """
            if index in processed_sections:
                return
            processed_sections.add(index)
            section = sections[index]
            elements = section.get("elements", [])
            process_elements(elements, headings)

        # Start processing from the root section
        headings = []
        if sections:
            # for index in range(len(sections)):
            process_section(0, headings)

            # Process any remaining tables not yet processed
            for index in range(len(tables)):
                if index not in processed_table_indices:
                    process_table(index, headings)

            # Process any remaining paragraphs not yet processed
            # for index in range(len(paragraphs)):
            #     if index not in processed_paragraph_indices:
            #         process_paragraph(index, headings)

            for index in range(len(figures)):
                if index not in processed_figures:
                    process_figure(index, headings)

        else:
            # No sections, process paragraphs, tables, and figures directly
            all_referenced_paragraphs = []
            if tables:
                for index in range(len(tables)):
                    reffed_paragraphs = process_table(index, headings)
                    all_referenced_paragraphs.extend(reffed_paragraphs)

            if paragraphs:
                # Remove the paragraphs that are referenced by tables
                if len(all_referenced_paragraphs) > 0:
                    indices = sorted(all_referenced_paragraphs, reverse=True)

                    for index in indices:
                        del paragraphs[index]
                for index in range(len(paragraphs)):
                    process_paragraph(index, headings)

            if figures:
                # need to test this
                for index in range(len(figures)):
                    process_figure(index, headings)

        return formatted_output, image_with_base64_value

    def convert_file_to_markdown_pages(
        self, file_bytes: bytes, file_extension: str
    ) -> List[str]:
        """Converts a file (Excel or CSV) into a list of markdown-formatted pages.

        This function processes different file types (`.xlsx`, `.xls`, `.csv`) and converts
        them into markdown tables. Each sheet (for Excel files) or the entire file (for CSV)
        is converted into a markdown-formatted string and returned as a list of markdown pages.

        Args:
            file_bytes (bytes): The binary content of the file.
            file_extension (str): The file extension (must be one of `.xlsx`, `.xls`, or `.csv`).

        Returns:
            List[str]: A list of markdown-formatted strings, where each string represents a sheet (for Excel files)
            or the entire content (for CSV files).

        Raises:
            ValueError: If the provided file extension is unsupported.

        Example:
            >>> with open("example.xlsx", "rb") as f:
            >>>     file_bytes = f.read()
            >>> markdown_pages = convert_file_to_markdown_pages(file_bytes, ".xlsx")
            >>> print(markdown_pages)
            # Outputs a list of markdown-formatted tables for each sheet in the Excel file.

        """
        if file_extension == ".xlsx":
            wb = openpyxl.load_workbook(filename=BytesIO(file_bytes))
            markdown_pages = []
            for sheet_name in wb.sheetnames:
                sheet = wb[sheet_name]
                markdown_table = self.create_markdown_table_from_xlsx_sheet(
                    sheet
                )
                markdown_pages.append(markdown_table)
            return markdown_pages

        elif file_extension == ".xls":
            wb = xlrd.open_workbook(file_contents=BytesIO(file_bytes).read())
            markdown_pages = []
            for sheet_index in range(wb.nsheets):
                sheet = wb.sheet_by_index(sheet_index)
                markdown_table = (
                    self.create_markdown_table_chunks_from_xls_sheet(sheet)
                )
                markdown_pages.append(markdown_table)
            return markdown_pages

        elif file_extension == ".csv":
            csv_data = StringIO(file_bytes.decode("utf-8"))
            reader = csv.reader(csv_data)
            markdown_pages = self.create_markdown_table_chunks_from_csv(reader)
            return markdown_pages

        else:
            raise ValueError(f"Unsupported file extension: {file_extension}")

    def create_base_chunks_from_markdown_pages(
        self,
        markdown_pages: List[str],
        filename: str,
        metadata: dict[str, str] | None = None,
    ) -> List[SearchIndexFileContentChunkDocument]:
        """Converts markdown-formatted pages into structured content chunks.

        This function takes a list of markdown-formatted pages and converts each page into
        a `SearchIndexFileContentChunkDocument` instance. Each chunk represents a page
        and is assigned a page number, filename, and other metadata.

        Args:
            markdown_pages (List[str]): A list of markdown-formatted strings, where each string represents a page.
            filename (str): The name of the file from which the markdown pages were extracted.
            partition_key (str): The conversation ID associated with the content (default: "system" if None).

        Returns:
            List[SearchIndexFileContentChunkDocument]: A list of structured content chunks,
            each representing a markdown page.

        Example:
            >>> markdown_pages = ["| Col1 | Col2 |\n|------|------|\n| A    | B    |", "..."]
            >>> filename = "example.xlsx"
            >>> partition_key = "12345"
            >>> chunks = create_base_chunks_from_markdown_pages(markdown_pages, filename, partition_key)
            >>> print(chunks)
            # Outputs a list of structured content chunks for indexing.

        Notes:
            - The `content_coordinates` field is set to a placeholder empty dictionary structure.
            - The `content_role` is set to `"spreadsheet"`, assuming the content comes from tabular data.

        """
        base_chunks = []
        for i, markdown_page in enumerate(markdown_pages):
            base_chunks.append(
                SearchIndexFileContentChunkDocument.create_instance(
                    pagenumber=i + 1,
                    text=markdown_page,
                    filename=filename,
                    data_enrichment="",
                    section_hierarchy=[],
                    content_role="spreadsheet",
                    custom_filter_fields=metadata,
                )
            )
        return base_chunks

    @staticmethod
    def generate_formatted_output_for_docx_file(
        data: bytes, filename: str, partition_key: str, file_id: str
    ) -> List[SearchIndexFileContentChunkDocument]:
        """Converts a DOCX file into structured content chunks.

        This function reads a DOCX file from its binary data, extracts text from its paragraphs,
        and converts the text into a list of `SearchIndexFileContentChunkDocument` instances.
        Each paragraph with non-empty text is treated as a separate content chunk.

        Args:
            data (bytes): The binary content of the DOCX file.
            filename (str): The name of the DOCX file.
            partition_key (str): The conversation ID associated with the content (default: "system" if None).

        Returns:
            List[SearchIndexFileContentChunkDocument]: A list of structured content chunks,
            each representing a non-empty paragraph from the DOCX file.

        Example:
            >>> with open("example.docx", "rb") as f:
            >>>     data = f.read()
            >>> filename = "example.docx"
            >>> partition_key = "12345"
            >>> chunks = generate_formatted_output_for_docx_file(data, filename, partition_key)
            >>> print(chunks)
            # Outputs a list of structured content chunks for indexing.

        Notes:
            - Each non-empty paragraph is assigned a sequential page number.
            - The `content_coordinates` field is set to a placeholder empty dictionary structure.
            - The `content_role` is set to `"text document"`, assuming the content is standard text.

        """
        """docx files are convert into document objects and the data
        is converted into a particular format"""
        formatted_output: List[SearchIndexFileContentChunkDocument] = []
        doc = Document(BytesIO(data))
        count = 1
        for i, para in enumerate(doc.paragraphs):
            if para.text is not None and para.text.strip() != "":
                formatted_output.append(
                    SearchIndexFileContentChunkDocument.create_instance(
                        pagenumber=count,
                        text=para.text,
                        filename=filename,
                        content_coordinates=({}, {}, {}, {}),
                        data_enrichment="",
                        section_hierarchy=[],
                        content_role="text document",
                        partition_key=(
                            partition_key
                            if partition_key is not None
                            else "system"
                        ),
                        file_id=(file_id if file_id is not None else "system"),
                    )
                )
                count += 1
        return formatted_output

    @staticmethod
    def generate_formatted_output_for_pptx_file(
        data: bytes, filename: str, partition_key: str, file_id: str
    ) -> List[SearchIndexFileContentChunkDocument]:
        """Converts a PPTX (PowerPoint) file into structured content chunks.

        This function reads a PPTX file from its binary data, extracts text from each slide,
        and converts the text into a list of `SearchIndexFileContentChunkDocument` instances.
        Each slide with non-empty text is treated as a separate content chunk.

        Args:
            data (bytes): The binary content of the PPTX file.
            filename (str): The name of the PPTX file.
            partition_key (str): The conversation ID associated with the content (default: "system" if None).
            file_id (str): The unique identifier of the file (default: "system" if None).

        Returns:
            List[SearchIndexFileContentChunkDocument]: A list of structured content chunks,
            each representing non-empty text extracted from a slide.

        Example:
            >>> with open("presentation.pptx", "rb") as f:
            >>>     data = f.read()
            >>> filename = "presentation.pptx"
            >>> partition_key = "12345"
            >>> chunks = generate_formatted_output_for_pptx_file(data, filename, partition_key)
            >>> print(chunks)
            # Outputs a list of structured content chunks for indexing.

        Notes:
            - Each slide is assigned a sequential page number starting from 1.
            - The `content_coordinates` field is set to a placeholder empty dictionary structure.
            - The `content_role` is set to `"text document"`, assuming the content is standard text.
            - Shapes with text are extracted, and each slide's text is concatenated.

        """
        formatted_output = []
        prs = Presentation(BytesIO(data))

        for slide_number, slide in enumerate(prs.slides, start=1):
            slide_text = ""
            for shape in slide.shapes:
                if hasattr(shape, "text"):
                    slide_text += shape.text + "\n"

            if slide_text.strip():  # Only add if there's actual text content
                formatted_output.append(
                    SearchIndexFileContentChunkDocument.create_instance(
                        pagenumber=slide_number,
                        text=slide_text.strip(),
                        filename=filename,
                        content_coordinates=({}, {}, {}, {}),
                        data_enrichment="",
                        section_hierarchy=[],
                        content_role="text document",
                        partition_key=(
                            partition_key
                            if partition_key is not None
                            else "system"
                        ),
                        file_id=(file_id if file_id is not None else "system"),
                    )
                )

        return formatted_output

    @staticmethod
    def convert_doc_to_text(doc_bytes):
        """Converts a .doc file (Microsoft Word 97-2003) into plain text using the Antiword tool.

        This function temporarily saves the provided binary `.doc` file, then uses the `antiword`
        command-line tool to extract text content from the document. The extracted text is returned as a string.

        Args:
            doc_bytes (bytes): The binary content of the `.doc` file.

        Returns:
            str or None: The extracted text from the document, or `None` if an error occurs during conversion.

        Raises:
            Exception: If any error occurs during the conversion process, it is logged and `None` is returned.

        Example:
            >>> with open("example.doc", "rb") as f:
            >>>     doc_bytes = f.read()
            >>> text_content = convert_doc_to_text(doc_bytes)
            >>> print(text_content)
            # Outputs the extracted text from the .doc file.

        Notes:
            - This function requires `antiword` to be installed. It attempts to install it if missing.
            - Temporary files are used to store the `.doc` file and extracted text, which are deleted after processing.
            - The function logs errors if any issues occur during the conversion process.

        """
        temp_doc_file = tempfile.NamedTemporaryFile(
            suffix=".doc", delete=False
        )
        temp_doc_file.write(doc_bytes)
        temp_doc_file.close()
        temp_text_file = tempfile.NamedTemporaryFile(
            suffix=".txt", delete=False
        )
        try:
            text_content = None
            subprocess.run(["sudo", "apt-get", "install", "antiword"])
            subprocess.run(
                ["antiword", temp_doc_file.name], stdout=temp_text_file
            )
            temp_text_file.close()
            with open(temp_text_file.name, encoding="utf-8") as f:
                text_content = f.read()
            os.unlink(temp_doc_file.name)
            os.unlink(temp_text_file.name)
            return text_content
        except Exception as e:
            logger.error(
                "Error converting doc to text",
                exc_info=e,
            )
            return None

    def generate_formatted_output_for_doc_file(
        self, data: str, filename: str, partition_key: str, file_id: str
    ) -> List[SearchIndexFileContentChunkDocument]:
        """Converts a `.doc` file into structured text content chunks.

        This function extracts text from a `.doc` (Microsoft Word 97-2003) file using `convert_doc_to_text()`,
        splits the text into sections based on double newlines, and structures it into
        `SearchIndexFileContentChunkDocument` instances.

        Args:
            data (str): The binary content of the `.doc` file.
            filename (str): The name of the file being processed.
            partition_key (str): The conversation ID associated with the content (default: "system" if None).
            file_id (str): The unique identifier of the file (default: "system" if None).

        Returns:
            List[SearchIndexFileContentChunkDocument]: A list of structured content chunks,
            each representing a portion of the extracted text.

        Example:
            >>> with open("example.doc", "rb") as f:
            >>>     doc_bytes = f.read()
            >>> filename = "example.doc"
            >>> partition_key = "12345"
            >>> chunks = generate_formatted_output_for_doc_file(doc_bytes, filename, partition_key)
            >>> print(chunks)
            # Outputs structured content chunks extracted from the .doc file.

        Notes:
            - The `.doc` file's text is extracted using `convert_doc_to_text()`.
            - The text is split into sections using double newlines as delimiters.
            - The `content_coordinates` field is set to a placeholder empty dictionary structure.
            - Each section is treated as a separate content chunk with an assigned page number.

        """
        """The data from doc file is converted to text and then reshaped into a particular format"""
        text_content = self.convert_doc_to_text(data)
        formatted_output: List[SearchIndexFileContentChunkDocument] = []
        pages = text_content.split("\n\n")
        for i, page in enumerate(pages):
            formatted_output.append(
                SearchIndexFileContentChunkDocument.create_instance(
                    pagenumber=i + 1,
                    text=page.strip(),
                    filename=filename,
                    content_coordinates=({}, {}, {}, {}),
                    data_enrichment="",
                    section_hierarchy=[],
                    content_role="text document",
                    partition_key=(
                        partition_key
                        if partition_key is not None
                        else "system"
                    ),
                    file_id=(file_id if file_id else "system"),
                )
            )
        return formatted_output

    @staticmethod
    def chunk_string_by_word_count(string, word_count):
        """Chunk a string into a list of strings based on a specific word count.

        Args:
            string (str): The input string to be chunked.
            word_count (int): The desired word count per chunk.

        Returns:
            list: A list of strings, each representing a chunk of words.

        """
        words = string.split()
        chunks = []
        current_chunk = []

        for word in words:
            current_chunk.append(word)

            if len(current_chunk) == word_count:
                chunks.append(" ".join(current_chunk))
                current_chunk = []

        if current_chunk:
            chunks.append(" ".join(current_chunk))

        return chunks

    def generate_formatted_output_for_html_files(
        self, data: bytes, filename: str, partition_key: str, file_id: str
    ) -> List[SearchIndexFileContentChunkDocument]:
        """Generate formatted output for HTML files.

        Args:
            data (bytes): The HTML content as bytes.
            filename (str): The name of the HTML file.
            partition_key (str): The conversation ID associated with the content.
            file_id (str): The unique identifier of the file.

        Returns:
            list: A List of dictionaries containing the formatted output.

        """
        formatted_output = []
        html_content = data.decode("utf-8", errors="ignore")
        soup = BeautifulSoup(html_content, "lxml")
        text = soup.getText()
        text.replace("\n", "")
        chunks = self.chunk_string_by_word_count(text, 500)

        for i in range(len(chunks)):
            if chunks[i].strip() != "":
                formatted_output.append(
                    SearchIndexFileContentChunkDocument.create_instance(
                        pagenumber=i + 1,
                        text=chunks[i],
                        filename=filename,
                        content_coordinates=({}, {}, {}, {}),
                        data_enrichment="",
                        section_hierarchy=[],
                        content_role="text document",
                        partition_key=(
                            partition_key
                            if partition_key is not None
                            else "system"
                        ),
                        file_id=(file_id if file_id is not None else "system"),
                    )
                )
        return formatted_output

    @staticmethod
    def create_markdown_table(cells):
        """Generates a Markdown-formatted table from a list of table cell data.

        This function constructs a Markdown table by organizing cell data into rows and columns.
        It also extracts paragraph references from the cell elements.

        Args:
            cells (List[dict]): A list of dictionary objects representing table cells.
                Each cell dictionary contains:
                    - "rowIndex" (int): The row index of the cell.
                    - "columnIndex" (int): The column index of the cell.
                    - "content" (str): The textual content of the cell.
                    - "elements" (List[str], optional): A list of element references, which may
                    include references to paragraphs in the format "/paragraphs/{number}".

        Returns:
            Tuple[str, Set[int]]:
                - A string representing the table in Markdown format.
                - A set of integers representing referenced paragraph indices extracted from
                cell elements.

        Example:
            >>> cells = [
            ...     {"rowIndex": 0, "columnIndex": 0, "content": "Name", "elements": []},
            ...     {"rowIndex": 0, "columnIndex": 1, "content": "Age", "elements": []},
            ...     {"rowIndex": 1, "columnIndex": 0, "content": "Alice", "elements": ["/paragraphs/3"]},
            ...     {"rowIndex": 1, "columnIndex": 1, "content": "25", "elements": []},
            ... ]
            >>> markdown_table, references = create_markdown_table(cells)
            >>> print(markdown_table)
            | Name  | Age |
            | ---   | --- |
            | Alice | 25  |
            >>> print(references)
            {3}

        Notes:
            - The function ensures rows and columns are sorted in ascending order.
            - The first row is treated as the table header, and a Markdown separator row is added.
            - Paragraph references are extracted using a regex pattern (`/paragraphs/{number}`).
            - Empty cell content is replaced with an empty string to maintain column alignment.

        """
        # Create a dictionary to hold table data
        table_data = {}
        referenced_paragraphs = set()
        pattern = r"^/paragraphs/(\d+)$"  # Regex pattern to match /paragraph/{number} for paragraph references
        # Populate the dictionary with cell data
        for cell in cells:
            row_index = cell["rowIndex"]
            col_index = cell["columnIndex"]
            content = cell["content"]

            if row_index not in table_data:
                table_data[row_index] = {}

            table_data[row_index][col_index] = content

            if "elements" in cell and cell["elements"]:
                for element in cell["elements"]:
                    match = re.match(pattern, element)
                    if match:
                        paragraph_ref = int(match.group(1))
                        referenced_paragraphs.add(paragraph_ref)

        # Sort the rows and columns and start creating the mark-down table
        markdown_lines = []
        num_columns = 0

        for row_index in sorted(table_data.keys()):
            row_data = table_data[row_index]
            # Ensure columns are in order
            row = [
                row_data.get(col_index, "")
                for col_index in sorted(row_data.keys())
            ]
            if (
                not markdown_lines
            ):  # If header is not created, create header and separator
                num_columns = len(row)
                header = "| " + " | ".join(row) + " |"
                separator = "| " + " | ".join(["---"] * num_columns) + " |"
                markdown_lines.append(header)
                markdown_lines.append(separator)
            else:
                markdown_lines.append("| " + " | ".join(row) + " |")

        return "\n".join(markdown_lines), referenced_paragraphs

    @staticmethod
    def create_markdown_table_from_xlsx_sheet(sheet, chunk_size=10):
        """Converts an Excel worksheet into Markdown-formatted table chunks.

        This function reads the contents of an Excel sheet, organizes the data into a Markdown table format,
        and splits it into smaller chunks for better processing.

        Args:
            sheet (openpyxl.worksheet.worksheet.Worksheet): The Excel worksheet to convert.
            chunk_size (int, optional): The number of data rows (excluding headers) in each Markdown chunk.
                                        Defaults to 10.

        Returns:
            List[str]: A list of Markdown-formatted table chunks, each containing up to `chunk_size` rows.

        Example:
            Suppose the Excel sheet contains the following data:

            | Name  | Age | City      |
            |-------|-----|-----------|
            | Alice | 25  | New York  |
            | Bob   | 30  | San Francisco |

            Calling `create_markdown_table_from_xlsx_sheet(sheet, chunk_size=1)` returns:

            ```python
            [
                "| Name  | Age | City       |\n"
                "| ---   | --- | ---        |\n"
                "| Alice | 25  | New York   |",

                "| Name  | Age | City       |\n"
                "| ---   | --- | ---        |\n"
                "| Bob   | 30  | San Francisco |"
            ]
            ```

        Notes:
            - The first row of the sheet is treated as the table header.
            - Each cell is converted into a string; empty cells are replaced with an empty string.
            - The function uses OpenPyXL utilities to convert numeric column indices into Excel-style letters.
            - The Markdown table is split into chunks based on `chunk_size`, with each chunk including
            the header row for consistency.

        """
        table_data = {}
        for row in sheet.iter_rows():
            for cell in row:
                row_index = cell.row
                cell_column = openpyxl.utils.get_column_letter(cell.column)
                cell_content = (
                    str(cell.value) if cell.value is not None else ""
                )

                if row_index not in table_data:
                    table_data[row_index] = {}

                table_data[row_index][cell_column] = cell_content

        markdown_lines = []
        num_columns = 0

        for row_index in sorted(table_data.keys()):
            row_data = table_data[row_index]
            row = [
                row_data.get(col_index, "")
                for col_index in sorted(row_data.keys())
            ]
            if not markdown_lines:
                num_columns = len(row)
                header = "| " + " | ".join(row) + " |"
                separator = "| " + " | ".join(["---"] * num_columns) + " |"
                markdown_lines.append(header)
                markdown_lines.append(separator)
            else:
                markdown_lines.append("| " + " | ".join(row) + " |")

        # Split markdown_lines into chunks of chunk_size rows each, including the header
        chunks = []
        header = markdown_lines[:2]
        for i in range(2, len(markdown_lines), chunk_size):
            chunk = header + markdown_lines[i : i + chunk_size]
            chunks.append("\n".join(chunk))

        return chunks

    @staticmethod
    def create_markdown_table_chunks_from_xls_sheet(sheet, chunk_size=10):
        """Converts an XLS sheet into Markdown-formatted table chunks.

        This function reads the content of an XLS sheet (using xlrd), organizes the data into a
        Markdown table format, and splits it into smaller chunks for better processing.

        Args:
            sheet (xlrd.sheet.Sheet): The XLS sheet to convert.
            chunk_size (int, optional): The number of data rows (excluding headers) in each Markdown chunk.
                                        Defaults to 10.

        Returns:
            List[str]: A list of Markdown-formatted table chunks, each containing up to `chunk_size` rows.

        Example:
            Suppose the XLS sheet contains the following data:

            | Name  | Age | City      |
            |-------|-----|-----------|
            | Alice | 25  | New York  |
            | Bob   | 30  | San Francisco |

            Calling `create_markdown_table_chunks_from_xls_sheet(sheet, chunk_size=1)` returns:

            ```python
            [
                "| Name  | Age | City       |\n"
                "| ---   | --- | ---        |\n"
                "| Alice | 25  | New York   |",

                "| Name  | Age | City       |\n"
                "| ---   | --- | ---        |\n"
                "| Bob   | 30  | San Francisco |"
            ]
            ```

        Notes:
            - The first row of the sheet is treated as the table header.
            - Each cell is converted into a string; empty cells are replaced with an empty string.
            - The function ensures columns are ordered correctly in each row.
            - The Markdown table is split into chunks based on `chunk_size`, with each chunk including
            the header row for consistency.

        """
        table_data = {}
        for row in range(sheet.nrows):
            for col in range(sheet.ncols):
                cell_content = sheet.cell_value(row, col)

                if row not in table_data:
                    table_data[row] = {}

                table_data[row][col] = cell_content

        markdown_lines = []
        num_columns = 0

        for row_index in sorted(table_data.keys()):
            row_data = table_data[row_index]
            row = [
                str(row_data.get(col_index, ""))
                for col_index in sorted(row_data.keys())
            ]
            if not markdown_lines:
                num_columns = len(row)
                header = "| " + " | ".join(row) + " |"
                separator = "| " + " | ".join(["---"] * num_columns) + " |"
                markdown_lines.append(header)
                markdown_lines.append(separator)
            else:
                markdown_lines.append("| " + " | ".join(row) + " |")

        # Split markdown_lines into chunks of chunk_size rows each, including the header
        chunks = []
        header = markdown_lines[:2]
        for i in range(2, len(markdown_lines), chunk_size):
            chunk = header + markdown_lines[i : i + chunk_size]
            chunks.append("\n".join(chunk))

        return chunks

    @staticmethod
    def create_markdown_table_chunks_from_csv(reader, chunk_size=10):
        """Converts a CSV reader object into Markdown-formatted table chunks.

        This function reads CSV data from a given `csv.reader` object, formats it as a Markdown table,
        and splits it into smaller chunks to facilitate structured data handling.

        Args:
            reader (csv.reader): An iterator over CSV rows, typically obtained from `csv.reader(StringIO(csv_data))`.
            chunk_size (int, optional): The number of data rows (excluding headers) in each Markdown chunk.
                                        Defaults to 10.

        Returns:
            List[str]: A list of Markdown-formatted table chunks, each containing up to `chunk_size` rows.

        Example:
            Suppose the CSV file contains:

            ```
            Name,Age,City
            Alice,25,New York
            Bob,30,San Francisco
            ```

            Calling `create_markdown_table_chunks_from_csv(reader, chunk_size=1)` returns:

            ```python
            [
                "| Name  | Age | City       |\n"
                "| ---   | --- | ---        |\n"
                "| Alice | 25  | New York   |",

                "| Name  | Age | City       |\n"
                "| ---   | --- | ---        |\n"
                "| Bob   | 30  | San Francisco |"
            ]
            ```

        Notes:
            - The first row of the CSV file is assumed to be the table header.
            - Each cell is converted into a string.
            - Empty or missing rows are handled gracefully.
            - The function ensures consistent formatting and column ordering.
            - The Markdown table is split into chunks based on `chunk_size`, with each chunk including
            the header row for consistency.

        """
        header = next(reader, None)
        if not header:
            return []

        markdown_lines = []
        header_line = "| " + " | ".join(header) + " |"
        separator_line = "| " + " | ".join(["---"] * len(header)) + " |"
        markdown_lines.append(header_line)
        markdown_lines.append(separator_line)

        for row in reader:
            markdown_lines.append("| " + " | ".join(row) + " |")

        # Split markdown_lines into chunks of chunk_size rows each, including the header
        chunks = []
        header = markdown_lines[:2]
        for i in range(2, len(markdown_lines), chunk_size):
            chunk = header + markdown_lines[i : i + chunk_size]
            chunks.append("\n".join(chunk))

        return chunks

    @staticmethod
    def convert_docx_text_to_pdf(input_file: bytes) -> bytes:
        """Converts a DOCX file (in bytes) into a formatted PDF.

        This function reads a DOCX file, extracts paragraphs and tables, and then generates a PDF
        with structured text and table formatting.

        Args:
            input_file (bytes): The binary content of a DOCX file.

        Returns:
            bytes: The binary content of the generated PDF.

        Process:
            1. Extracts text paragraphs from the DOCX file.
            2. Extracts table data and applies formatting.
            3. Converts the extracted content into a structured PDF using ReportLab.
            4. Returns the PDF as a byte stream.

        Notes:
            - The function applies styles to paragraphs and tables to enhance readability.
            - Tables are wrapped in ReportLab `Paragraph` objects to maintain text formatting.
            - The table header row is styled differently for better clarity.
            - Column widths are dynamically calculated based on the number of columns.

        Example Usage:
            ```python
            with open("example.docx", "rb") as f:
                docx_bytes = f.read()

            pdf_bytes = convert_docx_text_to_pdf(docx_bytes)

            with open("output.pdf", "wb") as f:
                f.write(pdf_bytes)
            ```

        """
        document = Document(BytesIO(input_file))
        paras = tuple(paragraph.text for paragraph in document.paragraphs)
        tables = []
        for table in document.tables:
            table_data = []
            for row in table.rows:
                # Initialize an empty list for each row
                row_data = []
                # Iterate through the cells in the row
                for cell in row.cells:
                    # Append the cell text to the row_data list
                    row_data.append(cell.text)
                # Append the row_data list to the table_data list
                table_data.append(row_data)
            tables.append(table_data)

        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter)
        width, _ = letter

        styles = getSampleStyleSheet()
        style = styles["Normal"]

        flowables = []

        for para in paras:
            paragraph = Paragraph(para, style)
            flowables.append(paragraph)
            flowables.append(Spacer(1, 12))  # Add space between paragraphs

        table_style = TableStyle(
            [
                (
                    "BACKGROUND",
                    (0, 0),
                    (-1, 0),
                    colors.grey,
                ),  # Header background color
                (
                    "TEXTCOLOR",
                    (0, 0),
                    (-1, 0),
                    colors.whitesmoke,
                ),  # Header text color
                ("ALIGN", (0, 0), (-1, -1), "LEFT"),  # Center align all cells
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),  # Header font
                ("BOTTOMPADDING", (0, 0), (-1, 0), 12),  # Header padding
                (
                    "BACKGROUND",
                    (0, 1),
                    (-1, -1),
                    colors.beige,
                ),  # Body background color
                ("GRID", (0, 0), (-1, -1), 1, colors.black),  # Grid lines
            ]
        )
        # wrapping table cells:
        for tbl in tables:
            for row in tbl:
                for index, cell in enumerate(row):
                    row[index] = Paragraph(cell, style)

        for tbl in tables:
            # calculating column width
            col_num = len(tbl[0])
            col_width = width / col_num
            table = Table(tbl, colWidths=[col_width] * col_num)
            table.setStyle(table_style)
            flowables.append(table)

        # Build the PDF
        doc.build(flowables)
        return buffer.getvalue()

    @staticmethod
    async def data_enrichment_for_image(
        data, image_type, open_ai_client: AzureOpenAiApi, deployment_name: str
    ) -> str | None:

        try:
            image_prompt = "Describe the image as an alternative text. If the image contains text, your description should be in the language of that text."
            messages = [
                {
                    "role": "system",
                    "content": [{"type": "text", "text": image_prompt}],
                },
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/{image_type};base64,{convert_file_to_base64(data)}"
                            },
                        }
                    ],
                },
            ]
            data_enrichment = await open_ai_client.async_get_open_ai_response(
                model=deployment_name,
                messages=messages,
                logger=logger,
                choke_on_content_filter=False,
            )

            return data_enrichment
        except Exception as e:
            logger.error(
                "Error occurred during data enrichment",
                exc_info=e,
            )
            raise e


__all__ = ["DocumentPartitioner"]
