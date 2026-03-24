from io import BytesIO
import os
from datetime import datetime
import openpyxl
from openpyxl.styles import Alignment, Font
from logging import Logger, LoggerAdapter

import openpyxl.worksheet 
from doc_analyzer_apis.constants import app_constants
from datetime import datetime, timezone, timedelta
from azure.storage.blob.aio import (
    BlobServiceClient as AsyncBlobServiceClient,
    ContainerClient as AsyncContainerClient
)
from doc_analyzer_apis.configs.env_config import (
      MASTER_DATA_BLOB_ENDPOINT,
      MASTER_DATA_CONTAINER
)
import io
from copy import copy
from clara_ai.azure.blob_storage import AsyncAzureContainerManager
from time import perf_counter
from doc_analyzer_apis.utilities.logging_wrapper import get_doc_analyzer_logger

class WorkPaperService:
    def __init__(self, logger: Logger | LoggerAdapter | None = None):
        if not logger:
            self._logger = get_doc_analyzer_logger()
        else:
            self._logger = logger
        

    async def get_workbook(self) -> openpyxl.Workbook:
        wb_target = await self.load_workbook_from_template()
        return wb_target

    async def load_workbook_from_template(self) -> openpyxl.Workbook:
        if "workpaper_template_stream" in app_constants.CACHE:
            self._logger.info("Returning cached workpaper template.")
            template_stream = app_constants.CACHE["workpaper_template_stream"]
        else:
            """Load the workbook template from a blob."""
            template_stream = await self.workpaper_template_stream_from_blob()
            app_constants.CACHE["workpaper_template_stream"] = template_stream
        return openpyxl.load_workbook(template_stream)

    async def workpaper_template_stream_from_blob(self) -> BytesIO:
        stream = io.BytesIO()
        container_manager = AsyncAzureContainerManager(
            account_url=MASTER_DATA_BLOB_ENDPOINT
        )
        t1 = perf_counter()
        file = await container_manager.read_blob(
            MASTER_DATA_CONTAINER, app_constants.DOCPILOT_WORKPAPER_TEMPLATE_FILE
        )
        self._logger.info(
            f"Time taken to download master list from blob: {perf_counter() - t1}s"
        )
        stream= io.BytesIO(file)
        return stream

    def get_workbook_sheet(self,wb_target:openpyxl.Workbook, doc_type:str):
        sheet_to_copy = wb_target.active
        new_sheet = wb_target.copy_worksheet(sheet_to_copy)
            # Remove any "/" characters from doc_type before assigning the title
        # cleaned_doc_type = doc_type.replace('/', '')
        new_sheet.title = doc_type #cleaned_doc_type
        for data_validation in sheet_to_copy.data_validations.dataValidation:
            new_sheet.add_data_validation(data_validation)

        return new_sheet
    def fill_static_data(self,sheet: openpyxl.worksheet.worksheet.Worksheet, doc_type: str, user_name: str) -> None:
        """Fill in the static data fields."""
        sheet['B6'] = user_name
        sheet['B8'] = doc_type
        sheet['E6'] = datetime.now().date()
        cell = sheet['B11']
        cell.value = 'Document-Level Data Element Extracts'
        cell.font = Font(bold=True, size=14)

    def fill_document_level_datatable(self,
            sheet: openpyxl.worksheet.worksheet.Worksheet,
            extracted_data: dict, file_names: list
        ) -> int:        
        row_num = 13
        col_num = 2

        # Write header: "File" in col 2, then each file name across columns
        sheet.cell(row=row_num, column=col_num, value="File")
        col_num += 1
        for file in file_names:
            file_cell = sheet.cell(row=row_num, column=col_num, value=file)
            file_cell.font = Font(bold=True, size=14)
            file_cell.alignment = Alignment(horizontal='center', vertical='center')
            col_num += 1

        # Move down one row to start filling data
        row_num += 1
        
        # For each key in extracted_data (like "Invoice Number", "Invoice Date", etc.)
        for key, values in extracted_data.items():
            # Write the element name in column 2 of the current row
            sheet.cell(row=row_num, column=2, value=key)

            # Build a dict so we can easily look up elm_val by doc_name
            # e.g. {'invoice1.pdf': '123', 'invoice2.pdf': '456'}
            doc_val_map = { item["doc_name"]: item["elm_val"] for item in values }

            # Now fill across the row in the order of file_names
            col_num = 3  # start filling from the next column after the "key"
            for file in file_names:
                elm_val = doc_val_map.get(file, "")  # blank if file not found
                sheet.cell(row=row_num, column=col_num, value=elm_val)
                col_num += 1

            # Move to the next row for the next key
            row_num += 1

        # Optional extra spacing after table
        row_num += 1

        return row_num

    def fill_table_level_data_rows( self,       
            sheet: openpyxl.worksheet.worksheet.Worksheet,
            formatted_table_rde: dict,
            start_row: int
        ) -> int:       
        row = start_row
        column_widths = {}

        # Each key is the table name, e.g. "InvoiceTable"
        for table_name, items in formatted_table_rde.items():
            # 1) Force "File Name" to be the first column
            headers = list(items["cols"])  # copy to avoid mutating original
            if "File Name" in headers:
                headers.remove("File Name")
            headers.insert(0, "File Name")

            # 2) Write the column headers
            row = self.fill_table_level_data_headers(sheet, row, table_name, headers)

            # 3) Sort rows by doc_id (to group them by doc_id)
            #    This assumes row["doc_id"] = {"value": some_id}
            data_rows = items["rows"]
            if data_rows and "doc_id" in data_rows[0]:
                data_rows = sorted(data_rows, key=lambda r: r["doc_id"]["value"])

            # 4) Write the actual table rows
            column_widths = self.write_table_data(
                sheet,
                row,
                data_rows,
                headers,
                table_name,
                column_widths
            )

            # 5) Advance the row pointer by the number of rows we wrote
            row += len(data_rows)

            # 6) Add a blank line for separation
            row += 1

        # Finally, adjust column widths once we’ve written everything
        self.adjust_column_widths(sheet, column_widths)
        return row

    def write_table_data(self,sheet: openpyxl.worksheet.worksheet.Worksheet, row: int, items: dict, headers: list, table_name, column_widths: dict) -> dict:
        """Write each item's data into the sheet and return updated column widths."""
        for row_data in items:
            # sheet.cell(row=row, column=2, value=table_name)
            for col_num, header in enumerate(headers, start=3):
                value_json = row_data.get(header, '')
                value = value_json["value"] if value_json and 'value' in value_json else ""
                cell = sheet.cell(row=row, column=col_num, value=value)
                column_widths[col_num] = max(column_widths.get(col_num, 0), len(str(value)))
            column_widths[2] = max(column_widths.get(2, 0), len(table_name))
            row += 1
                
        return column_widths
                    
    
    def adjust_column_widths( self,sheet: openpyxl.worksheet.worksheet.Worksheet, column_widths: dict) -> None:
        """Adjust column widths based on the tracked widths."""
        for col_num, width in column_widths.items():
            col_letter = sheet.cell(row=1, column=col_num).column_letter
            sheet.column_dimensions[col_letter].width = width + 6  # Adding some extra space

    def fill_table_level_data_headers( self,       
            sheet: openpyxl.worksheet.worksheet.Worksheet,
            row: int,
            table_name: str,
            headers: list
        ) -> int:
        """
        Writes a header row for the given table's columns at the given row.
        Returns the row index AFTER writing the headers.
        """
        # Actually write the column headers
        row = self.write_table_header(sheet, row, table_name, headers)
        return row

    def write_table_header(self, sheet: openpyxl.worksheet.worksheet.Worksheet, row: int, table: str, headers: list) -> int:
        """Write the table header and return the next row after the header."""
        table_cell = sheet.cell(row=row, column=2, value=f"{table}")
        table_cell.font = Font(bold=True, size=14)

        # Write column headers
        header_row = headers
        for col_num, header in enumerate(header_row, start=3):
            cell = sheet.cell(row=row + 1, column=col_num, value=header)
            cell.font = Font(bold=True, size=12)
        return row + 2

    def fill_table_level_data(self,sheet: openpyxl.worksheet.worksheet.Worksheet, formatted_table_rde: dict, start_row: int) -> None:
        """Fill in table-level data starting from the given row."""
        row = start_row
        sheet[f"B{row}"] = "Table-Level Data Element Extracts"
        column_widths = {}

        for table, items in formatted_table_rde.items():
            headers = items["cols"]
            row = self.write_table_header(sheet, row, table, headers)
            data_rows=items["rows"]
            column_widths = self.write_table_data(sheet, row, data_rows, headers, table, column_widths)
            row += 1  # Add an empty row for separation

        self.adjust_column_widths(sheet, column_widths)

    def generate_workpaper_sheet(self,        
            sheet ,
            extracted_data,
            file_names,
            table_data,
            doc_type,
            user_name,            
        ) -> None:
        """
        Generates the Excel sheet content for a given doc_type.
        1) Writes static data (doc_type, user_name, etc.).
        2) Writes document-level RDE data.
        3) Writes table-level RDE data, with each table's own columns.
        """
        try:
            # 1. Fill in doc-level static data (title, user, etc.)
            self.fill_static_data(sheet, doc_type, user_name)

            # 2. Fill in document-level data
            next_row = self.fill_document_level_datatable(sheet, extracted_data, file_names)
            # `next_row` is now the row index after doc-level data

            # 3. Fill table-level RDE data if present
            if table_data:  # A list of {table_name: {"cols": [...], "rows": [...]}}
                # Optionally add a high-level label for all tables
                next_row += 2
                cell = sheet[f"B{next_row}"]
                cell.value = "Table-Level Data Element Extracts"
                cell.font = Font(bold=True, size=14)
                next_row += 2

                # For each table dict in the list
                for formatted_table_rde in table_data:
                    # e.g.:
                    # {
                    #   "InvoiceTable": {
                    #       "cols": [...],
                    #       "rows": [...]
                    #   }
                    # }
                    next_row =self.fill_table_level_data_rows(sheet, formatted_table_rde, next_row)

            return sheet

        except Exception as e:
            self._logger.error(f"Error while generating workpaper | {type(e)}: {str(e)}", exc_info=True)
            raise e

    def get_uploadable_data(self, run_guid, wb_target, file_name):
        wb_target.remove(wb_target.active)
        blob_name,output_stream = self.get_blob_content(run_guid, wb_target, file_name)
        return blob_name, output_stream

    def get_blob_content(self, run_id, wb_target: openpyxl.Workbook, file_name: str) :
        """Generate workbook as stream content."""
        file_name_without_ext = os.path.splitext(os.path.basename(file_name))[0]
        workpaper_name = f'workpaper-{file_name_without_ext}.xlsx'
        blob_name = f"workpaper/{run_id}/{workpaper_name}"
        
        # Create an in-memory buffer to hold the workbook
        output_stream = BytesIO()
        wb_target.save(output_stream)
        output_stream.seek(0)  # Reset the stream position to the beginning       

        return blob_name , output_stream