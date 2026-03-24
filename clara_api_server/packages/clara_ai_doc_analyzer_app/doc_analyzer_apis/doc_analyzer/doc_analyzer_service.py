import asyncio
from datetime import datetime
import json
import os
from itertools import zip_longest ,groupby
import io
from logging import Logger, LoggerAdapter
from operator import itemgetter
# from doc_analyzer_apis.utilities.profiler import profile
from time import perf_counter
from doc_analyzer_apis.utilities.workpaper_service import (
    WorkPaperService
)

from azure.ai.documentintelligence.models import AnalyzeResult
from doc_analyzer_apis.configs.env_config import (
    ACU_API_VERSION,
    ACU_ENDPOINT,
    ACU_POLLING_INTERVAL,
    ACU_POLLING_TIMEOUT,
    ASYNC_TASK_TIMEOUT,
    AZURE_OPENAI_VERSIONS,
    LLM_CALL_CHUNK_COUNT,
    LLM_CALL_CHUNK_PAGES,
    LLM_ENDPOINT,
    LLM_PROMPT_PARAMETERS,
)
from doc_analyzer_apis.doc_analyzer.doc_analyzer_models import (
    DocTypeElementsMasterData,
    DocTypeInputRdes,
    ExtractedRdeResponseDTO,
    FieldRde,
    RdeExtractionRequestDTO,
    StatusUpdateDTO,
    # NormalizedCoordinates,
    TableBodyCellDTO,
    TableHeaderCellDTO,
    TableRde,
    WorkpaperRequestDTO,
)
from doc_analyzer_apis.doc_analyzer.doc_analyzer_repo import (
    DocAnalyzerMasterRepo,
    DocAnalyzerRepo,
)
from doc_analyzer_apis.utilities.dataclass_utils import dataclass_to_dict
from doc_analyzer_apis.utilities.logging_wrapper import get_doc_analyzer_logger
from doc_analyzer_apis.utilities.utils import extract_json_string
from packages.clara_ai_sdk_azure.clara_ai.azure.document_intelligence import (
    convert_acu_bounds_to_syncfusion_bounds,
    convert_di_bounds_to_syncfusion_bounds,
    convert_di_result_to_html,
    Coordinates
)

from packages.clara_ai_sdk_api_utils.clara_ai.api_utils.custom_exceptions import InvalidRequestException
from packages.clara_ai_sdk_azure.clara_ai.azure.service_bus_status import AsyncServiceBusSender
from packages.clara_ai_sdk_openai.clara_ai.openai.openai_utils import AzureOpenAiApi

from doc_analyzer_apis.utilities.az_content_understanding import AsyncAzureContentUnderstandingClient
from ..azure.identity import DefaultAzureCredential


