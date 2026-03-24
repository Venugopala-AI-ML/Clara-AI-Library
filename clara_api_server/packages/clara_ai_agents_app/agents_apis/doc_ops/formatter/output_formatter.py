import re


def convert_file_to_base64(file_obj):
    import base64

    # If it's a BytesIO object, extract the underlying bytes:
    if hasattr(file_obj, "getvalue"):
        file_bytes = file_obj.getvalue()
    else:
        file_bytes = file_obj

    # Encode the bytes to base64
    return base64.b64encode(file_bytes).decode("utf-8")


class OutputFormatter:
    def _normalize_coordinates(self, coordinates: list[dict | float]) -> tuple:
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


    def create_markdown_table(self, cells):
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

        # Sort the rows and columns and start creating the markdown table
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

    def format_output(
        self,
        analyze_result_dict,
        filename,
        char_threshold,
        open_ai_url,
        open_ai_key,
    ) -> list[dict]:
        paragraphs = analyze_result_dict.get("paragraphs", [])
        tables = analyze_result_dict.get("tables", [])
        sections = analyze_result_dict.get("sections", [])
        processed_paragraph_indices = set()
        processed_table_indices = set()
        processed_sections = set()

        formatted_output = []
        data_enrichment = ""

        # Functions to process paragraphs and tables
        def process_paragraph(index, headings):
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
            polygon = self._normalize_coordinates(bounding_region["polygon"])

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
                    {
                        "pagenumber": page_number,
                        "text": content,
                        "filename": filename,
                        "paragraph_coordinates": polygon,
                        "data_enrichment": data_enrichment,
                        "headings": headings.copy(),  # Copy the headings list
                        "content_role": role,
                    }
                )

        def process_table(index, headings):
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
            polygon = self._normalize_coordinates(bounding_region["polygon"])

            if content:
                formatted_output.append(
                    {
                        "pagenumber": page_number,
                        "text": content,
                        "filename": filename,
                        "paragraph_coordinates": polygon,
                        "data_enrichment": data_enrichment,
                        "headings": headings.copy(),
                        "content_role": "table",
                    }
                )

            return referenced_paragraphs


        # Simplified recursive function to process elements
        def process_elements(elements, headings, open_ai_url, open_ai_key):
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
                            process_elements(
                                sub_elements,
                                headings,
                                open_ai_url,
                                open_ai_key,
                            )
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
                    process_section(
                        section_index, headings, open_ai_url, open_ai_key
                    )
                    i += 1
                else:
                    # Handle unknown element types if necessary
                    i += 1

        def process_section(index, headings, open_ai_url, open_ai_key):
            if index in processed_sections:
                return
            processed_sections.add(index)
            section = sections[index]
            elements = section.get("elements", [])
            process_elements(elements, headings, open_ai_url, open_ai_key)

        # Start processing from the root section
        headings = []
        if sections:
            # for index in range(len(sections)):
            process_section(0, headings, open_ai_url, open_ai_key)

            # Process any remaining tables not yet processed
            for index in range(len(tables)):
                if index not in processed_table_indices:
                    process_table(index, headings)

            # Process any remaining paragraphs not yet processed
            # for index in range(len(paragraphs)):
            #     if index not in processed_paragraph_indices:
            #         process_paragraph(index, headings)

        else:
            # No sections, process paragraphs, tables, and figures directly
            if tables:
                all_referenced_paragraphs = []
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

        return formatted_output
