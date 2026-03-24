"""Module defines various document types used in the Azure Search Index for the AuditChatPilot application.

It includes classes for handling file chunk documents, content chunk documents, section chunk documents, and summary chunk documents.

Important Classes:
- SearchIndexFileChunkDocument: Represents a chunk of a file in the search index.
- SearchIndexFileContentChunkDocument: Represents a content chunk of a file with additional metadata.
- SearchIndexFileSectionChunkDocument: Represents a section chunk of a file with additional metadata.
- SearchIndexFileSummaryChunkDocument: Represents a summary chunk of a file with additional metadata.

Example Usage:
    from chat_document import SearchIndexFileChunkDocument

    doc = SearchIndexFileChunkDocument.create_instance(
        text="Sample text",,
        filename="sample.txt"
    )
"""

import json

from azure.search.documents.indexes.models import (
    HnswAlgorithmConfiguration,
    SearchableField,
    SearchFieldDataType,
    SemanticConfiguration,
    SemanticField,
    SemanticPrioritizedFields,
    SemanticSearch,
    SimpleField,
    VectorSearch,
    VectorSearchProfile,
)
from azure.search.documents.models import QueryCaptionResult
from beartype.typing import Any, Dict, List, Optional, Union
from pydantic import (
    UUID4,
    Field,
    TypeAdapter,
    ValidationError,
    field_serializer,
    field_validator,
)

from clara_ai.datamodels.document_types.base_document import (
    AzureSearchIndexDocument,
    AzureSearchIndexResultDynamicFields,
    FieldType,
)
from clara_ai.datamodels.types.coordinate_types import (
    Coordinate4Corners,
    CoordinatePointList,
)


class SearchIndexFileChunkDocument(AzureSearchIndexDocument):
    """Represents a chunk of a file in the search index.

    Attributes:
        filename (str): The name of the file.
        text (str): The text content of the document. (Inherited from AzureSearchIndexDocument)
        uuid (UUID4): The UUID of the document. (Inherited from AzureSearchIndexDocument)
        content_vector (List[float]): The content vector for the document. (Inherited from AzureSearchIndexDocument)
        search_result (AzureSearchIndexResultDynamicFields): The search result fields. (Inherited from AzureSearchIndexDocument)

    Methods:
        create_instance: Creates an instance of the class with the given parameters.
        get_field_object_list: Returns a list of field objects for the search index.

    """

    filename: str = Field(
        ...,
        description="",
    )

    def __init__(self, *args: tuple[Any,...], **kwargs: dict[str, Any]) -> None:
        """Initialize the SearchIndexFileChunkDocument instance.

        Parameters
        ----------
            args: Variable length argument list.
            kwargs: Arbitrary keyword arguments.

        """
        super().__init__(*args, **kwargs)

    @classmethod
    # @override
    def create_instance(
        cls,
        text: str,
        filename: str,
        uuid: Optional[UUID4] = None,
        content_vector: Optional[List[float]] = None,
        score: Optional[float] = None,
        reranker_score: Optional[float] = None,
        highlights: Optional[Dict[str, List[str]]] = None,
        captions: Optional[List[QueryCaptionResult]] = None,
        custom_filter_fields: Optional[Dict[str, str]] = None,
    ) -> "SearchIndexFileChunkDocument":
        """Create an instance of SearchIndexFileChunkDocument.

        Parameters
        ----------
            text (str): The text content of the document.
            filename (str): The name of the file.
            uuid (Optional[UUID4]): The UUID of the document.
            content_vector (Optional[List[float]]): The content vector for the document.
            score (Optional[float]): The score of the document.
            reranker_score (Optional[float]): The reranker score of the document.
            highlights (Optional[Dict[str, List[str]]]): Highlights in the document.
            captions (Optional[List[QueryCaptionResult]]): Captions in the document.
            custom_filter_fields (Optional[Dict[str, str]]): Custom string fields for the document. These are set as top level fields.

        Returns
        -------
            SearchIndexFileChunkDocument: An instance of the class.

        Example Usage:
            doc = SearchIndexFileChunkDocument.create_instance(
                text="Sample text",
                filename="sample.txt"
            )

        """
        search_result = AzureSearchIndexResultDynamicFields.create_instance(
            score=score,
            reranker_score=reranker_score,
            highlights=highlights,
            captions=captions,
        )
        inputs = {
            "text": text,
            "filename": filename,
        }
        optional_vars = {
            "uuid": uuid,
            "content_vector": content_vector,
            "search_result": search_result,
            "custom_filter_fields": custom_filter_fields,
        }
        for varname, optvar in optional_vars.items():
            if optvar is not None:
                inputs[varname] = optvar

        return cls.model_validate(inputs)

    @classmethod
    def get_field_object_list(
        cls,
        vector_dimension: int,
        custom_filter_fields: Optional[List[str]] = None,  # noqa: F841
    ) -> List[FieldType]:
        """Return a list of field objects for the search index.

        Parameters
        ----------
            index_name (str): The name of the search index.
            vector_dimension (int): The dimension of the vector.
            custom_filter_fields (Optional[List[str]]): User-Defined Filterable Text Fields.

        Returns
        -------
            List[FieldType]: A list of field objects

        Example Usage:
            fields = SearchIndexFileChunkDocument.get_field_object_list()

        """
        fields = super().get_field_object_list(
            vector_dimension=vector_dimension,
            custom_filter_fields=custom_filter_fields
        )
        added_fields = [
            SearchableField(
                name="filename",
                type=SearchFieldDataType.String,
                filterable=True,
            ),
        ]
        fields.extend(added_fields)
        return fields