class DocAnalyzerService:

    def __init__(
        self,
        doc_analyzer_master_repo: DocAnalyzerMasterRepo,
        doc_analyzer_repo: DocAnalyzerRepo,
        workpaper_service: WorkPaperService,
        logger: Logger | LoggerAdapter | None = None,
    ):
        self._doc_repo = doc_analyzer_repo
        self._master_repo = doc_analyzer_master_repo
        
        if not logger:
            self._logger = get_doc_analyzer_logger()
        else:
            self._logger = logger
        self._workpaper_service = workpaper_service
        

    async def validate_request(
        self, rde_request: RdeExtractionRequestDTO
    ) -> str:
        paths = rde_request.blob_config.source_blob_path.split("/")
        output_filename = (
            f"{'/'.join(paths[0:-1])}{os.path.splitext(paths[-1])[0]}.json"
        )
        if (
            rde_request.send_status_update
            and not rde_request.service_bus_config
        ):
            raise InvalidRequestException(
                "Service Bus Config required to send status updates"
            )
        if not (
            rde_request.doc_type_input_rdes.selected_rdes
            and rde_request.doc_type_input_rdes.custom_rdes
        ):
            raise InvalidRequestException(
                "At least one of selected_rde or custom_rde is required"
            )
        if not rde_request.doc_type_input_rdes.selected_rdes:
            return output_filename
        master_data = (
            await self._master_repo.fetch_doc_type_elements_master_data()
        )
        for doc in master_data:
            if doc.id != rde_request.doc_type_input_rdes.doc_type_id:
                continue
            el_ids = [el.id for el in doc.elements]
            invalid_ids = [
                rde_id
                for rde_id in rde_request.doc_type_input_rdes.selected_rdes
                if rde_id not in (el_ids)
            ]
            if invalid_ids:
                raise InvalidRequestException(
                    f"Invalid selected RDE id(s): {invalid_ids}"
                )
            return output_filename
        raise InvalidRequestException(f"Invalid doc type id")

    # @profile
    async def extract_rde_llm(
        self, rde_request: RdeExtractionRequestDTO, output_filename: str
    ):
        if rde_request.send_status_update:
            sender = AsyncServiceBusSender(
                fully_qualified_namespace=rde_request.service_bus_config.fully_qualified_namespace,
                topic_name=rde_request.service_bus_config.topic_name,
            )
        status = StatusUpdateDTO(
            on_step=0,
            total_steps=6,
            data=rde_request.status_message_data,
        )
        try:
            # Step 1: Fetch required data from blob storage
            if rde_request.send_status_update:
                status.on_step = 1
                await sender.send_message(vars(status))

            (structured_doc, master_doc_rde_list, llm_prompt) = (
                await asyncio.gather(
                    self._doc_repo.fetch_structured_doc_content_from_blob(
                        rde_request.blob_config.source_blob_container,
                        rde_request.blob_config.source_blob_path,
                    ),
                    self._master_repo.fetch_doc_type_elements_master_data(),
                    self._master_repo.fetch_llm_prompt(),
                )
            )

            # Step 2: Perform data segregation
            if rde_request.send_status_update:
                status.on_step = 2
                await sender.send_message(vars(status))
            (document_type_dict, data_elements) = (
                self._get_selected_doc_type_and_elements(
                    master_doc_rde_list, rde_request.doc_type_input_rdes
                )
            )
            user_prompt_placeholder = f"Document Type Details: \n{json.dumps(document_type_dict)}\n\n Data Elements for Extraction: \n{json.dumps(data_elements)}\n\n Document Content: \n"

            # Step 3: Perform chunking
            if rde_request.send_status_update:
                status.on_step = 3
                await sender.send_message(vars(status))
            t1 = perf_counter()
            content_chunks = [
                html_pages
                for html_pages in convert_di_result_to_html(
                    structured_doc, LLM_CALL_CHUNK_PAGES
                )
            ]
            self._logger.info(
                f"Total time taken to prepare chunks {perf_counter() - t1}s"
            )
            self._logger.info(
                f"Total {len(content_chunks)} chunk(s) prepared."
            )

            # Step 4: Call LLM
            if rde_request.send_status_update:
                status.on_step = 4
                await sender.send_message(vars(status))
            openai_client = AzureOpenAiApi(
                url=(
                    rde_request.llm_config and rde_request.llm_config.endpoint
                )
                or LLM_ENDPOINT,
                api_versions=AZURE_OPENAI_VERSIONS,
            )
            llm_params = {
                **LLM_PROMPT_PARAMETERS,
                "model": (
                    rde_request.llm_config and rde_request.llm_config.model
                )
                or LLM_PROMPT_PARAMETERS["model"],
            }
            cors = [
                openai_client.async_get_open_ai_response(
                    messages=[
                        {"role": "system", "content": llm_prompt},
                        {
                            "role": "user",
                            "content": user_prompt_placeholder + chunk,
                        },
                    ],
                    logger=self._logger,
                    **llm_params,
                )
                for chunk in content_chunks
            ]
            responses = []

            self._logger.info(
                f"Calling llm in batches of {LLM_CALL_CHUNK_COUNT} chunks..."
            )
            t1 = perf_counter()
            for i in range(0, len(cors), LLM_CALL_CHUNK_COUNT):
                responses.extend(
                    await asyncio.wait_for(
                        asyncio.gather(
                            *cors[i : i + LLM_CALL_CHUNK_COUNT],
                            return_exceptions=True,
                        ),
                        ASYNC_TASK_TIMEOUT,
                    )
                )
            self._logger.info(
                f"Time taken to get llm response: {perf_counter() - t1}"
            )
            # Step 5: Mapping LLM output with input records for coordinates
            if rde_request.send_status_update:
                status.on_step += 1
                await sender.send_message(vars(status))
            result = self._map_extracted_rdes(
                responses,
                master_doc_rde_list,
                rde_request.doc_type_input_rdes,
                structured_doc,
            )
            json_str = json.dumps(dataclass_to_dict(result))

            # Step 6: Uploading output to blob storage
            if rde_request.send_status_update:
                status.on_step += 1
                status.is_completed = True
                await sender.send_message(vars(status))
            await self._doc_repo.upload_to_blob(
                rde_request.blob_config.output_blob_container,
                output_filename,
                json_str,
            )
        except Exception as e:
            error_message = (
                f"RDE extraction using LLM failed | {type(e)}: {str(e)}"
            )
            if rde_request.send_status_update:
                status.is_completed = True
                status.is_error = True
                status.error_message = error_message
                await sender.send_message(vars(status))
            self._logger.error(error_message, exc_info=True)

    def _map_extracted_rdes(
        self,
        llm_responses: list[str | BaseException],
        master_doc_rde_list: list[DocTypeElementsMasterData],
        doc_type_input_rdes: DocTypeInputRdes,
        structured_doc: AnalyzeResult,
    ) -> ExtractedRdeResponseDTO:
        field_rdes: list[FieldRde] = []
        table_rdes: list[TableRde] = []
        for res in llm_responses:
            if isinstance(res, BaseException):
                self._logger.error(
                    f"LLM call failed | Response: {res}", exc_info=True
                )
                continue
            json_str = extract_json_string(res)
            if not json_str:
                self._logger.error(
                    f"Not a valid json response from LLM | Response: {res}"
                )
                continue
            res_dict = json.loads(json_str)
            if isinstance(res_dict.get("para_fields"), dict):
                for k, v in res_dict["para_fields"].items():
                    field_id = self._find_element_id_by_name(
                        k, master_doc_rde_list, doc_type_input_rdes
                    )
                    if field_id is None:
                        continue

                    # # Skip for duplicate field level value
                    fr = next((fr for fr in field_rdes if fr.id == field_id), None)
                    if fr and fr.value:
                        continue
                    if isinstance(v, dict) and v.get("id") and v.get("value"):
                        coords = self._get_paragraph_element_coordinates(
                            v.get("id"), v.get("value"), structured_doc
                        )
                        if fr:
                            fr.value = v.get("value", "")
                            fr.coords = coords
                            fr.confidence = v.get("cf")
                        else:
                            field_rdes.append(
                                FieldRde(
                                    field_id,
                                    k,
                                    v.get("value", ""),
                                    coords,
                                    v.get("cf"),
                                )
                            )
                    else:
                        # # Value can be given as "N/A" but in existing docpilot application
                        # # it is giving as empty string.
                        field_rdes.append(
                            FieldRde(field_id, k, "", None, None)
                        )

            if isinstance(res_dict.get("tables"), list):
                for tbl in res_dict.get("tables"):
                    tbl_id = tbl.get("table_id")
                    tbl_cols: list[TableHeaderCellDTO] = []
                    tbl_row_values: list[list[TableBodyCellDTO]] = []
                    valid_table_field_values: list[list[dict]] = []
                    for k, v in tbl.get("fields", {}).items():
                        field_id = self._find_element_id_by_name(
                            k,
                            master_doc_rde_list,
                            doc_type_input_rdes,
                        )
                        if field_id is None:
                            continue
                        if not isinstance(v, list):
                            continue
                        tbl_cols.append(TableHeaderCellDTO(field_id, k))
                        valid_table_field_values.append(v)
                    for row_cells in zip_longest(
                        *valid_table_field_values, fillvalue=None
                    ):
                        tbl_row_values.append([])
                        for row_cell in row_cells:
                            if row_cell is None:
                                tbl_row_values[-1].append(
                                    TableBodyCellDTO("", None)
                                )
                            else:
                                row_index = None
                                try:
                                    row_index = int(row_cell.get("row"))
                                    col_index = int(row_cell.get("col"))
                                except Exception as e:
                                    self._logger.info(
                                        f"Invalid cell id: {row_cell} | {type(e)}: {str(e)}",
                                        exc_info=True,
                                    )
                                # # Note: row_index and col_index is just to get coordinates.
                                # # Not matching the row_index during cell matching because in many tables
                                # # rows are split into multiple rows e.g. credit amount for s.no. 1 will be present
                                # # in row 1 but balance will be present in row 2 for same s.no.
                                # if row_index != i:
                                #     tbl_row_values[-1].append(TableBodyCellDTO("", None))
                                coords = (
                                    self._get_table_cell_coordinates(
                                        tbl_id,
                                        (row_index, col_index),
                                        structured_doc,
                                    )
                                    if row_cell.get("value")
                                    else None
                                )
                                tbl_row_values[-1].append(
                                    TableBodyCellDTO(
                                        value=row_cell.get("value"),
                                        coords=coords,
                                        confidence=row_cell.get("cf"),
                                    )
                                )

                    table_rdes.append(
                        TableRde(
                            f"Table-{tbl_id}",
                            tbl_cols,
                            tbl_row_values,
                        )
                    )
        return ExtractedRdeResponseDTO(field_rdes, table_rdes)

    def _get_min_row_index(
        self, field_values: list[list[dict[str, str]]]
    ) -> int:
        try:
            return min(
                tuple(
                    int(v.get("row"))
                    for values in field_values
                    for v in values
                )
            )
        except Exception as e:
            self._logger.error(
                f"Invalid cell id, field values: {field_values} | {type(e)}: {str(e)}",
                exc_info=True,
            )
        return 0

    def _get_paragraph_element_coordinates(
        self,
        element_locator: str,
        element_value: str,
        analyzed_result: AnalyzeResult,
    ) -> Coordinates | None:
        para_index = None
        table_index = None
        if element_locator.startswith("p"):
            try:
                para_index = int(element_locator[1:])
            except ValueError as e:
                self._logger.error(
                    f"Invalid paragraph locator: '{element_locator}'"
                )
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
                self._logger.error(
                    f"Invalid table cell locator: '{element_locator}'"
                )
                return
        else:
            self._logger.error(
                f"Invalid paragraph locator '{element_locator}'"
            )
            return
        if para_index is not None:
            required_para = analyzed_result.paragraphs[para_index]
            if not (required_para and required_para.bounding_regions):
                self._logger.error(f"Paragraph at index {para_index} is empty")
                return
            y1 = min(required_para.bounding_regions[0].polygon[1::2])
            y2 = max(required_para.bounding_regions[-1].polygon[1::2])
            element_value = element_value.lower()
            is_single_word = False if ' ' in element_value else True
            page_num = required_para.bounding_regions[0].page_number
            x1y1, x4y4 = None, None
            x2y2, x3y3 = None, None
            for p in analyzed_result.pages:
                if p.page_number != page_num:
                    continue
                for w in p.words:
                    ys = w.polygon[1::2]
                    if min(ys) >= y1 and max(ys) <= y2:
                        if element_value.startswith(w.content.lower()):
                            x1y1, x4y4 = w.polygon[:2], w.polygon[-2:]
                            if is_single_word:
                                x2y2, x3y3 = w.polygon[2:4], w.polygon[4:6]
                        elif x1y1 and element_value.endswith(w.content.lower()):
                            x2y2, x3y3 = w.polygon[2:4], w.polygon[4:6]

                        if x3y3 and x2y2 and x1y1 and x4y4:
                            return convert_di_bounds_to_syncfusion_bounds(
                                page_num,
                                [*x1y1, *x2y2, *x3y3, *x4y4],
                            )
                            
        else:
            for cell in analyzed_result.tables[table_index].cells:
                if cell.row_index == row_index and cell.column_index == col_index:
                    return convert_di_bounds_to_syncfusion_bounds(
                                cell.bounding_regions[0].page_number,
                                cell.bounding_regions[0].polygon,
                            )
                    

    def _get_table_cell_coordinates(
        self,
        table_locator: str,
        cell_locator: tuple[int, int],
        analyzed_result: AnalyzeResult,
    ) -> Coordinates | None:
        if not table_locator.startswith("t"):
            self._logger.error(f"Invalid table locator: '{table_locator}'")
        try:
            tbl_index = int(table_locator[1:])
        except ValueError as e:
            self._logger.error(f"Invalid table locator: '{table_locator}'")
            return
        try:
            row_index, col_index = cell_locator
        except ValueError as e:
            self._logger.error(f"Invalid cell locator: '{cell_locator}'")
            return
        table = analyzed_result.tables[tbl_index]
        if not (table and table.bounding_regions):
            self._logger.error(f"Table at index {tbl_index} is empty")
            return
        for cell in table.cells:
            if cell.row_index != row_index or cell.column_index != col_index:
                continue
            upper_bound = cell.bounding_regions[0].polygon[:4]
            lower_bound = cell.bounding_regions[-1].polygon[4:]
            return convert_di_bounds_to_syncfusion_bounds(
                table.bounding_regions[0].page_number,
                [*upper_bound, *lower_bound],
            )

    # def _get_paras_and_tables_in_pages(
    #     self, structured_doc: AnalyzeResult
    # ) -> list[PageParasTables]:
    #     self._logger.info("Grouping paragraphs and tables per page...")
    #     page_paras_tables: list[PageParasTables] = []
    #     for page in structured_doc.pages:
    #         page_paras = [
    #             para
    #             for para in structured_doc.paragraphs
    #             if para.bounding_regions
    #             and para.bounding_regions[0].page_number == page.page_number
    #         ]
    #         page_tables = [
    #             tbl
    #             for tbl in structured_doc.tables
    #             if tbl.bounding_regions
    #             and tbl.bounding_regions[0].page_number == page.page_number
    #         ]
    #         page_paras_tables.append(
    #             PageParasTables(page.page_number, page_paras, page_tables)
    #         )
    #     return page_paras_tables

    # def _chunk_para_tables(
    #     self,
    #     page_paras_tables: list[PageParasTables],
    #     constant_token_count: int,
    #     llm_model: str = "GPT-4o",
    # ) -> list[list[str]]:
    #     self._logger.info(
    #         "Chunking the document content based on model max token..."
    #     )
    #     token_ctr = token_counters[llm_model]
    #     para_table_chunks: list[list[str]] = []
    #     prompt_chunk: list[str] = []
    #     chunk_token_count = 0
    #     for page in page_paras_tables:

    #         paragraph_data = {
    #             f"{page.page_number}.{i}": p.content
    #             for i, p in enumerate(page.paragraphs)
    #         }
    #         table_data = {
    #             f"{page.page_number}.{i}": {
    #                 "row_count": t.row_count,
    #                 "col_count": t.column_count,
    #                 "cells": [
    #                     {
    #                         "kind": cell.kind,
    #                         "row_index": cell.row_index,
    #                         "col_index": cell.column_index,
    #                     }
    #                     for cell in t.cells
    #                 ],
    #             }
    #             for i, t in enumerate(page.tables)
    #         }
    #         page_data: str = json.dumps(
    #             {"paragraph_data": paragraph_data, "table_data": table_data}
    #         )
    #         page_token_count: int = token_ctr.count_tokens(page_data)
    #         if (
    #             chunk_token_count + page_token_count + constant_token_count
    #         ) > LLM_INPUT_TOKEN_LIMIT:
    #             para_table_chunks.append(prompt_chunk)
    #             prompt_chunk = []
    #             chunk_token_count = 0
    #         prompt_chunk.append(page_data)
    #         chunk_token_count += page_token_count
    #     if prompt_chunk:
    #         para_table_chunks.append(prompt_chunk)
    #     return para_table_chunks

    def _get_selected_doc_type_and_elements(
        self,
        master_data_list: list[DocTypeElementsMasterData],
        doc_type_input_rdes: DocTypeInputRdes,
    ) -> tuple[dict[str, str], list[dict[str, str]]]:
        document_type_dict: dict[str, str] = None
        doc_data = None
        for doc in master_data_list:
            if doc.id == doc_type_input_rdes.doc_type_id:
                document_type_dict = {
                    "document_type": doc.name,
                    "document_type_description": doc.description,
                }
                doc_data = doc
                break
        if doc_data is None:
            raise InvalidRequestException("Invalid document type provided")
        els = [
            {"name": el.name, "description": el.description}
            for el in doc_data.elements
            if doc_type_input_rdes.selected_rdes
            and el.id in (doc_type_input_rdes.selected_rdes)
        ]
        if doc_type_input_rdes.custom_rdes:
            els.extend([vars(c) for c in doc_type_input_rdes.custom_rdes])
        return (document_type_dict, els)

    def _find_element_id_by_name(
        self,
        element_name: str,
        master_data_list: list[DocTypeElementsMasterData],
        doc_type_input_rdes: DocTypeInputRdes,
    ) -> int | None:
        """
        Returns id of element(case insensitive).
        Returns 0 if element is Custom RDE.
        Returns None if element not found in `doc_type_input_rdes`.
        """
        element_name = element_name.strip().lower()
        for doctype in master_data_list:
            if not doctype.id == doc_type_input_rdes.doc_type_id:
                continue
            if doc_type_input_rdes.selected_rdes:
                filtered_elements = [
                    e
                    for e in doctype.elements
                    if e.id in doc_type_input_rdes.selected_rdes
                ]
                for el in filtered_elements:
                    if el.name.lower() == element_name:
                        return el.id
            if doc_type_input_rdes.custom_rdes:
                for el in doc_type_input_rdes.custom_rdes:
                    if el.name.strip().lower() == element_name:
                        return 0

    def group_by(self, data, key_func):
        result = {}
        for item in data:
            key = key_func(item)
            if key not in result:
                result[key] = []
            result[key].append(item)
        return result
    
    def get_name_by_id(self,doc_list: list[DocTypeElementsMasterData], search_id: int) -> str:
        return next((doc.name for doc in doc_list if doc.id == search_id), "ID not found")

    async def generate_workpaper(self, payload : WorkpaperRequestDTO, output_filename : str, rest_id:str) -> None:
        try:
            # Step 1: Fetch annoted json from blob storage
            # Step 2: Fetch template from blob storage
            (annoted_content, workpaper_template, master_doctype_rde_list) = (
                await asyncio.gather(
                    self._doc_repo.fetch_updated_rdes(
                        payload.blob_config.source_blob_container,
                        payload.blob_config.source_blob_path,
                    ),
                    self._doc_repo.fetch_workpaper_template(),
                    self._master_repo.fetch_doc_type_elements_master_data()
                )
            )
            # Step 3: Group RDEs by doc_type
            annoted_content.doctype_rde_list.sort(key=lambda x: x.doc_type_id)
            # Groupby requires sorted input
            grouped_by_doctype = groupby(annoted_content.doctype_rde_list, key=lambda x: x.doc_type_id)
            # Convert to a dictionary for easy display
            grp_by_doctype_rdes = {key: list(group) for key, group in grouped_by_doctype}
            
            # Step 4: Process each doc_type
            for doc_type_id, group in grp_by_doctype_rdes.items():
                # print(f"Group for doc_type_id {doc_type_id}:")
                # for doc in group:
                #     print(f"  {doc.doc_name}")
                doc_type_name = self.get_name_by_id(master_doctype_rde_list, doc_type_id) 
                extracted_document_rde = []
                file_names = set()
                table_rdes = []
                # Step 5: Process each doc in the group
                for doc in group:
                    file_names.add(doc.doc_name)
                    for doc_item in doc.rdes.doc_rdes:
                        extracted_document_rde.append(
                            {
                                "doc_name": doc.doc_name,
                                "elm_name": doc_item.name,
                                "elm_val": doc_item.value,
                            }
                        )

                    for table_item in doc.rdes.table_rdes:
                        cols = set()
                        
                        for col in table_item.cols:
                            cols.add(col.name)
                        cols.add("File Name")
                        cols = list(cols)

                        rows = []
                        

                        for row in table_item.rows:
                            row_object = {}
                            for col_index, cell in enumerate(row):
                                
                                # coords = (
                                #     json.loads(cell.coords)
                                #     if cell.coords
                                #     else None
                                # )
                                row_object[table_item.cols[col_index].name] = {                                    
                                    "value": cell.value,
                                    "coords": cell.coords,
                                    "file_name": doc.doc_name,
                                }
                            row_object["File Name"] = {
                                "value": doc.doc_name,
                                "coords": None,
                            }
                            rows.append(row_object)
                            file_names.add(doc.doc_name)
                                               
                        
                        table_rdes.append(
                            {
                                table_item.table_name: {
                                    "cols": cols,
                                    "rows": rows,
                                }
                            }
                        )
                grp_by_elm_name = self.group_by(extracted_document_rde, lambda x: x["elm_name"])
                # extracted_document_rde.sort(key=lambda x: x.elm_name)
                # grp_by_elm_name = {key: list(group) for key, group in groupby(extracted_document_rde, key=lambda x: x.elm_name)}

                file_names_list = list(file_names)
                # Retrieve or create the target sheet for this doc type
                target_sheet =self._workpaper_service.get_workbook_sheet(workpaper_template, doc_type_name)

                self._workpaper_service.generate_workpaper_sheet(target_sheet, grp_by_elm_name, file_names_list, table_rdes, 
                                                  doc_type_name, annoted_content.author)

            blob_name = await self._doc_repo.save_workbook(
                rest_id,
                workpaper_template,
                output_filename,
                payload.blob_config.endpoint,
                payload.blob_config.output_blob_container,
            )
            return blob_name
        except Exception as e:
            error_message = f"Generate Workpaper failed | {type(e)}: {str(e)}"            
            self._logger.error(error_message, exc_info=True)
            raise ("Generate Workpaper failed")
        
    async def extract_rde_acu(
        self, rde_request: RdeExtractionRequestDTO, output_filename: str
    ):
        if rde_request.send_status_update:
            sender = AsyncServiceBusSender(
                fully_qualified_namespace=rde_request.service_bus_config.fully_qualified_namespace,
                topic_name=rde_request.service_bus_config.topic_name,
            )
        status = StatusUpdateDTO(
            on_step=0,
            total_steps=6,
            data=rde_request.status_message_data,
        )
        try:
            # Step 1: Fetch required data from blob storage
            if rde_request.send_status_update:
                status.on_step += 1
                await sender.send_message(vars(status))

            (doc_bytes, master_doc_rde_list) = await asyncio.gather(
                self._doc_repo.fetch_document_fom_blob(
                    rde_request.blob_config.source_blob_container,
                    rde_request.blob_config.source_blob_path,
                ),
                self._master_repo.fetch_doc_type_elements_master_data(),
                
            )
            analyzer_id = self._master_repo.find_analyzer_id(
                rde_request.doc_type_input_rdes.doc_type_id
            )
            doc_io = io.BytesIO(doc_bytes)
            client = AsyncAzureContentUnderstandingClient(
                (rde_request.acu_config and rde_request.acu_config.endpoint)
                or ACU_ENDPOINT,
                ACU_API_VERSION,
                credential=DefaultAzureCredential(),
            )
            poller = await client.begin_analyze(
                (rde_request.acu_config and rde_request.acu_config.analyzer_id)
                or analyzer_id,
                doc_io,
            )
            response = await client.poll_result(
                poller,
                timeout_seconds=ACU_POLLING_TIMEOUT,
                polling_interval_seconds=ACU_POLLING_INTERVAL,
            )
            result = response["result"]
            selected_elements = [
                el
                for doc in master_doc_rde_list
                for el in doc.elements
                if el.id in rde_request.doc_type_input_rdes.selected_rdes
            ]
            doc_rdes = []
            table_rdes = []
            for c in result.get("contents", []):
                acu_fields = c.get("fields", {})
                for s in selected_elements:
                    v = acu_fields.get(s.extraction_key)
                    if not (v and v.get("valueString")):
                        continue
                    source: str = v.get("source")
                    if source:
                        try:
                            coords = convert_acu_bounds_to_syncfusion_bounds(source)
                        except Exception as e:
                            coords = None
                            self._logger.error(
                                f"Invalid coordinate format {source}"
                            )
                    else:
                        coords = None
                    doc_rdes.append(
                        FieldRde(
                            s.id,
                            s.name,
                            v.get("valueString"),
                            coords,
                            v.get("confidence"),
                        )
                    )
                for field, values in acu_fields.items():
                    if values.get("type") != "array":
                        continue
                    table_headers: list[TableHeaderCellDTO] = []
                    table_rows: list[list[TableBodyCellDTO]] = []

                    if values.get("valueArray"):
                        fields: dict = values.get("valueArray")[0].get(
                            "valueObject"
                        )
                        for s in selected_elements:
                            if fields.get(s.extraction_key):
                                table_headers.append(
                                    TableHeaderCellDTO(s.id, s.name)
                                )
                    for rows in values.get("valueArray", []):
                        fields: dict = rows.get("valueObject")
                        table_row = []
                        for s in selected_elements:
                            v = fields.get(s.extraction_key)
                            if not v:
                                continue
                            if not v.get("valueString"):
                                table_row.append(TableBodyCellDTO(""))
                            source: str = v.get("source")
                            if source:
                                try:
                                    coords = convert_acu_bounds_to_syncfusion_bounds(source)
                                except Exception as e:
                                    coords = None
                                    self._logger.error(
                                        f"Invalid coordinate format {source}"
                                    )
                            else:
                                coords = None
                            table_row.append(
                                TableBodyCellDTO(
                                    value=v.get("valueString"),
                                    coords=coords,
                                    confidence=v.get("confidence"),
                                )
                            )
                        table_rows.append(table_row)
                    table_rdes.append(
                        TableRde(field, table_headers, table_rows)
                    )
            await self._doc_repo.upload_to_blob(
                rde_request.blob_config.output_blob_container,
                output_filename,
                json.dumps(
                    dataclass_to_dict(
                        ExtractedRdeResponseDTO(doc_rdes, table_rdes)
                    )
                ),
            )

        except Exception as e:
            error_message = (
                f"RDE extraction using ACU failed | {type(e)}: {str(e)}"
            )
            if rde_request.send_status_update:
                status.is_completed = True
                status.is_error = True
                status.error_message = error_message
                await sender.send_message(vars(status))
            self._logger.error(error_message, exc_info=True)
