import io
import json
import traceback
from logging import Logger, LoggerAdapter
from time import perf_counter

import openpyxl.workbook
import openpyxl.writer
import openpyxl.writer.excel
from doc_analyzer_apis.utilities.workpaper_service import ( WorkPaperService)
    # generate_workpaper_sheet,
    # get_uploadable_data,
    # get_workbook,
    # get_workbook_sheet,
    # save_workbook

from azure.ai.documentintelligence.models import (
    AnalyzeResult,
    BoundingRegion,
    DocumentFigure,
    DocumentLine,
    DocumentPage,
    DocumentParagraph,
    DocumentSection,
    DocumentSpan,
    DocumentStyle,
    DocumentTable,
    DocumentTableCell,
    DocumentWord,
    DocumentFootnote,
)
from doc_analyzer_apis.configs.env_config import (
    DOC_RDE_MASTER_LIST_FILE_NAME,
    LLM_PROMPT_FILE_NAME,
    MASTER_DATA_BLOB_ENDPOINT,
    MASTER_DATA_CONTAINER,
)
from doc_analyzer_apis.doc_analyzer.doc_analyzer_models import (
    DocTypeElementsMasterData,
    DocumentExtractedRdeDTO,
    ElementMasterData,
)
from doc_analyzer_apis.utilities.logging_wrapper import get_doc_analyzer_logger
from doc_analyzer_apis.utilities.dataclass_utils import dict_to_dataclass
from clara_ai.api_utils.custom_exceptions import InvalidOperationException
from clara_ai.azure.blob_storage import AsyncAzureContainerManager
import openpyxl
from doc_analyzer_apis.constants import app_constants

class DocAnalyzerMasterRepo:

    def __init__(self, logger: Logger | LoggerAdapter | None = None):
        if not logger:
            self._logger = get_doc_analyzer_logger()
        else:
            self._logger = logger
        self._master_list: list[DocTypeElementsMasterData] = None
        self._llm_prompt: str = None
   
       
    async def fetch_doc_type_elements_master_data(
        self,
    ) -> list[DocTypeElementsMasterData]:
        if self._master_list is not None:
            return self._master_list
        self._logger.info("Fetching master doc type and rde list from blob...")
        container_manager = AsyncAzureContainerManager(
            account_url=MASTER_DATA_BLOB_ENDPOINT
        )
        t1 = perf_counter()
        file = await container_manager.read_blob(
            MASTER_DATA_CONTAINER, DOC_RDE_MASTER_LIST_FILE_NAME
        )
        self._logger.info(
            f"Time taken to download master list from blob: {perf_counter() - t1}s"
        )
        dict_data = json.loads(file)
        if not isinstance(dict_data, list):
            raise InvalidOperationException("Invalid master list structure")
        t1 = perf_counter()
        self._master_list = [
            DocTypeElementsMasterData(
                doc["id"],
                doc["name"],
                doc["description"],
                [
                    ElementMasterData(
                        el["id"],
                        el["name"],
                        el["description"],
                        el.get("extraction_key"),
                    )
                    for el in doc["elements"]
                ],
                doc.get("extraction_model_id"),
            )
            for doc in dict_data
        ]
        self._logger.info(
            f"Time taken to parse master json list to dataclasses: {perf_counter() - t1}s"
        )
        return self._master_list

    async def fetch_llm_prompt(self) -> str:
        if self._llm_prompt is not None:
            return self._llm_prompt
        self._logger.info("Fetching LLM prompt from blob...")
        container_manager = AsyncAzureContainerManager(
            account_url=MASTER_DATA_BLOB_ENDPOINT
        )
        t1 = perf_counter()
        file = await container_manager.read_blob(
            MASTER_DATA_CONTAINER, LLM_PROMPT_FILE_NAME
        )
        self._logger.info(
            f"Time taken to download llm prompt from blob storage: {perf_counter() - t1}s"
        )
        self._llm_prompt = file.decode("utf-8")
        return self._llm_prompt
    
    def find_analyzer_id(self, doc_type_id: int) -> str | None:
        if not self._master_list:
            return None
        for doc in self._master_list:
            if doc.id == doc_type_id:
                return doc.extraction_model_id

    def find_analyzer_id(self, doc_type_id: int) -> str | None:
        if not self._master_list:
            return None
        for doc in self._master_list:
            if doc.id == doc_type_id:
                return doc.extraction_model_id