class SearchIndexFileContentChunkDocument(SearchIndexFileChunkDocument):
    """Represents a content chunk of a file with additional metadata.

    Attributes:
        pagenumber (int): The page number of the content.
        content_coordinates (Optional[Coordinate4Corners): The coordinates of the content.
        data_enrichment (Optional[str]): Data enrichment extracted from the text.
        section_hierarchy (List[str]): Headings defining the section.
        content_role (Optional[str]): The role of the content.
        filename (str): The name of the file. (Inherited from SearchIndexFileChunkDocument)
        text (str): The text content of the document. (Inherited from AzureSearchIndexDocument)
        uuid (UUID4): The UUID of the document. (Inherited from AzureSearchIndexDocument)
        content_vector (List[float]): The content vector for the document. (Inherited from AzureSearchIndexDocument)
        search_result (AzureSearchIndexResultDynamicFields): The search result fields. (Inherited from AzureSearchIndexDocument)
        is_image (bool): Whether the content is an image (determines whether content_as_base64_string is set).
        content_as_base64_string (Optional[str]): The base64-encoded image content (only if is_image is True).

    Methods:
        create_instance: Creates an instance of the class with the given parameters.
        generate_text_for_embedding: Generates text for embedding.
        get_semantic_config_name: Returns the semantic configuration name.
        get_assistant_semantic_config_name: Returns the assistant semantic configuration name.
        get_field_object_list: Returns a list of field objects for the search index.
        get_semantic_search_configuration: Returns the semantic search configuration.
        get_vectorsearch_configuration: Returns the vector search configuration.
        emit_dict_for_user_file_upload_acs_search: Emits a dictionary for user file upload ACS search.

    """

    pagenumber: int = Field(
        ...,
        description="",
    )
    content_coordinates: Optional[Coordinate4Corners] = Field(
        default=None,
        description="",
    )
    data_enrichment: Optional[str] = Field(
        default=None,
        description="Data Enrichment extracted from text",
    )
    section_hierarchy: List[str] = Field(
        default_factory=list,
        description="Headings defining the section",
    )  # noqa
    content_role: Optional[str] = Field(
        default=None, description="", exclude=False
    )
    is_image: bool = Field(
        default=False,
        description="Indicates whether the content is an image.",
    )
    content_as_base64_string: Optional[str] = Field(
        default=None,
        description="The base64-encoded string of the content if is_image is True.",
    )

    class Config:
        extra = "allow"

    def __init__(self, *args: tuple[Any, ...], **kwargs: dict[str, Any]) -> None:
        """Initialize the SearchIndexFileContentChunkDocument instance.

        Parameters
        ----------
            args: Variable length argument list.
            kwargs: Arbitrary keyword arguments.

        """
        super().__init__(*args, **kwargs)
        # If `is_image` is True, ensure content_as_base64_string is provided or set it to None
        if self.is_image and self.content_as_base64_string is None:
            raise ValueError(
                "When `is_image` is True, `content_as_base64_string` must be provided."
            )

    @classmethod
    # @override
    def create_instance(
        cls,
        text: str,
        filename: str,
        pagenumber: int,
        section_hierarchy: List[str],
        content_coordinates: Optional[Coordinate4Corners] = None,
        content_role: Optional[str] = None,
        data_enrichment: Optional[str] = None,
        uuid: Optional[UUID4] = None,
        content_vector: Optional[List[float]] = None,
        score: Optional[float] = None,
        reranker_score: Optional[float] = None,
        highlights: Optional[Dict[str, List[str]]] = None,
        captions: Optional[List[QueryCaptionResult]] = None,
        is_image: bool = False,
        content_as_base64_string: Optional[str] = None,
        custom_filter_fields: Optional[Dict[str, str]] = None,
    ) -> "SearchIndexFileContentChunkDocument":
        """Create an instance of SearchIndexFileContentChunkDocument.

        Parameters
        ----------
            text (str): The text content of the document.
            filename (str): The name of the file.
            pagenumber (int): The page number of the content.
            content_coordinates (Optional[Coordinate4Corners]): The coordinates of the content.
            section_hierarchy (List[str]): Headings defining the section.
            custom_filter_fields (Optional[Dict[str, str]]): Custom string fields for the document. These are set as top level fields.
            content_role (Optional[str]): The role of the content.
            data_enrichment (Optional[str]): Data enrichment extracted from the text.
            uuid (Optional[UUID4]): The UUID of the document.
            content_vector (Optional[List[float]]): The content vector for the document.
            score (Optional[float]): The score of the document.
            reranker_score (Optional[float]): The reranker score of the document.
            highlights (Optional[Dict[str, List[str]]]): Highlights in the document.
            captions (Optional[List[QueryCaptionResult]]): Captions in the document.
            is_image (bool): Whether the content is an image.
            content_as_base64_string (Optional[str]): The base64-encoded string of the content if is_image is True.

        Returns
        -------
            SearchIndexFileContentChunkDocument: An instance of the class.

        Example Usage:
            doc = SearchIndexFileContentChunkDocument.create_instance(
                text="Sample text",
                filename="sample.txt",
                pagenumber=1,
                content_coordinates=(0, 0, 100, 100),
                section_hierarchy=["Section 1"],
                custom_filter_fields={"custom_field_1": "value1", "custom_field_2": "value2"},
            )

        """
        search_result = AzureSearchIndexResultDynamicFields.create_instance(
            score=score,
            reranker_score=reranker_score,
            highlights=highlights,
            captions=captions,
        )
        inputs = {
            "text": text,
            "filename": filename,
            "pagenumber": pagenumber,
            "section_hierarchy": section_hierarchy,
            "is_image": is_image,
        }
        optional_vars = {
            "uuid": uuid,
            "content_vector": content_vector,
            "search_result": search_result,
            "data_enrichment": data_enrichment,
            "content_role": content_role,
            "content_coordinates": content_coordinates,
            "content_as_base64_string": content_as_base64_string,
            "custom_filter_fields": custom_filter_fields,
        }
        for varname, optvar in optional_vars.items():
            if optvar is not None:
                inputs[varname] = optvar

        # if custom_filter_fields:
        #     for k, v in custom_filter_fields.items():
        #         inputs[k] = v

        return cls.model_validate(inputs)

    @field_serializer("content_as_base64_string")
    def _base64_serializer(self, content: Optional[str]) -> Optional[str]:
        """Serialize the base64 string content."""
        return content

    @field_validator("content_as_base64_string", mode="before")
    def _base64_validator(cls, value: Optional[str]) -> Optional[str]:
        """Validate and ensure that the content is base64 encoded when is_image is True."""
        if value and not isinstance(value, str):
            raise TypeError(
                f"Base64 content must be a string, but got {type(value)}"
            )
        return value

    @field_serializer("is_image")
    def _is_image_serializer(self, is_image: bool) -> str:
        """Serialize the image flag."""
        return str(is_image)

    @field_validator("is_image", mode="before")
    def _is_image_validator(cls, value: bool) -> bool:
        """Validate and return the is_image flag."""
        if not isinstance(value, bool):
            raise TypeError(
                f"Expected a boolean for is_image, but got {type(value)}"
            )
        return value

    @field_serializer("pagenumber")
    def _pagenum_serializer(self, pagenum: int) -> str:
        """Serialize the page number to a string.

        Parameters
        ----------
            pagenum (int): The page number.

        Returns
        -------
            str: The serialized page number.

        """
        return str(pagenum)

    @field_validator("pagenumber", mode="before")
    def _pagenum_validator(
        cls, value: Union[str, int]
    ) -> int:  # pylint: disable=no-self-argument
        """Validate and convert the page number to an integer.

        Parameters
        ----------
            value (Union[str, int]): The page number.

        Returns
        -------
            int: The validated page number.

        Raises
        ------
            TypeError: If the value cannot be converted to an integer.

        """
        if isinstance(value, int):
            return value
        elif isinstance(value, str):
            return int(value)
        else:
            raise TypeError(f"Cannot handle type: {type(value)}: {value}")

    @field_serializer("content_coordinates")
    def _coords_serializer(self, coords: Coordinate4Corners) -> str:
        """Serialize the content coordinates to a JSON string.

        Parameters
        ----------
            coords (Coordinate4Corners): The content coordinates.

        Returns
        -------
            str: The serialized content coordinates.

        """
        return json.dumps(coords)

    @field_validator("content_coordinates", mode="before")
    def _coords_validator(
        cls,  # noqa: N805
        value: Union[str, Coordinate4Corners]
    ) -> Optional[Coordinate4Corners]:  # pylint: disable=no-self-argument
        """Validate and convert the content coordinates.

        Parameters
        ----------
            value (Union[str, Coordinate4Corners]): The content coordinates.

        Returns
        -------
            Coordinate4Corners: The validated content coordinates.

        Raises
        ------
            TypeError: If the value cannot be converted to Coordinate4Corners.

        """
        if isinstance(value, str):
            tmp = json.loads(value)
            if tmp is None:
                return None
            if isinstance(tmp, list):
                use_value = tuple(tmp)
            else:
                use_value = tmp
        else:
            use_value = value
        adapter = TypeAdapter(Coordinate4Corners)
        try:
            return adapter.validate_python(use_value, strict=True)
        except ValidationError as e:
            raise TypeError(
                f"Cannot handle type: {type(value)}: {value} coerced to {type(use_value)}: {use_value}. Validation error: {e}"
            ) from e

    @field_serializer("section_hierarchy")
    def _section_hierarchy_serializer(
        self, section_hierarchy: List[str]
    ) -> str:
        """Serialize the section hierarchy to a string.

        Parameters
        ----------
            section_hierarchy (List[str]): The section hierarchy.

        Returns
        -------
            str: The serialized section hierarchy.

        """
        return " > ".join(section_hierarchy)

    @field_validator("section_hierarchy", mode="before")
    def _section_hierarchy_validator(
        cls, value: Union[str, List[str]]
    ) -> List[str]:  # pylint: disable=no-self-argument
        """Validate and converts the section hierarchy.

        Parameters
        ----------
            value (Union[str, List[str]]): The section hierarchy.

        Returns
        -------
            List[str]: The validated section hierarchy.

        Raises
        ------
            TypeError: If the value cannot be converted to a list of strings.

        """
        adapter = TypeAdapter(List[str])
        try:
            adapter.validate_python(value)
            return value
        except ValidationError:
            ...
        if isinstance(value, str):
            return value.split(" > ")
        else:
            raise TypeError(f"Cannot handle type: {type(value)}: {value}")

    def generate_text_for_embedding(self) -> str:
        """Generate text for embedding.

        Returns:
            str: The generated text for embedding.
        -------

        Example Usage:
            text = doc.generate_text_for_embedding()

        """
        sh_raw = self.section_hierarchy
        if sh_raw:
            hierarchy_text = f"{sh_raw} > "
        else:
            hierarchy_text = ""
        return f"{hierarchy_text}{self.text}"

    @staticmethod
    def get_semantic_config_name() -> str:
        """Return the semantic configuration name.

        Returns:
            str: The semantic configuration name.
        -------

        Example Usage:
            config_name = SearchIndexFileContentChunkDocument.get_semantic_config_name()

        """
        return "audit_chat_semantic_config"

    @staticmethod
    def get_assistant_semantic_config_name() -> str:
        """Return the assistant semantic configuration name.

        Returns:
            str: The assistant semantic configuration name.
        -------

        Example Usage:
            config_name = SearchIndexFileContentChunkDocument.get_assistant_semantic_config_name()

        """
        return "audit_chat_assistant_semantic_config"

    @staticmethod
    def get_content_as_base64_string() -> str:
        """Return the content as base64 string.

        Returns:
            str: The content as base64 string.
        -------

        Example Usage:
            content = SearchIndexFileContentChunkDocument.get_content_as_base64_string()

        """
        return "content_as_base64_string"

    @classmethod
    def get_field_object_list(
        cls, 
        vector_dimension: int,
        custom_filter_fields: Optional[List[str]] = None,
        ) -> List[FieldType]:
        """Return a list of field objects for the search index.

        Parameters
        ----------
            index_name (str): The name of the search index.
            vector_dimension (int): The dimension of the vector.
            custom_filter_fields (Optional[List[str]]): User-Defined Filterable Text Fields.

        Returns:
            List[FieldType]: A list of field objects.
        -------

        Example Usage:
            fields = SearchIndexFileContentChunkDocument.get_field_object_list()

        """
        fields = super().get_field_object_list(
            vector_dimension=vector_dimension,
            custom_filter_fields=custom_filter_fields,
        )
        added_fields = [
            SimpleField(
                name="pagenumber",
                type=SearchFieldDataType.String,
                filterable=True,
            ),
            SimpleField(
                name="content_coordinates",
                type=SearchFieldDataType.String,
            ),
            SearchableField(
                name="data_enrichment", type=SearchFieldDataType.String
            ),
            SearchableField(
                name="section_hierarchy", type=SearchFieldDataType.String
            ),
            SearchableField(
                name="content_role", type=SearchFieldDataType.String
            ),
            SimpleField(
                name="is_image",
                type=SearchFieldDataType.Boolean,
                filterable=True,
            ),
            SimpleField(
                name="content_as_base64_string",
                type=SearchFieldDataType.String,
            ),
        ]
        fields.extend(added_fields)
        return fields

    @classmethod
    def get_semantic_search_configuration(cls) -> SemanticSearch:
        """Return the semantic search configuration.

        Returns:
            SemanticSearch: The semantic search configuration.

        Example Usage:
            semantic_search = SearchIndexFileContentChunkDocument.get_semantic_search_configuration()

        """
        assistant_semantic_config = SemanticConfiguration(
            name=cls.get_assistant_semantic_config_name(),
            prioritized_fields=SemanticPrioritizedFields(
                title_field=SemanticField(field_name="section_hierarchy"),
                content_fields=[
                    SemanticField(field_name="text"),
                ],
                keywords_fields=[
                    # SemanticField(field_name='subheaders_within_text'),
                    SemanticField(field_name="data_enrichment"),
                ],
            ),
        )
        # else:
        semantic_config = SemanticConfiguration(
            name=cls.get_semantic_config_name(),
            prioritized_fields=SemanticPrioritizedFields(
                title_field=SemanticField(field_name="section_hierarchy"),
                content_fields=[
                    SemanticField(field_name="text"),
                ],
                # keywords_fields=[
                #     SemanticField(field_name='subheaders_within_text')
                # ]
            ),
        )

        # Create the semantic settings with the configuration
        semantic_search = SemanticSearch(
            configurations=[semantic_config, assistant_semantic_config]
        )
        return semantic_search

    @classmethod
    def get_vectorsearch_configuration(cls) -> VectorSearch:
        """Return the vector search configuration.

        Returns:
            VectorSearch: The vector search configuration.

        Example Usage:
            vector_search = SearchIndexFileContentChunkDocument.get_vectorsearch_configuration()

        """
        vector_search = VectorSearch(
            algorithms=[HnswAlgorithmConfiguration(name="auditChatHnsw")],
            profiles=[
                VectorSearchProfile(
                    name="auditChatHnswProfile",
                    algorithm_configuration_name="auditChatHnsw",
                )
            ],
        )
        return vector_search

    def emit_dict_for_user_file_upload_acs_search(
        self, keys: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Emit a dictionary for user file upload ACS search.

        Parameters
        ----------
            keys (Optional[Dict[str, Any]]): Optional keys for the search.

        Returns
        -------
            Dict[str, Any]: The emitted dictionary.

        Example Usage:
            result = doc.emit_dict_for_user_file_upload_acs_search()

        """
        if keys is None:
            content = self.search_result.captions[0].text
        else:
            content = keys[self.uuid]["text"]

        if self.is_image and self.content_as_base64_string:
            image_content = self.content_as_base64_string

        return {
            "title": self.filename + ":" + str(self.pagenumber),
            "filepath": self.filename,
            "filepage": str(self.pagenumber),
            "content": content,
            "image_content": image_content,
            "score": self.search_result.score,
            "paragraph_coordinates": self.content_coordinates,
            "data_enrichment": self.data_enrichment,
        }


class SearchIndexFileSectionChunkDocument(SearchIndexFileContentChunkDocument):
    """Represents a section chunk of a file with additional metadata.

    Attributes:
        other_pages (List[int]): Other pages related to the section.
        other_pages_content_coordinates (Dict[int, Coordinate4Corners]): Coordinates of content on other pages.
        subheaders_within_text (List[str]): Subheaders within the text.
        image_url (Optional[str]): The URL of the image.
        pagenumber (int): The page number of the content. (Inherited from SearchIndexFileContentChunkDocument)
        content_coordinates (Coordinate4Corners): The coordinates of the content. (Inherited from SearchIndexFileContentChunkDocument)
        data_enrichment (Optional[str]): Data enrichment extracted from the text. (Inherited from SearchIndexFileContentChunkDocument)
        section_hierarchy (List[str]): Headings defining the section. (Inherited from SearchIndexFileContentChunkDocument)
        content_role (Optional[str]): The role of the content. (Inherited from SearchIndexFileContentChunkDocument)
        is_image (bool): Whether the content is an image. (Inherited from SearchIndexFileContentChunkDocument)
        content_as_base64_string (Optional[str]): The base64-encoded string of the content if is_image is True. (Inherited from SearchIndexFileContentChunkDocument)
        partition_key (str): The ID of the conversation. (Inherited from SearchIndexFileChunkDocument)
        filename (str): The name of the file. (Inherited from SearchIndexFileChunkDocument)
        text (str): The text content of the document. (Inherited from AzureSearchIndexDocument)
        uuid (UUID4): The UUID of the document. (Inherited from AzureSearchIndexDocument)
        content_vector (List[float]): The content vector for the document. (Inherited from AzureSearchIndexDocument)
        search_result (AzureSearchIndexResultDynamicFields): The search result fields. (Inherited from AzureSearchIndexDocument)

    Methods:
        create_instance: Creates an instance of the class with the given parameters.
        get_field_object_list: Returns a list of field objects for the search index.
        get_semantic_search_configuration: Returns the semantic search configuration.

    """

    other_pages: List[int] = Field(
        ...,
        default_factory=list,
        description="",
    )  # noqa
    other_pages_content_coordinates: Optional[
        Dict[int, Coordinate4Corners]
    ] = Field(
        default=None,
        description="",
    )  # noqa
    subheaders_within_text: List[str] = Field(
        ...,
        default_factory=list,
        description="Data Enrichment extracted from text",
    )  # noqa
    image_url: Optional[str] = Field(
        default=None,
        description="The URL of the image.",
    )

    class Config:
        extra = "allow"

    def __init__(self, *args: tuple[Any,...], **kwargs: dict[str,Any]) -> None:
        """Initialize the SearchIndexFileSectionChunkDocument instance.

        Parameters
        ----------
            args: Variable length argument list.
            kwargs: Arbitrary keyword arguments.

        """
        super().__init__(*args, **kwargs)

    @classmethod
    # @override
    def create_instance(
        cls,
        text: str,
        filename: str,
        pagenumber: int,
        section_hierarchy: List[str],
        other_pages: List[int],
        subheaders_within_text: List[str],
        other_pages_content_coordinates: Optional[
            Dict[int, Coordinate4Corners]
        ] = None,
        content_coordinates: Optional[Coordinate4Corners] = None,
        image_url: Optional[str] = None,
        content_role: Optional[str] = None,
        is_image: bool = False,
        content_as_base64_string: Optional[str] = None,
        data_enrichment: Optional[str] = None,
        uuid: Optional[UUID4] = None,
        content_vector: Optional[List[float]] = None,
        score: Optional[float] = None,
        reranker_score: Optional[float] = None,
        highlights: Optional[Dict[str, List[str]]] = None,
        captions: Optional[List[QueryCaptionResult]] = None,
        custom_filter_fields: Optional[Dict[str, str]] = None,
    ) -> "SearchIndexFileSectionChunkDocument":
        """Create an instance of SearchIndexFileSectionChunkDocument.

        Parameters
        ----------
            text (str): The text content of the document.
            filename (str): The name of the file.
            pagenumber (int): The page number of the content.
            content_coordinates (Optional[Coordinate4Corners]): The coordinates of the content.
            section_hierarchy (List[str]): Headings defining the section.
            other_pages (List[int]): Other pages related to the section.
            other_pages_content_coordinates (Optional[Dict[int, Coordinate4Corners]]): Coordinates of content on other pages.
            subheaders_within_text (List[str]): Subheaders within the text.
            image_url (Optional[str]): The URL of the image.
            content_role (Optional[str]): The role of the content.
            custom_filter_fields (Optional[Dict[str, str]]): Custom string fields for the document. These are set as top level fields.
            data_enrichment (Optional[str]): Data enrichment extracted from the text.
            uuid (Optional[UUID4]): The UUID of the document.
            content_vector (Optional[List[float]]): The content vector for the document.
            score (Optional[float]): The score of the document.
            reranker_score (Optional[float]): The reranker score of the document.
            highlights (Optional[Dict[str, List[str]]] = None,
            captions (Optional[List[QueryCaptionResult]] = None,

        Returns
        -------
            SearchIndexFileSectionChunkDocument: An instance of the class.

        Example Usage:
            doc = SearchIndexFileSectionChunkDocument.create_instance(
                text="Sample text",
                partition_key="12345",
                file_id="12345",
                filename="sample.txt",
                pagenumber=1,
                content_coordinates=(
                    {"x": 0.0, "y": 0.0},
                    {"x": 100.0, "y": 0.0},
                    {"x": 100.0, "y": 100.0},
                    {"x": 0.0, "y": 100.0}
                ),
                section_hierarchy=["Section 1"],
                other_pages=[2, 3],
                other_pages_content_coordinates={
                    2: (
                        {"x": 0.0, "y": 0.0},
                        {"x": 100.0, "y": 0.0},
                        {"x": 100.0, "y": 100.0},
                        {"x": 0.0, "y": 100.0}
                    ),
                    3: (
                        {"x": 0.0, "y": 0.0},
                        {"x": 100.0, "y": 0.0},
                        {"x": 100.0, "y": 100.0},
                        {"x": 0.0, "y": 100.0}
                    )
                },
                subheaders_within_text=["Subheader 1"]
            )

        """
        search_result = AzureSearchIndexResultDynamicFields.create_instance(
            score=score,
            reranker_score=reranker_score,
            highlights=highlights,
            captions=captions,
        )
        inputs = {
            "text": text,
            "filename": filename,
            "pagenumber": pagenumber,
            "section_hierarchy": section_hierarchy,
            "is_image": is_image,
            "other_pages": other_pages,
            "subheaders_within_text": subheaders_within_text,
        }
        optional_vars = {
            "uuid": uuid,
            "content_vector": content_vector,
            "search_result": search_result,
            "data_enrichment": data_enrichment,
            "content_role": content_role,
            "content_as_base64_string": content_as_base64_string,
            "image_url": image_url,
            "content_coordinates": content_coordinates,
            "other_pages_content_coordinates": other_pages_content_coordinates,
            "custom_filter_fields": custom_filter_fields,
        }
        for varname, optvar in optional_vars.items():
            if optvar is not None:
                inputs[varname] = optvar

        # if custom_filter_fields:
        #     for k, v in custom_filter_fields.items():
        #         inputs[k] = v

        return cls.model_validate(inputs)

    @field_serializer("other_pages")
    def _other_pagenum_serializer(self, other_pages: List[int]) -> str:
        """Serialize the other pages to a JSON string.

        Parameters
        ----------
            other_pages (List[int]): The other pages.

        Returns
        -------
            str: The serialized other pages.

        """
        return json.dumps(other_pages)

    @field_validator("other_pages", mode="before")
    def _other_pagenum_validator(
        cls, value: Union[str, List[int]]
    ) -> List[int]:  # pylint: disable=no-self-argument
        """Validate and converts the other pages.

        Parameters
        ----------
            value (Union[str, List[int]]): The other pages.

        Returns
        -------
            List[int]: The validated other pages.

        Raises
        ------
            TypeError: If the value cannot be converted to a list of integers.

        """
        adapter = TypeAdapter(List[int])
        try:
            return adapter.validate_python(value, strict=True)
        except ValidationError:
            ...
        if isinstance(value, str):
            return json.loads(value)
        else:
            raise TypeError(f"Cannot handle type: {type(value)}: {value}")

    @field_serializer("other_pages_content_coordinates")
    def _other_page_coords_serializer(
        self, coords: Dict[int, Coordinate4Corners]
    ) -> str:
        """Serialize the other pages content coordinates to a JSON string.

        Parameters
        ----------
            coords (Dict[int, Coordinate4Corners]): The other pages content coordinates.

        Returns
        -------
            str: The serialized other pages content coordinates.

        """
        return json.dumps(coords)

    @field_validator("other_pages_content_coordinates", mode="before")
    def _other_page_coords_validator(
        cls, value: Union[str, Dict[int, Coordinate4Corners]]
    ) -> Dict[int, Coordinate4Corners]:  # pylint: disable=no-self-argument
        """Validate and convert the other pages content coordinates.

        Parameters
        ----------
            value (Union[str, Dict[int, Coordinate4Corners]]): The other pages content coordinates.

        Returns
        -------
            Dict[int, Coordinate4Corners]: The validated other pages content coordinates.

        Raises
        ------
            TypeError: If the value cannot be converted to a dictionary of coordinates.

        """
        from beartype.door import infer_hint, is_bearable

        if isinstance(value, str):
            use_value = json.loads(value)
        else:
            use_value = value
        if is_bearable(use_value, Dict[Union[str, int], CoordinatePointList]):
            coerced_value: Dict[int, Coordinate4Corners] = dict()
            for k, v in use_value.items():
                coerced_value[int(k)] = tuple(v)
        else:
            coerced_value = use_value
        adapter = TypeAdapter(Dict[int, Coordinate4Corners])
        try:
            return adapter.validate_python(coerced_value, strict=True)
        except ValidationError:
            ...
        raise TypeError(
            f"Cannot handle type: {infer_hint(value)}: {value}; coerced to: {infer_hint(coerced_value)}: {coerced_value}"
        )

    @field_serializer("subheaders_within_text")
    def _subheader_serializer(self, subheaders_within_text: List[str]) -> str:
        """Serialize the subheaders within text to a string.

        Parameters
        ----------
            subheaders_within_text (List[str]): The subheaders within text.

        Returns
        -------
            str: The serialized subheaders within text.

        """
        return "; ".join(subheaders_within_text)

    @field_validator("subheaders_within_text", mode="before")
    def _subheader_validator(
        cls, value: Union[str, List[str]]
    ) -> List[str]:  # pylint: disable=no-self-argument
        """Validate and converts the subheaders within text.

        Parameters
        ----------
            value (Union[str, List[str]]): The subheaders within text.

        Returns
        -------
            List[str]: The validated subheaders within text.

        Raises
        ------
            TypeError: If the value cannot be converted to a list of strings.

        """
        adapter = TypeAdapter(List[str])
        try:
            return adapter.validate_python(value, strict=True)
        except ValidationError:
            ...
        if isinstance(value, str):
            return value.split("; ")
        else:
            raise TypeError(f"Cannot handle type: {type(value)}: {value}")

    @field_serializer("image_url")
    def _image_url_serializer(self, image_url: Optional[str]) -> str:
        """Serialize the image URL.

        Parameters
        ----------
            image_url (Optional[str]): The image URL.

        Returns
        -------
            str: The serialized image URL.

        """
        return image_url or ""

    @field_validator("image_url", mode="before")
    def _image_url_validator(cls, value: Optional[str]) -> Optional[str]:
        """Validate and returns the image URL.

        Parameters
        ----------
            value (Optional[str]): The image URL.

        Returns
        -------
            Optional[str]: The validated image URL.

        Raises
        ------
            TypeError: If the value is not a string.

        """
        if value is not None and not isinstance(value, str):
            raise TypeError(
                f"Expected a string for image_url, but got {type(value)}"
            )
        return value

    @classmethod
    def get_field_object_list(
        cls, 
        vector_dimension: int,
        custom_filter_fields: Optional[List[str]] = None,
        ) -> List[FieldType]:
        """Return a list of field objects for the search index.

        Parameters
        ----------
            index_name (str): The name of the search index.
            vector_dimension (int): The dimension of the vector.
            custom_filter_fields (Optional[List[str]]): User-Defined Filterable Text Fields.

        Returns:
            List[FieldType]: A list of field objects.

        Example Usage:
            fields = SearchIndexFileSectionChunkDocument.get_field_object_list()

        """
        fields = super().get_field_object_list(
            vector_dimension=vector_dimension,
            custom_filter_fields=custom_filter_fields,
        )
        added_fields = [
            SimpleField(
                name="other_pages",
                type=SearchFieldDataType.String,
                filterable=True,
            ),
            SimpleField(
                name="other_pages_content_coordinates",
                type=SearchFieldDataType.String,
            ),
            SearchableField(
                name="subheaders_within_text", type=SearchFieldDataType.String
            ),
            SimpleField(
                name="image_url",
                type=SearchFieldDataType.String,
            ),
        ]
        fields.extend(added_fields)
        return fields

    @classmethod
    def get_semantic_search_configuration(cls) -> SemanticSearch:
        """Return the semantic search configuration.

        Returns:
            SemanticSearch: The semantic search configuration.

        Example Usage:
            semantic_search = SearchIndexFileSectionChunkDocument.get_semantic_search_configuration()

        """
        assistant_semantic_config = SemanticConfiguration(
            name=cls.get_assistant_semantic_config_name(),
            prioritized_fields=SemanticPrioritizedFields(
                title_field=SemanticField(field_name="section_hierarchy"),
                content_fields=[
                    SemanticField(field_name="text"),
                ],
                keywords_fields=[
                    SemanticField(field_name="subheaders_within_text"),
                    SemanticField(field_name="data_enrichment"),
                ],
            ),
        )
        # else:
        semantic_config = SemanticConfiguration(
            name=cls.get_semantic_config_name(),
            prioritized_fields=SemanticPrioritizedFields(
                title_field=SemanticField(field_name="section_hierarchy"),
                content_fields=[
                    SemanticField(field_name="text"),
                ],
                keywords_fields=[
                    SemanticField(field_name="subheaders_within_text")
                ],
            ),
        )

        # Create the semantic settings with the configuration
        semantic_search = SemanticSearch(
            configurations=[semantic_config, assistant_semantic_config]
        )
        return semantic_search


class SearchIndexFileSummaryChunkDocument(SearchIndexFileChunkDocument):
    """Represents a summary chunk of a file with additional metadata.

    Attributes:
        short_summary (str): Shorter summary generated by LLM.
        data_enrichment (Optional[str]): Data enrichment extracted from the text.
        filename (str): The name of the file. (Inherited from SearchIndexFileChunkDocument)
        text (str): The text content of the document. (Inherited from AzureSearchIndexDocument)
        uuid (UUID4): The UUID of the document. (Inherited from AzureSearchIndexDocument)
        content_vector (List[float]): The content vector for the document. (Inherited from AzureSearchIndexDocument)
        search_result (AzureSearchIndexResultDynamicFields): The search result fields. (Inherited from AzureSearchIndexDocument)

    Methods:
        create_instance: Creates an instance of the class with the given parameters.
        get_field_object_list: Returns a list of field objects for the search index.
        get_semantic_search_configuration: Returns the semantic search configuration.
        get_vectorsearch_configuration: Returns the vector search configuration.
        generate_text_for_embedding: Generates text for embedding.
        emit_dict_for_user_file_upload_acs_search: Emits a dictionary for user file upload ACS search.

    """

    short_summary: str = Field(
        ...,
        description="Shorter summary generated by LLM",
    )
    data_enrichment: Optional[str] = Field(
        default=None,
        description="Data Enrichment extracted from text",
    )

    def __init__(self, *args: tuple[Any, ...], **kwargs: dict[str,Any]) -> None:
        """Initialize the SearchIndexFileSummaryChunkDocument instance.

        Parameters
        ----------
            args: Variable length argument list.
            kwargs: Arbitrary keyword arguments.

        """
        super().__init__(*args, **kwargs)

    @classmethod
    # @override
    def create_instance(
        cls,
        text: str,
        filename: str,
        short_summary: str,
        data_enrichment: Optional[str] = None,
        uuid: Optional[UUID4] = None,
        content_vector: Optional[List[float]] = None,
        score: Optional[float] = None,
        reranker_score: Optional[float] = None,
        highlights: Optional[Dict[str, List[str]]] = None,
        captions: Optional[List[QueryCaptionResult]] = None,
        custom_filter_fields: Optional[Dict[str, str]] = None,
    ) -> "SearchIndexFileSummaryChunkDocument":
        """Create an instance of SearchIndexFileSummaryChunkDocument.

        Parameters
        ----------
            text (str): The text content of the document.
            filename (str): The name of the file.
            short_summary (str): Shorter summary generated by LLM.
            data_enrichment (Optional[str]): Data enrichment extracted from the text.
            uuid (Optional[UUID4]): The UUID of the document.
            content_vector (Optional[List[float]]): The content vector for the document.
            score (Optional[float]): The score of the document.
            reranker_score (Optional[float]): The reranker score of the document.
            highlights (Optional[Dict[str, List[str]]]): Highlights in the document.
            captions (Optional[List[QueryCaptionResult]]): Captions in the document.
            custom_filter_fields (Optional[Dict[str, str]]): Custom string fields for the document. These are set as top level fields.

        Returns
        -------
            SearchIndexFileSummaryChunkDocument: An instance of the class.

        Example Usage:
            doc = SearchIndexFileSummaryChunkDocument.create_instance(
                text="Sample text",
                filename="sample.txt",
                short_summary="This is a short summary."
            )

        """
        search_result = AzureSearchIndexResultDynamicFields.create_instance(
            score=score,
            reranker_score=reranker_score,
            highlights=highlights,
            captions=captions,
        )
        inputs = {
            "text": text,
            "filename": filename,
            "short_summary": short_summary
        }
        optional_vars = {
            "data_enrichment": data_enrichment,
            "uuid": uuid,
            "content_vector": content_vector,
            "search_result": search_result,
            "custom_filter_fields": custom_filter_fields,
        }
        for varname, optvar in optional_vars.items():
            if optvar is not None:
                inputs[varname] = optvar

        return cls.model_validate(inputs)

    @classmethod
    def get_field_object_list(
        cls, 
        vector_dimension: int,
        custom_filter_fields: Optional[List[str]] = None,
    ) -> List[FieldType]:
        """Return a list of field objects for the search index.

        Parameters
        ----------
            index_name (str): The name of the search index.
            vector_dimension (int): The dimension of the vector.
            custom_filter_fields (Optional[List[str]]): User-Defined Filterable Text Fields.

        Returns:
            List[FieldType]: A list of field objects.

        Example Usage:
            fields = SearchIndexFileSummaryChunkDocument.get_field_object_list()

        """
        fields = super().get_field_object_list(
            vector_dimension=vector_dimension,
            custom_filter_fields=custom_filter_fields,
        )
        added_fields = [
            SearchableField(
                name="short_summary", type=SearchFieldDataType.String
            ),
            SearchableField(
                name="data_enrichment", type=SearchFieldDataType.String
            ),
        ]
        fields.extend(added_fields)
        return fields

    @classmethod
    def get_semantic_search_configuration(cls) -> SemanticSearch:
        """Return the semantic search configuration.

        Returns:
            SemanticSearch: The semantic search configuration.

        Example Usage:
            semantic_search = SearchIndexFileSummaryChunkDocument.get_semantic_search_configuration()

        """
        assistant_semantic_config = SemanticConfiguration(
            name=cls.get_assistant_semantic_config_name(),
            prioritized_fields=SemanticPrioritizedFields(
                title_field=SemanticField(field_name="filename"),
                content_fields=[
                    SemanticField(field_name="text"),
                    SemanticField(field_name="short_summary"),
                ],
                keywords_fields=[
                    SemanticField(field_name="data_enrichment"),
                ],
            ),
        )
        # else:
        semantic_config = SemanticConfiguration(
            name=cls.get_semantic_config_name(),
            prioritized_fields=SemanticPrioritizedFields(
                title_field=SemanticField(field_name="filename"),
                content_fields=[
                    SemanticField(field_name="text"),
                    SemanticField(field_name="short_summary"),
                ],
                keywords_fields=[
                    SemanticField(field_name="data_enrichment"),
                ],
            ),
        )

        # Create the semantic settings with the configuration
        semantic_search = SemanticSearch(
            configurations=[semantic_config, assistant_semantic_config]
        )
        return semantic_search

    @classmethod
    def get_vectorsearch_configuration(cls) -> VectorSearch:
        """Return the vector search configuration.

        Returns:
            VectorSearch: The vector search configuration.

        Example Usage:
            vector_search = SearchIndexFileSummaryChunkDocument.get_vectorsearch_configuration()

        """
        vector_search = VectorSearch(
            algorithms=[HnswAlgorithmConfiguration(name="auditChatHnsw")],
            profiles=[
                VectorSearchProfile(
                    name="auditChatHnswProfile",
                    algorithm_configuration_name="auditChatHnsw",
                )
            ],
        )
        return vector_search

    @staticmethod
    def get_semantic_config_name() -> str:
        """Return the semantic configuration name.

        Returns:
            str: The semantic configuration name.

        Example Usage:
            config_name = SearchIndexFileSummaryChunkDocument.get_semantic_config_name()

        """
        return "audit_chat_summary_semantic_config"

    @staticmethod
    def get_assistant_semantic_config_name() -> str:
        """Return the assistant semantic configuration name.

        Returns:
            str: The assistant semantic configuration name.

        Example Usage:
            config_name = SearchIndexFileSummaryChunkDocument.get_assistant_semantic_config_name()

        """
        return "audit_chat_summary_assistant_semantic_config"

    def generate_text_for_embedding(self) -> str:
        """Generate text for embedding.

        Returns:
            str: The generated text for embedding.

        Example Usage:
            text = doc.generate_text_for_embedding()

        """
        return f"{self.filename};\n{self.text}"

    def emit_dict_for_user_file_upload_acs_search(
        self, 
        keys: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Emit a dictionary for user file upload ACS search.

        Currently, this returns an empty dictionary.
        This document type is not expected to be used in that function.

        Parameters
        ----------
           keys (Optional[Dict[str, Any]]): Optional keys for the search.

        Returns
        -------
           Dict[str, Any]: The emitted dictionary.

        Example Usage:
           result = doc.emit_dict_for_user_file_upload_acs_search()

        """
        return {}
