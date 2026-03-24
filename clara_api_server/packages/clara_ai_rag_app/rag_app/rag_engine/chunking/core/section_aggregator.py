"""This module provides functionality for aggregating paragraph chunks into section chunks with optional splitting and overlaps.
It includes classes and methods to handle the aggregation process, ensuring that sections are split optimally while maintaining sentence integrity.

Important Classes:
- SectionChunkData: Collects chunk data used to produce resulting section chunks.
- SectionChunkAggregator: Arranges the logic for iterating/generating aggregated chunks from a source paragraph list.

Important Functions:
- aggregate_formatted_output_into_section_chunks: Transforms paragraph chunk list into aggregated section chunk list.

Example Usage:
    from rag_engine.chunking.core.section_aggregator import (
        aggregate_formatted_output_into_section_chunks,
        SearchIndexFileContentChunkDocument
    )

    formatted_output = [SearchIndexFileContentChunkDocument(...), ...]
    section_chunks = aggregate_formatted_output_into_section_chunks(formatted_output, target_chunk_size=500, overlap_size=50)
"""

import copy
import warnings
from collections import deque

from beartype import beartype
from beartype.typing import (
    Any,
    Deque,
    Dict,
    Iterator,
    List,
    Optional,
    Tuple,
)
from plum import dispatch

from clara_ai.api_utils.logging.ray_log_handler import RayLogHandler
from clara_ai.api_utils.tokenizer_utils import (
    InferenceTokenCounter,
    TokenCounter,
    infer_token_counters,
    token_counters,
)
from clara_ai.datamodels.document_types.chat_document import (
    SearchIndexFileContentChunkDocument,
    SearchIndexFileSectionChunkDocument,
)
from clara_ai.datamodels.types.coordinate_types import (
    Coordinate4Corners,
)
from rag_app.rag.models.request_dto import (
    EmbeddingServiceConfig,
    EmbeddingServiceType,
)

logger, log_handler = RayLogHandler.get_handled_logger(fallback_name=__name__)