class DocAnalyzerRepo:

    def __init__(
        self,
        storage_account_endpoint: str,
        workpaper_service: WorkPaperService | None=None,
        logger: Logger | LoggerAdapter | None = None,
    ):
        self._st_endpoint = storage_account_endpoint
        if not logger:
            self._logger = get_doc_analyzer_logger()
        else:
            self._logger = logger
        self._workpaper_service = workpaper_service
        
    

    async def fetch_workpaper_template(self) -> openpyxl.Workbook:       
        
        self._logger.info("Fetching workpaper template from blob or cache...")
        workbook = await self._workpaper_service.get_workbook()
        return workbook
    
    
    
    async def fetch_updated_rdes(
        self, container_name: str, blob_name: str
    ) -> DocumentExtractedRdeDTO:
        result_dict : DocumentExtractedRdeDTO
        self._logger.info("Fetching annotated json from blob storage...")
        container_manager = AsyncAzureContainerManager(
            account_url=self._st_endpoint
        )
        t1 = perf_counter()
        file = await container_manager.read_blob(container_name, blob_name)
        self._logger.info(
            f"Time taken to download json result from blob: {perf_counter() - t1}s"
        )
        dict_data: dict = json.loads(file)
        if not isinstance(dict_data, dict):
            raise InvalidOperationException("Invalid doc structure")
        else:
            result_dict= dict_to_dataclass(DocumentExtractedRdeDTO, dict_data)
        
        return result_dict
    
    def fetch_workpaper_sheet(self,wb_target:openpyxl.Workbook, doc_type:str) :
        return self._workpaper_service.get_workbook_sheet(wb_target, doc_type)
    
    async def save_workbook(self, run_guid, wb_target, file_name,blob_url:str, output_container:str):
        blob_name,output_stream  = self._workpaper_service.get_uploadable_data(run_guid, wb_target, file_name)
        await self.upload_to_blob(output_container, blob_name, output_stream)        
        return  blob_name

    def generate_worksheet(self, wb_target:openpyxl.Workbook, 
        grp_by_elm_name,
        file_names_list,
        table_rdes,
        doc_type_name,
        user_name,):
        return self._workpaper_service.generate_workpaper_sheet(wb_target, grp_by_elm_name, file_names_list,
        table_rdes,
        doc_type_name,
        user_name)

    async def fetch_structured_doc_content_from_blob(
        self, container_name: str, blob_name: str
    ) -> AnalyzeResult:
        self._logger.info(
            "Fetching structured doc content from blob storage..."
        )
        container_manager = AsyncAzureContainerManager(
            account_url=self._st_endpoint
        )
        t1 = perf_counter()
        file = await container_manager.read_blob(container_name, blob_name)
        self._logger.info(
            f"Time taken to download json result from blob: {perf_counter() - t1}s"
        )
        dict_data: dict = json.loads(file)
        if not isinstance(dict_data, dict):
            raise InvalidOperationException("Invalid doc structure")
        t1 = perf_counter()
        try:
            result = AnalyzeResult(
                api_version=dict_data.get("apiVersion", ""),
                model_id=dict_data.get("modelId", ""),
                string_index_type=dict_data.get("stringIndexType", ""),
                content=dict_data.get("content", ""),
                pages=[
                    DocumentPage(
                        page_number=pg.get("pageNumber"),
                        angle=pg.get("angle"),
                        width=pg.get("width"),
                        height=pg.get("height"),
                        unit=pg.get("unit"),
                        words=[
                            DocumentWord(
                                content=w.get("content"),
                                polygon=w.get("polygon"),
                                confidence=w.get("confidence"),
                                span=DocumentSpan(
                                    offset=w.get("span", {}).get("offset"),
                                    length=w.get("span", {}).get("length"),
                                ),
                            )
                            for w in pg.get("words", [])
                        ],
                        lines=[
                            DocumentLine(
                                content=l.get("content"),
                                polygon=l.get("polygon"),
                                spans=[
                                    DocumentSpan(
                                        offset=ln_span.get("offset"),
                                        length=ln_span.get("length"),
                                    )
                                    for ln_span in l.get("spans", [])
                                ],
                            )
                            for l in pg.get("lines", [])
                        ],
                        spans=[
                            DocumentSpan(
                                offset=pg_span.get("offset"),
                                length=pg_span.get("length"),
                            )
                            for pg_span in pg.get("spans", [])
                        ],
                    )
                    for pg in dict_data.get("pages", [])
                ],
                tables=[
                    DocumentTable(
                        row_count=tbl.get("rowCount"),
                        column_count=tbl.get("columnCount"),
                        cells=[
                            DocumentTableCell(
                                row_index=cell.get("rowIndex"),
                                column_index=cell.get("columnIndex"),
                                content=cell.get("content"),
                                bounding_regions=[
                                    BoundingRegion(
                                        page_number=br.get("pageNumber"),
                                        polygon=br.get("polygon"),
                                    )
                                    for br in cell.get("boundingRegions", [])
                                ],
                                spans=[
                                    DocumentSpan(
                                        offset=cell_span.get("offset"),
                                        length=cell_span.get("length"),
                                    )
                                    for cell_span in cell.get("spans", [])
                                ],
                                elements=cell.get("elements"),
                                kind=cell.get("kind"),
                                row_span=cell.get("rowSpan"),
                                column_span=cell.get("columnSpan"),
                            )
                            for cell in tbl.get("cells", [])
                        ],
                        bounding_regions=[
                            BoundingRegion(
                                page_number=tbl_br.get("pageNumber"),
                                polygon=tbl_br.get("polygon"),
                            )
                            for tbl_br in tbl.get("boundingRegions", [])
                        ],
                        spans=[
                            DocumentSpan(
                                offset=tbl_span.get("offset"),
                                length=tbl_span.get("length"),
                            )
                            for tbl_span in tbl.get("spans", [])
                        ],
                        footnotes=[
                            DocumentFootnote(
                                content=fn.get("content"),
                                spans=[
                                    DocumentSpan(
                                        offset=fn_span.get("offset"),
                                        length=fn_span.get("length"),
                                    )
                                    for fn_span in fn.get("spans", [])
                                ],
                                bounding_regions=[
                                    BoundingRegion(
                                        page_number=fn_br.get("pageNumber"),
                                        polygon=fn_br.get("polygon"),
                                    )
                                    for fn_br in fn.get("boundingRegions", [])
                                ],
                                elements=fn.get("elements"),
                            )
                            for fn in tbl.get("footnotes", [])
                        ],
                    )
                    for tbl in dict_data.get("tables", [])
                ],
                paragraphs=[
                    DocumentParagraph(
                        spans=[
                            DocumentSpan(
                                offset=pr_span.get("offset"),
                                length=pr_span.get("length"),
                            )
                            for pr_span in pr.get("spans", [])
                        ],
                        bounding_regions=[
                            BoundingRegion(
                                page_number=pr_br.get("pageNumber"),
                                polygon=pr_br.get("polygon"),
                            )
                            for pr_br in pr.get("boundingRegions", [])
                        ],
                        content=pr.get("content"),
                        role=pr.get("role"),
                    )
                    for pr in dict_data.get("paragraphs", [])
                ],
                styles=[
                    DocumentStyle(
                        confidence=style.get("confidence"),
                        spans=[
                            DocumentSpan(
                                offset=st_span.get("offset"),
                                length=st_span.get("length"),
                            )
                            for st_span in style.get("spans", [])
                        ],
                        is_handwritten=style.get("isHandwritten"),
                    )
                    for style in dict_data.get("styles", [])
                ],
                content_format=dict_data.get("contentFormat"),
                sections=[
                    DocumentSection(
                        spans=[
                            DocumentSpan(
                                offset=s_span.get("offset"),
                                length=s_span.get("length"),
                            )
                            for s_span in section.get("spans", [])
                        ],
                        elements=section.get("elements"),
                    )
                    for section in dict_data.get("sections", [])
                ],
                figures=[
                    DocumentFigure(
                        id=fg.get("id"),
                        bounding_regions=[
                            BoundingRegion(
                                page_number=fg_br.get("pageNumber"),
                                polygon=fg_br.get("polygon"),
                            )
                            for fg_br in fg.get("boundingRegions", [])
                        ],
                        spans=[
                            DocumentSpan(
                                offset=fg_span.get("offset"),
                                length=fg_span.get("length"),
                            )
                            for fg_span in fg.get("spans", [])
                        ],
                        elements=fg.get("elements"),
                    )
                    for fg in dict_data.get("figures", [])
                ],
            )
        except Exception as e:
            raise InvalidOperationException(
                "Error parsing json result", e, traceback.format_exc()
            )
        self._logger.info(
            f"Time taken to parse json result to analyzed result: {perf_counter() - t1}s"
        )
        return result

    async def upload_to_blob(
        self, container_name: str, blob_name: str, data: bytes | str
    ):
        self._logger.info("Uploading file to blob storage...")
        container_manager = AsyncAzureContainerManager(
            account_url=self._st_endpoint
        )
        await container_manager.create_container_if_not_exists(container_name)
        t1 = perf_counter()
        await container_manager.upload_blob(container_name, blob_name, data)
        self._logger.info(
            f"Time taken to upload file to blob storage: {perf_counter() - t1}s"
        )

    async def fetch_document_fom_blob(
        self, container_name: str, blob_name: str
    ) -> bytes:
        self._logger.info("Fetching document to blob storage...")
        container_manager = AsyncAzureContainerManager(
            account_url=self._st_endpoint
        )
        t1 = perf_counter()
        file = await container_manager.read_blob(container_name, blob_name)
        self._logger.info(
            f"Time taken to download document '{blob_name}' from blob storage: {perf_counter() - t1}s"
        )
        return file
