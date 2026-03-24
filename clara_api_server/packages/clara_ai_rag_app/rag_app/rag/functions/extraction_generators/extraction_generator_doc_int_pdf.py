import copy
from collections import deque
from contextlib import AsyncExitStack
from functools import partial

import aioresult
import anyio
import anyio.abc
from beartype.typing import Self

from clara_ai.api_utils.logging import LoggerType
from clara_ai.azure.blob_storage import (
    AsyncAppendBlobWriter,
    AsyncAzureContainerManager,
)
from clara_ai.datamodels.document_types.chat_document import (
    SearchIndexFileContentChunkDocument,
)
from rag_app.configs.env_config import app_config
from rag_app.constants.app_constants import ANALYZE_RESULT_OUTPUT_DIR
from rag_app.rag.models.request_dto import IngestionRequestDTO
from rag_app.rag_engine.extraction.core.api_functions import (
    analyze_file_with_document_intelligence,
    convert_analyze_result_to_base_chunks,
)
from rag_app.rag_engine.extraction.core.document_intelligence import (
    AnalyzeResult,
)
from rag_app.rag_engine.shared.core.api_functions import (
    upload_image_artifacts_to_blob,
)
from rag_app.utilities.blob_file import BlobFile
from rag_app.utilities.utils import exc_to_msg


async def get_extracted_content_for_document_slice(
    payload: IngestionRequestDTO,
    rest_id: str,
    logger: LoggerType,
    split_bytes: bytes,
    page_offset: int,
    filename: str,
    analysis_output_append_blob: AsyncAppendBlobWriter | None = None,
    image_chunks: list[SearchIndexFileContentChunkDocument] | None = None,
) -> list[SearchIndexFileContentChunkDocument]:
    """Get extracted content for a document slice."""
    try:
        if payload.embed_images_directly:
            if image_chunks is None:
                raise ValueError(
                    "image_chunks must be provided when embed_images_directly is True."
                )
        try:
            extract_figure_content = (
                payload.interpret_images_llm_vision
                or payload.embed_images_directly
            )
            analyze_result: dict
            figures_content: list
            (
                analyze_result,
                figures_content,
            ) = await analyze_file_with_document_intelligence(
                bytes=split_bytes,
                document_intelligence_config=payload.document_intelligence_config,
                image_detection=extract_figure_content,
                only_essentials=True
            )
            # logger.info("Dropping `pages` and `content` from analyze result...")
            # if "pages" in analyze_result: del analyze_result["pages"]
            # if "content" in analyze_result: del analyze_result["content"]
            # if payload.save_analyze_result_to_json:
            #     if analysis_output_append_blob is not None:
            #         analyze_dict = analyze_result.as_dict()
            #         json_payload = {
            #             "analyzeResult": analyze_dict,
            #             "pageOffset": page_offset,
            #         }
            #         await analysis_output_append_blob.append_block(json_payload)
            (
                split_base_chunks,
                split_image_chunks,
            ) = await convert_analyze_result_to_base_chunks(
                analyze_result=analyze_result,
                figures_content=figures_content,
                interpret_images_w_llm=payload.interpret_images_llm_vision,
                filename=filename,
                blob_path=payload.blob_config.source_blob_path,
                is_sensitive=payload.is_sensitive,
                open_ai_config=payload.completion_config,
                filterable_metadata=payload.filterable_metadata,
                embed_images_directly=payload.embed_images_directly,
                page_offset=page_offset,
                logger=logger,
            )
            # base_chunks.extend(split_base_chunks)
            # image_chunks.extend(split_image_chunks)
            should_del_images = True
            if payload.blob_config.save_image_to_blob:
                # image_chunks_list.extend(split_image_chunks)
                await upload_image_artifacts_to_blob(
                    blob_config=payload.blob_config,
                    data_artifacts=split_image_chunks,
                )
                should_del_images = False
            if payload.embed_images_directly:
                image_chunks.extend(split_image_chunks)
                should_del_images = False
            if should_del_images:
                del split_image_chunks
            # if base_chunks_list is not None:
            #     base_chunks_list.extend(split_base_chunks)
            if analysis_output_append_blob is not None:
                # if payload.save_analyze_result_to_json:
                await analysis_output_append_blob.append_block(
                    split_base_chunks
                )
            return split_base_chunks
        except Exception as e:
            logger.exception(
                f"Error while analyzing file with document intelligence: {exc_to_msg(e)}",
                exc_info=e,
            )
            raise
    except anyio.get_cancelled_exc_class():
        pass