@beartype
class SectionChunkData:
    """SectionChunkData collects chunk data used to produce resulting section chunks.

    Attributes:
        _token_counter: TokenCounter, utility for counting tokens.
        _data_dict: Dict[str, Any], internal storage for chunk data.
        _target_num_tokens: int, target number of tokens for a chunk.
        _num_overlap_tokens: int, number of overlap tokens between chunks.
        _pages: List[int], list of page numbers in the chunk.
        _roles: List[str], list of roles in the chunk.
        _headings_level: int, number of levels of section hierarchy to consider.
        _dropped_headings_from_subchunks: List[str], headings dropped from subchunks.

    Methods:
        reset: Resets the state of the object.
        is_an_isolated_heading: Checks if the chunk is an isolated heading.
        chunk_from_same_section: Checks if another chunk comes from the same section.
        token_target_size_reached: Checks if the target size has been reached.
        chunk_agg_would_reach_token_target_size: Checks if aggregating with a given chunk would exceed the target chunk size.
        partition_by_token_size: Splits up contained chunk data and emits completed chunks.
        start_new_chunk: Initializes object to begin aggregating a new section.
        agg_chunk: Aggregates chunk data into this object.
        resolve_coords: Computes coordinates that should be retained.
        finalize: Emits contained data in normal chunk format.

    Example Usage:
        section_data = SectionChunkData(target_token_size=500, overlap_size=50)
        section_data.start_new_chunk(chunk)
        section_data.agg_chunk(chunk)
        finalized_chunk = section_data.finalize()

    """

    def __init__(
        self,
        embeds_config: EmbeddingServiceConfig,
        headings_level: int = 3,
        target_token_size: Optional[int] = None,
        overlap_size: Optional[int] = None,
        custom_filter_fields: Optional[Dict[str, str]] = None,
    ):
        """Initialize the SectionChunkData object.

        Args:
            headings_level (int, optional): Number of levels of section hierarchy to consider. Defaults to 3.
            target_token_size (Optional[int], optional): Target token size. Defaults to None.
            overlap_size (Optional[int], optional): Target overlap size. Defaults to None.
            custom_filter_fields (Optional[Dict[str, str]], optional): Dictionary of custom metadata to include in the chunk. Defaults to None.

        Raises:
            ValueError: If target token or overlap size are not non-negative or if overlap size is equal to or larger than target token size.

        """
        if target_token_size is not None and target_token_size <= 0:
            raise ValueError(
                "If setting a value for target_token_size, it must be greater than 0"
            )
        if overlap_size is not None and overlap_size <= 0:
            raise ValueError(
                "If setting a value for overlap, it must be greater than 0"
            )
        if overlap_size is not None and target_token_size is not None:
            if overlap_size >= target_token_size:
                raise ValueError(
                    "target_token_size must be greater than overlap_size"
                )

        self._custom_filter_fields: Dict[str, str] = custom_filter_fields
        self.embeddings_config = embeds_config

        if (
            self.embeddings_config.service_type
            == EmbeddingServiceType.AZURE_INFERENCE
        ):
            self._token_counter: InferenceTokenCounter = infer_token_counters[
                self.embeddings_config.embedding_model_name
            ]
        else:
            self._token_counter: TokenCounter = token_counters[
                self.embeddings_config.embedding_model_name
            ]

        self._data_dict: Dict[str, Any] = dict()
        self._target_num_tokens: int = target_token_size
        self._num_overlap_tokens: int = overlap_size
        self._pages: List[int] = []
        self._roles: List[str] = []
        self._headings_level: int = headings_level
        self._dropped_headings_from_subchunks: List[str] = []
        self.reset()

    @property
    def num_aggregated_chunks(self) -> int:
        """Return number of aggregated chunks."""
        return len(self._roles)

    def __len__(self) -> int:
        """Return number of tokens represented by contained chunk data.

        Returns:
            int: number of tokens

        """
        return self._token_counter.count_joined_tokens_iterable(
            self._data_dict["text"]
        )

    def __repr__(self) -> str:
        """Transform object into a string reprsenting its content.

        Returns:
            str: representation of contained data

        """
        return repr(self._data_dict)

    def __getitem__(self, key: str) -> Any:
        """Retrieve value associated with key.

        Args:
            key (str): value to use as key

        Returns:
            Any: value contained within collected chunk data

        """
        return self._data_dict[key]

    def __setitem__(self, key: str, value: Any) -> None:
        """Set contained value associated to key.

        Args:
            key (str): key to use with internal storage
            value (Any): value to store

        """
        self._data_dict[key] = value

    def reset(self) -> None:
        """Reset the state of the object."""
        self._pages = []
        self._roles = []
        self._data_dict = {
            "pagenumber": None,
            "other_pages": set(),
            "text": [],
            "filename": None,
            "file_id": None,
            "paragraph_coordinates": [],
            "data_enrichment": None,
            "headings": [],
            "content_role": set(),
        }
        self._dropped_headings_from_subchunks = []

    def is_an_isolated_heading(self) -> bool:
        """Check if the chunk is an isolated heading.

        Returns:
            bool: True if the chunk is an isolated heading, False otherwise.

        """
        is_isolated = len(self._roles) == 1
        is_heading = self._roles[0] in {"sectionHeading", "title"}
        return is_isolated and is_heading

    def chunk_from_same_section(
        self, chunk: SearchIndexFileContentChunkDocument
    ) -> bool:
        """Check if another chunk comes from the same section.

        Args:
            chunk (SearchIndexFileContentChunkDocument): Other chunk to use with this check.

        Returns:
            bool: True if the other chunk comes from the same section, False otherwise.

        """
        if self._headings_level == 0:
            return True
        self_relevant_headings = self._data_dict["headings"]
        other_relevant_headings = chunk.section_hierarchy
        if self._headings_level is not None:
            if len(self_relevant_headings) > self._headings_level:
                self_relevant_headings = self_relevant_headings[
                    0 : self._headings_level
                ]
            if len(other_relevant_headings) > self._headings_level:
                other_relevant_headings = other_relevant_headings[
                    0 : self._headings_level
                ]
        return tuple(self_relevant_headings) == tuple(other_relevant_headings)

    def token_target_size_reached(self) -> bool:
        """Check if the target size has been reached.

        Returns:
            bool: True if the target size has been reached, False otherwise.

        """
        if self._target_num_tokens is None:
            return False
        num_tokens = len(self)
        result = num_tokens >= self._target_num_tokens
        # if result:
        #     log.info(f'{num_tokens} tokens detected with limit of {self._target_num_tokens}')
        return result

    def chunk_agg_would_reach_token_target_size(
        self, chunk: SearchIndexFileContentChunkDocument
    ) -> bool:
        """Check if aggregating with a given chunk would exceed the target chunk size.

        Args:
            chunk (SearchIndexFileContentChunkDocument): Chunk to use with this check.

        Returns:
            bool: True if aggregating this chunk would exceed the target limit, False otherwise.

        """
        if self._target_num_tokens is None:
            return False
        new_text = "\n".join(list(self._data_dict["text"]) + [chunk.text])
        num_tokens_agg = self._token_counter.count_tokens(new_text)
        result = num_tokens_agg >= self._target_num_tokens
        # if result:
        #     log.info(f'{num_tokens_agg} tokens detected with limit of {self._target_num_tokens}')
        return result

    def compute_overlap_with_token_encoding(
        self,
    ) -> "SectionChunkData":
        """Extract overlap text and returns the index of the first chunk that should be retained.

        Returns:
            SectionChunkData: overlap portion of the chunk

        """
        all_texts = self._data_dict["text"]
        use_texts = None
        first_chunk_index = None
        for i in range(len(all_texts) - 1, -1, -1):
            tokens = self._token_counter.count_joined_tokens_iterable(
                all_texts[i:]
            )
            if tokens >= self._num_overlap_tokens:
                use_texts = all_texts[i:]
                first_chunk_index = i
                break
        if first_chunk_index is None:
            use_texts = all_texts
            first_chunk_index = 0

        # log.debug(f"including the following texts: {use_texts}")

        all_encoded = self._token_counter.join_encode(use_texts)
        first_encoded = self._token_counter.encode(use_texts[0])
        rest_texts = use_texts[1:]
        rest_encoded = self._token_counter.join_encode(rest_texts)

        all_encoded_size = len(all_encoded)
        first_encoded_size = len(first_encoded)
        rest_encoded_size = len(rest_encoded)

        init_mismatch_index_first = None
        for i in range(first_encoded_size):
            if all_encoded[i] != first_encoded[i]:
                # log.error(f"{i}th token from start doesn't match")
                init_mismatch_index_first = i
                break

        last_mismatch_index_rest = None
        last_mismatch_index_all = None
        for i in range(rest_encoded_size):
            j = (all_encoded_size - 1) - i
            k = (rest_encoded_size - 1) - i
            # identify first position that does not match moving from end toward beginning
            if rest_encoded[k] != all_encoded[j]:
                # log.error(f"{i}th token from end doesn't match")
                last_mismatch_index_rest = k
                last_mismatch_index_all = j
                break
        if (
            last_mismatch_index_rest is not None
            and last_mismatch_index_all is not None
        ):
            mismatch_segment = all_encoded[
                init_mismatch_index_first : last_mismatch_index_all + 1
            ]
            good_rest_segment = rest_encoded[last_mismatch_index_rest + 1 :]
        else:
            mismatch_segment = []
            good_rest_segment = rest_encoded

        overlap_from_rest = len(good_rest_segment)
        overlap_from_mismatch = len(mismatch_segment)
        overlap_from_first_and_mismatch = (
            self._num_overlap_tokens - overlap_from_rest
        )
        overlap_from_first = (
            overlap_from_first_and_mismatch - overlap_from_mismatch
        )

        # log.debug(overlap_size)
        # log.debug(overlap_from_first)
        # log.debug(overlap_from_mismatch)
        # log.debug(overlap_from_rest)

        first_slice_index = len(first_encoded) - (
            overlap_from_first + overlap_from_mismatch
        )
        first_slice = first_encoded[first_slice_index:]
        # log.debug(len(first_slice))
        result_all_texts = [
            self._token_counter.decode(first_slice)
        ] + rest_texts

        # log.debug(count_tokens_iterable(result))
        # copy existing data to start new chunk
        overlap_chunk = copy.deepcopy(self)
        # slice values that have one entry per chunk
        overlap_chunk._data_dict["text"] = result_all_texts
        overlap_chunk._pages = copy.deepcopy(self._pages)[i:]
        overlap_chunk._roles = copy.deepcopy(self._roles)[i:]
        overlap_chunk._dropped_headings_from_subchunks = copy.deepcopy(
            self._dropped_headings_from_subchunks
        )[i:]
        overlap_chunk._data_dict["paragraph_coordinates"] = copy.deepcopy(
            self._data_dict["paragraph_coordinates"]
        )[i:]
        overlap_chunk._data_dict["headings"] = copy.deepcopy(
            self._data_dict["headings"]
        )[i:]
        # get first remaining page number
        overlap_chunk._data_dict["pagenumber"] = self._pages[0]
        # build sets from what remains
        overlap_chunk._data_dict["other_pages"] = set(self._pages)
        overlap_chunk._data_dict["content_role"] = set(self._roles)
        # nothing else should need to change or be updated
        return overlap_chunk

    @dispatch
    def start_new_chunk(
        self, chunk: SearchIndexFileContentChunkDocument
    ) -> None:
        """Initialize object to begin aggregating a new section.

        Args:
            chunk (SearchIndexFileContentChunkDocument): First chunk of new section to initialize values.

        """
        self.reset()
        self._data_dict["pagenumber"] = copy.deepcopy(chunk.pagenumber)
        self._data_dict["filename"] = copy.deepcopy(chunk.filename)
        self._data_dict["data_enrichment"] = copy.deepcopy(
            chunk.data_enrichment
        )
        headings = chunk.section_hierarchy
        if (
            len(headings) > 0
            and len(chunk.section_hierarchy) > self._headings_level
        ):
            self._data_dict["headings"] = headings[0 : self._headings_level]
        else:
            self._data_dict["headings"] = copy.deepcopy(headings)

    @dispatch
    def start_new_chunk(self, chunk: Dict[str, Any]) -> None:  # noqa: F811
        """Initialize object to begin aggregating a new section.

        Args:
            chunk (Dict[str, Any]): First chunk of new section to initialize values.

        """
        self.reset()
        self._data_dict["pagenumber"] = copy.deepcopy(chunk["pagenumber"])
        self._data_dict["filename"] = copy.deepcopy(chunk["filename"])
        self._data_dict["data_enrichment"] = copy.deepcopy(
            chunk["data_enrichment"]
        )
        headings = chunk["headings"]
        if len(headings) > 0 and len(chunk["headings"]) > self._headings_level:
            self._data_dict["headings"] = headings[0 : self._headings_level]
        else:
            self._data_dict["headings"] = copy.deepcopy(headings)

    def agg_chunk(self, chunk: SearchIndexFileContentChunkDocument) -> None:
        """Aggregate chunk data into this object.

        Args:
            chunk (SearchIndexFileContentChunkDocument): Chunk to aggregate.

        """
        self._data_dict["text"].append(chunk.text)
        self._data_dict["paragraph_coordinates"].append(
            chunk.content_coordinates
        )
        self._roles.append(chunk.content_role)
        if chunk.content_role is not None:
            self._data_dict["content_role"].add(chunk.content_role)
        self._pages.append(chunk.pagenumber)
        if self._data_dict["pagenumber"] != chunk.pagenumber:
            self._data_dict["other_pages"].add(chunk.pagenumber)
        headings = chunk.section_hierarchy
        if (
            len(headings) > 0
            and len(chunk.section_hierarchy) > self._headings_level
        ):
            self._data_dict["headings"] = headings[0 : self._headings_level]
            dropped_header_slice = headings[self._headings_level :]
        else:
            self._data_dict["headings"] = copy.deepcopy(headings)
            dropped_header_slice = []
        self._dropped_headings_from_subchunks.append(dropped_header_slice)
        if len(self._dropped_headings_from_subchunks) == 0:
            raise ValueError(
                "self._dropped_headings_from_subchunks should not be empty"
            )

    def resolve_coords(self) -> Dict[int, Coordinate4Corners | None]:
        """Compute coordinates that should be retained.

        Raises:
            ValueError: If object has no coordinates.

        Returns:
            Dict[int, Coordinate4Corners]: Resolved coordinates.

        """

        def resolve_for_page(
            coords_on_page: List[Coordinate4Corners],
        ) -> Coordinate4Corners:
            x_max = float("-inf")
            x_min = float("inf")
            y_max = float("-inf")
            y_min = float("inf")
            for chunk_coords in coords_on_page:
                for coord_item in chunk_coords:
                    x_max = max(x_max, coord_item["x"])
                    x_min = min(x_min, coord_item["x"])
                    y_max = max(y_max, coord_item["y"])
                    y_min = min(y_min, coord_item["y"])

            def permute_corners(
                x_range: Tuple[float, float], y_range: Tuple[float, float]
            ) -> Coordinate4Corners:
                x_min, x_max = x_range
                y_min, y_max = y_range
                return (
                    {"x": x_min, "y": y_min},  # top-left
                    {"x": x_max, "y": y_min},  # top-right
                    {"x": x_max, "y": y_max},  # bottom-right
                    {"x": x_min, "y": y_max},  # bottom-left
                )

            return permute_corners(
                x_range=(x_min, x_max), y_range=(y_min, y_max)
            )

        if len(self._pages) == 0 or len(self._roles) == 0:
            raise RuntimeError(f"Object somehow has no pages or roles: {self}")
        raw_coords_per_page = dict()
        for i in range(len(self._pages)):
            i_page = self._pages[i]
            if i_page not in raw_coords_per_page:
                raw_coords_per_page[i_page] = []
            i_coords = self._data_dict["paragraph_coordinates"][i]
            if i_coords is not None:
                raw_coords_per_page[i_page].append(i_coords)

        coords_per_page = dict()
        for pagenum, coord_list in raw_coords_per_page.items():
            coords_per_page[pagenum] = (
                (resolve_for_page(coord_list)) if coord_list else None
            )
        return coords_per_page

    def finalize(self) -> SearchIndexFileSectionChunkDocument:
        """Emit contained data in normal chunk format.

        Returns:
            SearchIndexFileSectionChunkDocument: Finalized chunk data.

        """
        try:
            coords_per_page = self.resolve_coords()
            pages = [int(x) for x in coords_per_page.keys()]
            smallest_page = min(pages)
            first_page_coords = coords_per_page[smallest_page]
            other_page_coords = dict()
            for page, coords in coords_per_page.items():
                if page == smallest_page:
                    continue
                if coords is not None:
                    other_page_coords[page] = coords
            # log.debug(f"first page coords: {first_page_coords}")
            # log.debug(f"other pages coords: {other_page_coords}")
        except Exception as e:
            logger.debug(self)
            logger.debug(self._pages)
            logger.debug(self._roles)
            raise e
        subheaders = set()
        for headers_list in self._dropped_headings_from_subchunks:
            subheaders.update(set(headers_list))
        # There are some fields that do not go into the index yet
        # they are meant to be used in future versions where breaking changes are permitted
        finalized_chunk: SearchIndexFileSectionChunkDocument = (
            SearchIndexFileSectionChunkDocument.create_instance(
                text="\n".join(self._data_dict["text"]),
                pagenumber=self._data_dict["pagenumber"],
                other_pages=sorted(self._data_dict["other_pages"]),
                filename=self._data_dict["filename"],
                content_coordinates=first_page_coords,
                other_pages_content_coordinates=other_page_coords,
                data_enrichment=self._data_dict["data_enrichment"],
                section_hierarchy=self._data_dict["headings"],
                subheaders_within_text=list(subheaders),
                content_role=(
                    None
                    if len(self._data_dict["content_role"]) == 0
                    else ",".join(sorted(self._data_dict["content_role"]))
                ),
                custom_filter_fields=self._custom_filter_fields,
            )
        )
        return copy.deepcopy(finalized_chunk)


