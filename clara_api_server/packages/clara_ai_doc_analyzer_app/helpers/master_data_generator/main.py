import json
import logging
from os import environ as env
from os.path import abspath, dirname, join
from sys import argv

import openpyxl

logging.basicConfig(
    level=env.get("LOG_LEVEL", "INFO"),
    format="%(asctime)s | %(filename)s::%(funcName)s::%(lineno)d | %(message)s",
)

DOCUMENT_TYPES_SHEET_NAME = "Document Types"
RDES_SHEET_NAME = "RDEs"

DOCUMENT_TYPE_HEADER = "Document Type"
DESCRIPTION_HEADER = "Description"
ACU_MODEL_ID_HEADER = "ACU Model Id"
RDE_NAME_HEADER = "RDE Name"
RDE_KEY_HEADER = "RDE Key"
RDE_DESCRIPTION_HEADER = "RDE Description"
ORDER_HEADER = "Order"
TRANSLATION_KEYS_HEADER = "Translation Keys"

MODEL_API_VERSION = "2024-12-01-preview"


doc_type_field_cell_addr: dict[str, tuple[int, int]] = {
    DOCUMENT_TYPE_HEADER: None,
    DESCRIPTION_HEADER: None,
    ACU_MODEL_ID_HEADER: None,
    TRANSLATION_KEYS_HEADER: None,
}

rde_field_cell_addr: dict[str, tuple[int, int]] = {
    DOCUMENT_TYPE_HEADER: None,
    RDE_NAME_HEADER: None,
    RDE_KEY_HEADER: None,
    RDE_DESCRIPTION_HEADER: None,
    ORDER_HEADER: None,
}


def generate_master_json(xl_path: str):
    workbook = openpyxl.load_workbook(xl_path)
    doc_types_sheet = workbook[DOCUMENT_TYPES_SHEET_NAME]
    header_found = False

    logging.info(
        "Fetching column headers addresses from Document Types sheet..."
    )
    for row_num, row in enumerate(
        doc_types_sheet.iter_rows(
            min_row=1,
            max_row=doc_types_sheet.max_row,
            min_col=1,
            max_col=doc_types_sheet.max_column,
        ),
        start=1,
    ):
        for col_num, cell in enumerate(row, start=1):
            if str(cell.value) in doc_type_field_cell_addr:
                doc_type_field_cell_addr[str(cell.value)] = (
                    row_num,
                    col_num,
                )
        if all(v for _, v in doc_type_field_cell_addr.items()):
            header_found = True
            break

    if not header_found:
        raise ValueError(
            f"Expected column headers {str([k for k, v in doc_type_field_cell_addr.items() if not v])} not present in Document Type sheet."
        )

    doc_type_rde_choices = []
    doc_type_id = 1

    logging.info("Fetching Document Type values...")
    for row_num in range(
        doc_type_field_cell_addr[DOCUMENT_TYPE_HEADER][0] + 1,
        doc_types_sheet.max_row + 1,
    ):
        doc_type_rde_choices.append(
            {
                "id": doc_type_id,
                "name": str(
                    doc_types_sheet.cell(
                        row_num,
                        doc_type_field_cell_addr[DOCUMENT_TYPE_HEADER][1],
                    ).value
                    or ""
                ),
                "key": str(
                    doc_types_sheet.cell(
                        row_num,
                        doc_type_field_cell_addr[TRANSLATION_KEYS_HEADER][1],
                    ).value
                    or ""
                ),
                "description": str(
                    doc_types_sheet.cell(
                        row_num,
                        doc_type_field_cell_addr[DESCRIPTION_HEADER][1],
                    ).value
                    or ""
                ),
                "model_id": str(
                    doc_types_sheet.cell(
                        row_num,
                        doc_type_field_cell_addr[ACU_MODEL_ID_HEADER][1],
                    ).value
                    or ""
                ),
                "model_version": (
                    MODEL_API_VERSION
                    if doc_types_sheet.cell(
                        row_num,
                        doc_type_field_cell_addr[ACU_MODEL_ID_HEADER][1],
                    ).value
                    else ""
                ),
                "rde_choices": [],
            }
        )
        doc_type_id += 1

    rdes_sheet = workbook[RDES_SHEET_NAME]
    header_found = False

    logging.info("Fetching column headers addresses from RDEs sheet...")
    for row_num, row in enumerate(
        rdes_sheet.iter_rows(
            min_row=1,
            max_row=rdes_sheet.max_row,
            min_col=1,
            max_col=rdes_sheet.max_column,
        ),
        start=1,
    ):
        for col_num, cell in enumerate(row, start=1):
            if cell.value in rde_field_cell_addr:
                rde_field_cell_addr[str(cell.value)] = (
                    row_num,
                    col_num,
                )
        if all(v for _, v in rde_field_cell_addr.items()):
            header_found = True
            break
    if not header_found:
        raise ValueError("Expected column headers not present in RDEs sheet.")
    logging.info("Fetching RDE details from RDEs sheet...")
    rde_id = 1
    for row_num in range(
        rde_field_cell_addr[DOCUMENT_TYPE_HEADER][0] + 1,
        rdes_sheet.max_row + 1,
    ):
        doc_type = next(
            (
                d
                for d in doc_type_rde_choices
                if d["name"]
                == str(
                    rdes_sheet.cell(
                        row_num, rde_field_cell_addr[DOCUMENT_TYPE_HEADER][1]
                    ).value
                    or ""
                )
            ),
            None,
        )
        if not doc_type:
            raise ValueError(
                f"Document type '{rdes_sheet.cell(row_num, rde_field_cell_addr[DOCUMENT_TYPE_HEADER][1]).value}' not found in Document Types sheet."
            )
        doc_type["rde_choices"].append(
            {
                "id": rde_id,
                "name": str(
                    rdes_sheet.cell(
                        row_num, rde_field_cell_addr[RDE_NAME_HEADER][1]
                    ).value
                    or ""
                ),
                "description": str(
                    rdes_sheet.cell(
                        row_num, rde_field_cell_addr[RDE_DESCRIPTION_HEADER][1]
                    ).value
                    or ""
                ),
                "extraction_key": str(
                    rdes_sheet.cell(
                        row_num, rde_field_cell_addr[RDE_KEY_HEADER][1]
                    ).value
                    or ""
                ),
            }
        )
        rde_id += 1

    json_file_name = "master-data.json"
    logging.info(f"Dumping to json file '{json_file_name}'...")
    file_path = join(dirname(abspath(__file__)), json_file_name)
    json_str = json.dumps(doc_type_rde_choices, indent=4)
    json_str = (
        json_str.replace("_x000D_", "")
        .replace(r"\u2019", "’")
        .replace(r"\u2018", "‘")
        .replace(r"\u2014", "—")
        .replace(r"\u2013", "–")
        .replace(r"\u201c", '“')
        .replace(r"\u201d", '”')
    )
    with open(file_path, "w", encoding="utf-8") as file:
        file.write(json_str)


if __name__ == "__main__":
    generate_master_json(argv[1])