class ExtractedContentGeneratorPDF:
    """Asynchronous generator to extract content from PDF files using document intelligence API.

    This class will handle the slicing of the PDF file into manageable chunks,
    analyze each chunk using the document intelligence API, and yield the results
    as they become available. It is designed to work with large PDF files that
    may exceed the maximum page limit for a single API call.

    Attributes:
        payload (IngestionRequestDTO): The data transfer object containing the 
            ingestion details.
        rest_id (int): The unique identifier for the request.
        logger (LoggerType): The logger instance to be used for logging.
        file (BlobFile): The BlobFile instance representing the file to be 
            processed.
        exit_stack (AsyncExitStack): The async exit stack to manage context.
        running_tasks (deque[
                aioresult.ResultCapture[list[SearchIndexFileContentChunkDocument]]
            ]): Queue of running tasks.
        max_split_pages (int): The maximum number of pages to split the 
            document into.
        document_split_pages (list[bytes]): The list of document slices split 
            into pages.
        next_bytes_index (int): The index of the next slice of the document to
            process.
        current_slice_result (list[SearchIndexFileContentChunkDocument] | None):
            The result of the current slice of the document.
        next_slice_result_index (int): The index of the next result to yield 
            from the current slice.
        initialized (bool): Flag to indicate if the generator has been 
            initialized.
        iter_completed (bool): Flag to indicate if the iteration has been 
            completed.

    """

    def __init__(
            self,
            payload: IngestionRequestDTO,
            rest_id: str,
            logger: LoggerType,
            file: BlobFile,
            image_chunks: list[SearchIndexFileContentChunkDocument] | None = None,
        ) -> None:
        """Initialize the ExtractedContentGeneratorPDF class.

        It will perform some initialization steps, such slicing the file
        into pieces the document intelligence api can handle.

        Args:
            payload (IngestionRequestDTO): The data transfer object containing
                the ingestion details.
            rest_id (str): The unique identifier for the request.
            logger (LoggerType): The logger instance to be used for logging.
            file (BlobFile): The BlobFile instance representing the file to be
                processed.

        """
        self.payload: IngestionRequestDTO = payload
        self.rest_id = rest_id
        self.logger: LoggerType = logger
        self.image_chunks: list[SearchIndexFileContentChunkDocument] | None = (
            image_chunks
        )
        self.exit_stack = AsyncExitStack()
        self.running_tasks: deque[aioresult.ResultCapture[
            list[SearchIndexFileContentChunkDocument]
        ]] = deque()
        self.file: BlobFile = file
        self.max_split_pages: int
        self.document_split_pages: list[bytes]
        self.max_split_pages = (
            app_config.DOCUMENT_INTELLIGENCE_SPLIT_MAX_PAGES
        )
        self.document_split_pages = self.file.split_document_into_pages(
            num_pages=self.max_split_pages
        )
        if len(self.document_split_pages) > 1:
            self.logger.info(
                f"Document surpasses {self.max_split_pages} pages. "
                f"Processing as {len(self.document_split_pages)} files."
            )
        self.tg: anyio.abc.TaskGroup | None = None
        self.next_bytes_index: int = 0
        self.current_slice_result: list[SearchIndexFileContentChunkDocument] | None
        self.current_slice_result = None
        self.next_slice_result_index = 0
        self.initialized = False
        self.iter_completed = False
        self.blob_manager = AsyncAzureContainerManager(
            account_url=payload.blob_config.endpoint,
            account_key=payload.blob_config.api_key
        )
        self.analysis_output_append_blob: AsyncAppendBlobWriter | None = None

    async def initialize_before_anext(self) -> None:
        """Initialize the generator before the first `__anext__` call.

        This method will set up the necessary context and start the first task
        to analyze the file with document intelligence. It will also log the
        initialization process and prepare the generator for iteration.

        """
        self.logger.info("Analyzing file with document intelligence...")
        self.tg = await self.exit_stack.enter_async_context(
            anyio.create_task_group()
        )
        output_dir = ANALYZE_RESULT_OUTPUT_DIR
        rest_part = f"{self.rest_id}/" if self.rest_id else ""
        output_path = f"{rest_part}{output_dir}/{self.payload.blob_config.source_blob_path}.json"
        
        if self.payload.save_analyze_result_to_json:
            self.analysis_output_append_blob = await self.blob_manager.get_append_blob_writer(
                container_name=self.payload.blob_config.output_blob_container,
                blob_name=output_path,
            )
            await self.exit_stack.enter_async_context(
                self.analysis_output_append_blob
            )
            await self.analysis_output_append_blob.start_dict()
            await self.analysis_output_append_blob.append_block(
                block=self.file.filename,
                key="filename"
            )
            await self.analysis_output_append_blob.start_list(
                key='analyzedChunks',
            )
            self.analysis_output_append_blob.skip_next_comma()
        else:
            self.analysis_output_append_blob = None
        # Start first api call prior to the initial next call
        await self.start_next_task()
        self.initialized = True

    async def start_next_task(self) -> None:
        """Start the next task to analyze the next slice of the document.

        This method will create a coroutine to analyze the next slice of the 
        document and add it to the running tasks queue. It will also increment
        the index for the next slice of the document.

        Raises:
            Exception: If there is an error while creating the coroutine 
                for analyzing the file.

        """
        page_offset = self.next_bytes_index * self.max_split_pages
        pfunc = partial(
            get_extracted_content_for_document_slice,
            payload=self.payload,
            rest_id=self.rest_id,
            logger=self.logger,
            split_bytes=self.document_split_pages[self.next_bytes_index],
            page_offset=page_offset,
            filename=self.file.filename,
            analysis_output_append_blob=self.analysis_output_append_blob,
            image_chunks=self.image_chunks
        )
        try:
            task = aioresult.ResultCapture.start_soon(
                nursery=self.tg, 
                routine=pfunc,
                suppress_exception=True,
            )
            self.running_tasks.append(task)
        except Exception as e:
            self.logger.exception(
                f"Error while creating coroutine for analyzing file with document intelligence: {exc_to_msg(e)}",
                exc_info=e,
            )
            raise
        self.next_bytes_index += 1

    async def handle_next_completed_task(self) -> list[
        SearchIndexFileContentChunkDocument
    ]:
        """Handle the next completed task and return the result.

        This method will wait for the next task to complete, retrieve its result,
        and handle any exceptions that may have occurred during the task execution.

        Raises:
            RuntimeError: If there are no more tasks to process or if all tasks have been completed.
            Exception: Any exception that occurs internally from called code 
                will be logged and re-raised.

        Returns:
            list[SearchIndexFileContentChunkDocument]: The result of the completed task.

        """
        if len(self.running_tasks) == 0:
            raise RuntimeError(
                "No more tasks to process. All tasks have been completed."
            )
        prior_task = self.running_tasks.popleft()
        await prior_task.wait_done()
        try:
            split_base_chunks = prior_task.result()
            return split_base_chunks
        except aioresult.TaskFailedException:
            real_e = prior_task.exception()
            if real_e is None:
                raise RuntimeError(
                    "Error while analyzing file with document intelligence "
                    "but no exception was captured. This is unexpected."
                ) from None
            self.logger.error(
                f"Error while analyzing file with document intelligence: {real_e}",
                exc_info=real_e,
            )
            raise real_e from real_e.__cause__
        except Exception as e:
            self.logger.error(
                f"Error while analyzing file with document intelligence: {e}",
                exc_info=e,
            )
            raise

    async def _finalize_iters(self) -> None:
        """Perform last steps and cleanup after the iteration is completed.

        This method will close the append blob writer, log the completion of
        the iteration, and perform garbage collection to free up memory.

        """
        await self.exit_stack.aclose()
        self.logger.info("Iteration completed.")

    def __aiter__(self) -> Self:
        """Return the iterator object itself.

        This will call the initialization needed prior to iteration and then return self

        """
        return self

    async def __anext__(self) -> SearchIndexFileContentChunkDocument:
        """Return the next result of iteration."""
        if self.iter_completed:
            raise RuntimeError(
                "This generator cannot be re-used after iteration has "
                "completed."
            )
        if not self.initialized:
            await self.initialize_before_anext()
        if (
            self.current_slice_result is None
            or
            self.next_slice_result_index >= len(self.current_slice_result)
        ):
            # start next task if there are more bytes to process            
            if self.next_bytes_index < len(self.document_split_pages):
                await self.start_next_task()
            # if there are no more tasks to process, we can stop the iteration
            if len(self.running_tasks) == 0:
                await self._finalize_iters()
                self.iter_completed = True
                raise StopAsyncIteration
            self.current_slice_result = await self.handle_next_completed_task()
            self.next_slice_result_index = 0

        # iterate through the current slice one at a time
        next_result = self.current_slice_result[
            self.next_slice_result_index
        ]
        self.next_slice_result_index += 1
        return copy.deepcopy(next_result)
    