@beartype
class SectionChunkAggregator:
    """SectionChunkAggregator arranges the logic for iterating/generating aggregated chunks from a source paragraph list.

    Attributes:
        _chunk_list: List[SearchIndexFileContentChunkDocument], list of paragraph chunks to aggregate.
        _token_limit: Optional[int], target chunk size.
        _overlap_size: Optional[int], overlap size between chunks.
        _headings_level: int, number of levels of section hierarchy to consider.
        _exclude_isolated_headings: bool, whether to exclude isolated headings.
        _next_chunk_index: int, index of the next chunk to process.
        _chunk_data: SectionChunkData, current chunk being assembled.
        _aggregated_chunks: Deque[SectionChunkData], deque of completed chunks.
        _generation_completed: bool, whether generation is completed.

    Methods:
        __iter__: Returns a reference to self, as the object is set up to be its own iterator.
        __next__: Gets the next item in the iteration.
        _get_next_para_chunk: Retrieves the next paragraph chunk.
        _get_next_headings: Gets the headings from the next chunk.
        _store_completed_chunk: Stores a completed chunk.
        _agg_next_para_chunk: Aggregates the next paragraph chunk.
        _agg_until_next_section_chunk: Aggregates until one or more chunks are completed.

    Example Usage:
        aggregator = SectionChunkAggregator(para_list, target_chunk_size=500, overlap_size=50)
        for section_chunk in aggregator:
            print(section_chunk)

    """

    def __init__(
        self,
        para_list: List[SearchIndexFileContentChunkDocument],
        embeddings_config: EmbeddingServiceConfig,
        headings_level: int = 3,
        target_chunk_size: Optional[int] = None,
        overlap_size: Optional[int] = None,
        exclude_isolated_headings: bool = True,
        custom_filter_fields: Optional[Dict[str, str]] = None,
    ):
        """Initialize the aggregator object with source paragraph chunks and target size/overlap size values.

        Args:
            para_list (List[SearchIndexFileContentChunkDocument]): Chunks to aggregate by section.
            target_chunk_size (Optional[int], optional): Target chunk size. Defaults to None.
            overlap_size (Optional[int], optional): Target overlap size. Defaults to None.
            headings_level (int, optional): Number of levels of section hierarchy to consider. Defaults to 3.
            exclude_isolated_headings (bool, optional): Whether to exclude isolated headings. Defaults to True.
            custom_filter_fields (Optional[Dict[str, str]], optional): Custom fields to include in the chunk data. Defaults to None.

        Raises:
            ValueError: For invalid or incompatible values of target_chunk_size and overlap size.

        """
        if target_chunk_size is not None and target_chunk_size <= 0:
            raise ValueError(
                "If setting a value for target_chunk_size, it must be greater than 0"
            )
        if overlap_size is not None and overlap_size <= 0:
            raise ValueError(
                "If setting a value for overlap, it must be greater than 0"
            )
        if overlap_size is not None and target_chunk_size is not None:
            if overlap_size >= target_chunk_size:
                raise ValueError(
                    "target_token_size must be greater than overlap_size"
                )
        self._chunk_list: List[SearchIndexFileContentChunkDocument] = para_list
        if overlap_size is not None and target_chunk_size is None:
            warnings.warn(
                "overlaps will only apply when sections are split due to target_chunk_size. Setting overlap_size without setting target_chunk_size will do nothing."
            )
        self._custom_filter_fields: Optional[Dict[str, str]] = custom_filter_fields
        self._embeddings_config: EmbeddingServiceConfig = embeddings_config
        self._token_limit: Optional[int] = target_chunk_size
        self._overlap_size: Optional[int] = overlap_size
        self._headings_level: int = headings_level
        self._exclude_isolated_headings: bool = exclude_isolated_headings
        self._next_chunk_index: int = 0
        # variables after this are related to the chunk currently being assembled
        self._chunk_data: SectionChunkData = SectionChunkData(
            embeds_config=self._embeddings_config,
            headings_level=self._headings_level,
            target_token_size=self._token_limit,
            overlap_size=self._overlap_size,
            custom_filter_fields=self._custom_filter_fields,
        )
        self._aggregated_chunks: Deque[SectionChunkData] = deque()
        self._chunk_data.start_new_chunk(self._chunk_list[0])
        self._generation_completed: bool = False

    def __iter__(self) -> Iterator[SearchIndexFileSectionChunkDocument]:
        """Return a reference to self, as the object is set up to be its own iterator.

        Returns:
            Iterator[SearchIndexFileSectionChunkDocument]: Self iterator.

        """
        return self

    def _get_next_para_chunk(self) -> SearchIndexFileContentChunkDocument:
        """Retrieve the next paragraph chunk.

        Returns:
            SearchIndexFileContentChunkDocument: Next chunk.

        """
        return self._chunk_list[self._next_chunk_index]

    def _get_next_headings(self) -> Tuple[str, ...]:
        """Get the headings from the next chunk.

        Returns:
            Tuple[str, ...]: Some number of headings elements as a tuple.

        """
        chunk: SearchIndexFileContentChunkDocument = self._chunk_list[
            self._next_chunk_index
        ]
        return tuple(chunk.section_hierarchy)

    def _store_completed_chunk(
        self, completed_chunk: SectionChunkData
    ) -> None:
        """Store a completed chunk.

        Args:
            completed_chunk (SectionChunkData): Completed chunk to store.

        """
        if completed_chunk.num_aggregated_chunks == 0:
            return
        if self._exclude_isolated_headings:
            if not completed_chunk.is_an_isolated_heading():
                self._aggregated_chunks.append(copy.deepcopy(completed_chunk))
        else:
            self._aggregated_chunks.append(copy.deepcopy(completed_chunk))

    def _agg_next_para_chunk(self) -> bool:
        """Aggregate the next paragraph chunk.

        Returns:
            bool: Indicator if aggregation loop should continue.

        """
        while self._next_chunk_index < len(
            self._chunk_list
        ) and self._get_next_para_chunk()["content_role"] in {
            "pageHeader",
            "pageFooter",
            "pageNumber",
        }:
            self._next_chunk_index += 1
        if self._next_chunk_index >= len(self._chunk_list):
            return False
        para_chunk: SearchIndexFileContentChunkDocument = (
            self._get_next_para_chunk()
        )
        if not self._chunk_data.chunk_from_same_section(para_chunk):
            # section changed, register completed chunk and start a new one
            # log.debug(len(self._chunk_data))
            self._store_completed_chunk(self._chunk_data)
            self._chunk_data.start_new_chunk(para_chunk)

        # perform aggregation of next chunk
        self._chunk_data.agg_chunk(para_chunk)

        # if chunk aggregate has passed the target size,
        # emit a completed chunk, compute overlaps if required
        if (
            self._token_limit is not None
            and self._chunk_data.token_target_size_reached()
        ):
            # compute overlap to copy into new chunk
            if self._overlap_size is not None:
                overlap_chunk = (
                    self._chunk_data.compute_overlap_with_token_encoding()
                )
            self._store_completed_chunk(self._chunk_data)
            if self._overlap_size is not None:
                self._chunk_data = overlap_chunk
            else:
                self._chunk_data.reset()
                self._chunk_data.start_new_chunk(para_chunk)

        self._next_chunk_index += 1
        return True

    def _agg_until_next_section_chunk(self) -> bool:
        """Aggregate until one or more chunks are completed.

        Returns:
            bool: True if new completed chunks were created.

        """
        while (
            self._next_chunk_index < len(self._chunk_list)
            and len(self._aggregated_chunks) == 0
        ):
            self._agg_next_para_chunk()
        return len(self._aggregated_chunks) > 0

    def __next__(self) -> SearchIndexFileSectionChunkDocument:
        """Get the next item in the iteration.

        Raises:
            StopIteration: If iteration is complete.

        Returns:
            SearchIndexFileSectionChunkDocument: Completed Chunk.

        """
        if len(self._aggregated_chunks) == 0:
            # no remaining completed chunks, agg until at least one is completed
            if self._generation_completed:
                raise StopIteration()
            new_output_is_ready = self._agg_until_next_section_chunk()
            if not new_output_is_ready:
                self._generation_completed = True
                # if false was returned, chunk list was exhausted without completing a chunk
                # log.debug(self._chunk_data)
                self._store_completed_chunk(completed_chunk=self._chunk_data)
                # if len(self._chunk_data) >= 850:
                # log.debug(len(self._chunk_data))
                self._chunk_data.reset()

            # Re-check here
            if len(self._aggregated_chunks) == 0:
                # If we still don't have any aggregated chunks, iteration should end
                raise StopIteration()
        next_chunk = self._aggregated_chunks.popleft()
        return next_chunk.finalize()


@beartype
def aggregate_formatted_output_into_section_chunks(
    formatted_output: List[SearchIndexFileContentChunkDocument],
    embeddings_config: EmbeddingServiceConfig,
    target_chunk_size: Optional[int] = None,
    overlap_size: Optional[int] = None,
    custom_filter_fields: Optional[Dict[str, str]] = None,
) -> List[SearchIndexFileSectionChunkDocument]:
    """Transform paragraph chunk list into aggregated section chunk list.

    Args:
        formatted_output (List[SearchIndexFileContentChunkDocument]): List of paragraph chunks with headings data.
        embedding_model_name (str): Name of the embedding model to use.
        target_chunk_size (Optional[int], optional): Target chunk size. Defaults to None.
        overlap_size (Optional[int], optional): Overlap size to use when splitting chunks. Defaults to None.

    Returns:
        List[SearchIndexFileSectionChunkDocument]: Resulting list of section chunks (possibly split with overlaps due to target size).

    Example Usage:
        formatted_output = [SearchIndexFileContentChunkDocument(...), ...]
        section_chunks = aggregate_formatted_output_into_section_chunks(formatted_output, target_chunk_size=500, overlap_size=50)

    """
    try:
        if not formatted_output:
            raise ValueError("The formatted_output list cannot be empty.")
        section_aggregator = SectionChunkAggregator(
            para_list=formatted_output,
            embeddings_config=embeddings_config,
            target_chunk_size=target_chunk_size,
            overlap_size=overlap_size,
            custom_filter_fields=custom_filter_fields,
        )
        return list(section_aggregator)
    except Exception as e:
        logger.error("Exception occured at chunking", exc_info=e)
        raise e
