"""Module provides classes and functions for handling Azure Search Index documents and their dynamic fields.

Important Classes:
- AzureSearchIndexResultDynamicFields: Represents dynamic fields in an Azure Search Index result.
- AzureSearchIndexDocument: Represents a document in an Azure Search Index.

Important Functions:
- assign_ids_to_documents: Assigns unique UUIDs to documents or chunks.

Example Usage:
    from clara_ai.datamodels.document_types.base_document import AzureSearchIndexDocument, assign_ids_to_documents

    doc = AzureSearchIndexDocument.create_instance(
        text="Sample text",
        uuid=None,
        content_vector=[0.1] * 1536,
        score=0.9,
        reranker_score=0.8,
        highlights={"field1": ["highlight1"]},
        captions=[QueryCaptionResult(text="caption")]
    )

    assign_ids_to_documents([doc])
"""

import abc
import json
import uuid

from azure.search.documents.indexes.models import (
    SearchableField,
    SearchField,
    SearchFieldDataType,
    SearchIndex,
    SemanticSearch,
    SimpleField,
    VectorSearch,
)
from azure.search.documents.models import QueryCaptionResult
from beartype.typing import Any, Dict, List, Optional, Union
from plum import dispatch, overload
from pydantic import (
    UUID4,
    Field,
    TypeAdapter,
    ValidationError,
    field_serializer,
    field_validator,
    model_validator,
)

from clara_ai.datamodels.pydantic.auditchat_model import AuditChatModel

__all__ = [
    "FieldType",
    "AzureSearchIndexResultDynamicFields",
    "AzureSearchIndexDocument",
    "assign_ids_to_documents",
]


FieldType = Union[SearchableField, SimpleField, SearchField]


class AzureSearchIndexResultDynamicFields(AuditChatModel):
    """Represents dynamic fields in an Azure Search Index result.

    Attributes:
        score (Optional[float]): A single float value representing the search score.
        reranker_score (Optional[float]): A single float value representing the reranker score.
        highlights (Optional[Dict[str, List[str]]]): A dictionary with lists of highlighted strings.
        captions (Optional[List[QueryCaptionResult]]): A list of semantic summary strings.

    Methods:
        create_instance: Creates an instance of AzureSearchIndexResultDynamicFields with optional parameters.

    Example Usage:
        result_fields = AzureSearchIndexResultDynamicFields.create_instance(
            score=0.9,
            reranker_score=0.8,
            highlights={"field1": ["highlight1"]},
            captions=[QueryCaptionResult(text="caption")]
        )

    """

    score: Optional[float] = Field(
        default=None, alias="@search.score"
    )  # A single float value
    reranker_score: Optional[float] = Field(
        default=None, alias="@search.reranker_score"
    )  # A single float value
    highlights: Optional[Dict[str, List[str]]] = Field(
        default=None, alias="@search.highlights"
    )  # Dict with lists of highlighted strings
    captions: Optional[List[QueryCaptionResult]] = Field(
        default=None, alias="@search.captions"
    )  # List of strings(semantic summaries)

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        """Initialize an instance of AzureSearchIndexResultDynamicFields.

        Parameters
        ----------
            *args: Variable length argument list.
            **kwargs: Arbitrary keyword arguments.

        Example Usage:
            result_fields = AzureSearchIndexResultDynamicFields(
                score=0.9,
                reranker_score=0.8,
                highlights={"field1": ["highlight1"]},
                captions=[QueryCaptionResult(text="caption")]
            )

        """
        super().__init__(*args, **kwargs)

    @classmethod
    def create_instance(
        cls,
        score: Optional[float] = None,
        reranker_score: Optional[float] = None,
        highlights: Optional[Dict[str, List[str]]] = None,
        captions: Optional[List[QueryCaptionResult]] = None,
    ) -> "Optional[AzureSearchIndexResultDynamicFields]":
        """Create an instance of AzureSearchIndexResultDynamicFields with optional parameters.

        Parameters
        ----------
            score (Optional[float]): The search score.
            reranker_score (Optional[float]): The reranker score.
            highlights (Optional[Dict[str, List[str]]]): Highlights dictionary.
            captions (Optional[List[QueryCaptionResult]]): List of captions.

        Returns
        -------
            Optional[AzureSearchIndexResultDynamicFields]: An instance of AzureSearchIndexResultDynamicFields or None.

        Example Usage:
            result_fields = AzureSearchIndexResultDynamicFields.create_instance(
                score=0.9,
                reranker_score=0.8,
                highlights={"field1": ["highlight1"]},
                captions=[QueryCaptionResult(text="caption")]
            )

        """
        if any(
            [
                score is not None,
                reranker_score is not None,
                highlights is not None,
                captions is not None,
            ]
        ):
            return cls(
                score=score,
                reranker_score=reranker_score,
                highlights=highlights,
                captions=captions,
            )
        else:
            return None


class AzureSearchIndexDocument(AuditChatModel):
    """Represents a document in an Azure Search Index.

    Attributes:
        search_result (Optional[AzureSearchIndexResultDynamicFields]): Dynamic fields in the search result.
        content_vector (Optional[List[float]]): Embedding vector with 1536 dimensions.
        uuid (Optional[UUID4]): Unique ID of the chunk.
        text (str): The text content of the document.

    Methods:
        create_instance: Creates an instance of AzureSearchIndexDocument with optional parameters.
        model_dump: Serializes the model to a dictionary.
        json: Serializes the model to JSON.
        id: Returns the UUID as a string.
        get_id_field_name: Returns the name of the ID field.
        embedding: Returns the embedding vector.
        get_embedding_field_name: Returns the name of the embedding field.
        content: Returns the text content.
        get_content_field_name: Returns the name of the content field.
        metadata: Returns metadata as a dictionary.
        generate_text_for_embedding: Abstract method to generate text for embedding.
        get_semantic_config_name: Abstract method to get the semantic configuration name.
        get_assistant_semantic_config_name: Abstract method to get the assistant semantic configuration name.
        emit_dict_for_user_file_upload_acs_search: Abstract method to emit a dictionary for user file upload ACS search.
        field_names: Returns a list of field names.
        get_field_object_list: Returns a list of field objects.
        get_semantic_search_configuration: Abstract method to get the semantic search configuration.
        get_vectorsearch_configuration: Abstract method to get the vector search configuration.
        get_searchindex_configuration: Returns the search index configuration.

    Example Usage:
        doc = AzureSearchIndexDocument.create_instance(
            text="Sample text",
            uuid=None,
            content_vector=[0.1] * 1536,
            score=0.9,
            reranker_score=0.8,
            highlights={"field1": ["highlight1"]},
            captions=[QueryCaptionResult(text="caption")]
        )

    """

    search_result: Optional[AzureSearchIndexResultDynamicFields] = Field(
        default=None
    )
    uuid: Optional[UUID4] = Field(
        default=None, description="Unique ID of the chunk"
    )
    text: str = Field(
        ...,
        description="",
    )
    custom_filter_fields: Optional[Dict[str, str]] = Field(
        default=None, description="User-Defined Searchable Text Fields"
    )
    content_vector: Optional[List[float]] = Field(
        default=None, description="Embedding Vector"
    )

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        """Initialize an instance of AzureSearchIndexDocument.

        Parameters
        ----------
            *args: Variable length argument list.
            **kwargs: Arbitrary keyword arguments.

        Example Usage:
            doc = AzureSearchIndexDocument(
                text="Sample text",
                uuid=None,
                content_vector=[0.1] * 1536,
                search_result=AzureSearchIndexResultDynamicFields(
                    score=0.9,
                    reranker_score=0.8,
                    highlights={"field1": ["highlight1"]},
                    captions=[QueryCaptionResult(text="caption")]
                )
            )

        """
        super().__init__(*args, **kwargs)

    @classmethod
    # @override
    def create_instance(
        cls,
        text: str,
        uuid: Optional[UUID4] = None,
        content_vector: Optional[List[float]] = None,
        score: Optional[float] = None,
        reranker_score: Optional[float] = None,
        highlights: Optional[Dict[str, List[str]]] = None,
        captions: Optional[List[QueryCaptionResult]] = None,
        custom_filter_fields: Optional[Dict[str, str]] = None,
    ) -> "AzureSearchIndexDocument":
        """Create an instance of AzureSearchIndexDocument with optional parameters.

        Parameters
        ----------
            text (str): The text content of the document.
            uuid (Optional[UUID4]): Unique ID of the chunk.
            content_vector (Optional[List[float]]): Embedding vector with 1536 dimensions.
            score (Optional[float]): The search score.
            reranker_score (Optional[float]): The reranker score.
            highlights (Optional[Dict[str, List[str]]]): Highlights dictionary.
            captions (Optional[List[QueryCaptionResult]]): List of captions.
            custom_filter_fields (Optional[Dict[str, str]]): User-Defined Filterable Text Fields.

        Returns
        -------
            AzureSearchIndexDocument: An instance of AzureSearchIndexDocument.

        Example Usage:
            doc = AzureSearchIndexDocument.create_instance(
                text="Sample text",
                uuid=None,
                content_vector=[0.1] * 1536,
                score=0.9,
                reranker_score=0.8,
                highlights={"field1": ["highlight1"]},
                captions=[QueryCaptionResult(text="caption")]
            )

        """
        search_result = AzureSearchIndexResultDynamicFields.create_instance(
            score=score,
            reranker_score=reranker_score,
            highlights=highlights,
            captions=captions,
        )
        inputs = {"text": text}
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

    @field_serializer("uuid")
    def _uuid_serializer(self, uuid: UUID4) -> str:
        """Serialize the UUID field to a string.

        Parameters
        ----------
            uuid (UUID4): The UUID to serialize.

        Returns
        -------
            str: The serialized UUID as a string.

        Example Usage:
            serialized_uuid = AzureSearchIndexDocument._uuid_serializer(uuid.UUID("123e4567-e89b-12d3-a456-426614174000"))

        """
        return str(uuid)

    @field_validator("uuid", mode="before")
    def _uuid_validator(
        cls, value: Optional[Union[str, UUID4]]
    ) -> UUID4:  # pylint: disable=no-self-argument
        """Validate and converts the UUID field.

        Parameters
        ----------
            value (Optional[Union[str, UUID4]]): The value to validate and convert.

        Returns
        -------
            UUID4: The validated and converted UUID.

        Raises
        ------
            TypeError: If the value cannot be handled.

        Example Usage:
            valid_uuid = AzureSearchIndexDocument._uuid_validator("123e4567-e89b-12d3-a456-426614174000")

        """
        adapter = TypeAdapter(Optional[UUID4])
        try:
            adapter.validate_python(value)
            return value
        except ValidationError:
            ...
        if isinstance(value, str):
            return uuid.UUID(value)
        else:
            raise TypeError(f"Cannot handle type: {type(value)}: {value}")

    @model_validator(mode="before")
    def populate_search_result(cls, values: Dict[str, Any]) -> Dict[str, Any]:
        """Populate the search_result attribute from the input values.

        Parameters
        ----------
            values (dict): The input values.

        Returns
        -------
            dict: The modified input values with the search_result attribute populated.

        Raises
        ------
            TypeError: If the input values are not a dictionary.

        Example Usage:
            values = {"@search.score": 0.9}
            updated_values = AzureSearchIndexDocument.populate_search_result(values)

        """
        if not isinstance(values, dict):
            raise TypeError(
                f"Expecting values to be dictionary, was: {type(values)} : {values}"
            )
        # Extract keys that belong to the `search_result` submodel
        search_result_data = {
            key: value
            for key, value in values.items()
            if key.startswith("@search.")
        }
        if len(search_result_data) > 0:
            # Remove those keys from the top-level input
            for key in search_result_data.keys():
                values.pop(key)
            # Initialize the `search_result` submodel
            values["search_result"] = AzureSearchIndexResultDynamicFields(
                **search_result_data
            )
        return values

    def model_dump(
        self, *args: tuple[Any, ...], **kwargs: dict[str, Any]
    ) -> Dict[str, Any]:
        """Serialize the model to a dictionary.

        Parameters
        ----------
            *args: Additional arguments.
            **kwargs: Additional keyword arguments.

        Returns
        -------
            dict: Serialized dictionary representation of the model.

        """
        exclude = kwargs.get("exclude")
        if (
            not exclude
        ):  # covers both "exclude not in kwargs" and "exclude is None"
            exclude = set()
        exclude.update({"search_result", "custom_filter_fields"})
        kwargs["exclude"] = exclude
        # Base serialization
        parent_dict = super().model_dump(*args, **kwargs)
        # Exclude `search_result` if its value is None
        search_result_was_excluded = "search_result" not in parent_dict
        if self.search_result is not None:
            search_result_data = self.search_result.model_dump(
                by_alias=True, exclude_none=True
            )
            if (
                search_result_data is not None
                and not search_result_was_excluded
            ):
                parent_dict.update(search_result_data)
        if self.custom_filter_fields is not None:
            parent_dict.update(self.custom_filter_fields)
        return parent_dict

    def model_dump_json(
        self, *args: tuple[Any, ...], **kwargs: dict[str, Any]
    ) -> str:
        """Serialize the model to JSON.

        Parameters
        ----------
            *args: Additional arguments.
            **kwargs: Additional keyword arguments.

        Returns
        -------
            str: JSON representation of the model.

        """
        exclude = kwargs.get("exclude")
        if (
            not exclude
        ):  # covers both "exclude not in kwargs" and "exclude is None"
            exclude = set()

        kwargs["exclude"] = exclude
        # Customize JSON serialization to exclude 'field_to_exclude' when it's None
        # Make sure exclude_none doesn't affect other fields
        json_result_init = super().model_dump_json(*args, **kwargs)
        reloaded_json: dict[str, Any] = json.loads(json_result_init)
        if self.search_result is not None:
            search_result_json = self.search_result.model_dump_json(
                exclude_none=False, by_alias=True
            )
            reloaded_search_result = json.load(search_result_json)
            reloaded_json.update(reloaded_search_result)
        if self.custom_filter_fields is not None:
            reloaded_json.update(self.custom_filter_fields)
        json_result = json.dumps(reloaded_json)
        return json_result

    @property
    def id(self) -> Optional[str]:
        """Returns the UUID as a string.

        Returns:
            Optional[str]: The UUID as a string.

        """
        if self.uuid is None:
            return None
        return str(self.uuid)

    @staticmethod
    def get_id_field_name() -> str:
        """Return the name of the ID field.

        Returns:
            str: The name of the ID field.

        """
        return "uuid"

    @property
    def embedding(self) -> Optional[List[float]]:
        """Returns the embedding vector.

        Returns:
            Optional[List[float]]: The embedding vector.

        """
        return self.content_vector

    @staticmethod
    def get_embedding_field_name() -> str:
        """Return the name of the embedding field.

        Returns:
            str: The name of the embedding field.

        """
        return "content_vector"

    @property
    def content(self) -> str:
        """Returns the text content.

        Returns:
            str: The text content.

        """
        return self.text

    @staticmethod
    def get_content_field_name() -> str:
        """Return the name of the content field.

        Returns:
            str: The name of the content field.

        """
        return "text"

    @property
    def metadata(self) -> Dict[str, Any]:
        """Returns metadata as a dictionary.

        Returns:
            Dict[str, Any]: Metadata dictionary.

        """
        result = {}
        exclusions = {
            self.get_id_field_name(),
            self.get_embedding_field_name(),
            self.get_content_field_name(),
        }
        for field_name, _ in self.__fields__.items():
            if field_name in exclusions:
                continue
            result[field_name] = getattr(self, field_name)
        return result

    @abc.abstractmethod
    def generate_text_for_embedding(self) -> str:
        """Abstract method to generate text for embedding.

        Must be implemented by subclasses.
        """
        ...

    @staticmethod
    @abc.abstractmethod
    def get_semantic_config_name() -> str:
        """Abstract method to get the semantic configuration name.

        Must be implemented by subclasses.
        """
        ...

    @staticmethod
    @abc.abstractmethod
    def get_assistant_semantic_config_name() -> str:
        """Abstract method to get the assistant semantic configuration name.

        Must be implemented by subclasses.
        """
        ...

    def __getitem__(self, key: str) -> Any:
        """Get the value of the specified attribute.

        Parameters
        ----------
            key (str): The attribute name.

        Returns
        -------
            Any: The value of the attribute.

        """
        return getattr(self, key)

    def __setitem__(self, key: str, value: Any) -> None:
        """Set the value of the specified attribute.

        Parameters
        ----------
            key (str): The attribute name.
            value (Any): The value to set.

        """
        return setattr(self, key, value)

    @classmethod
    def field_names(cls, extra_only: bool = False) -> List[str]:
        """Return a list of field names.

        Parameters
        ----------
            extra_only (bool): If True, only extra fields are returned.

        Returns
        -------
            List[str]: List of field names.

        """
        result = []
        if extra_only:
            exclusions = {
                cls.get_id_field_name(),
                cls.get_embedding_field_name(),
                cls.get_content_field_name(),
            }
        else:
            exclusions = set()
        for fn in cls.model_fields.keys():
            if fn not in exclusions:
                result.append(fn)
        return result

    @classmethod
    def get_field_object_list(
        cls,
        vector_dimension: int,
        custom_filter_fields: Optional[List[str]] = None,
    ) -> List[FieldType]:
        """Return a list of field objects.

        Returns:
            List[FieldType]: List of field objects.

        """
        fields = [
            SimpleField(
                name="uuid",
                type=SearchFieldDataType.String,
                key=True,
                sortable=True,
                filterable=True,
                facetable=True,
            ),
            SearchableField(name="text", type=SearchFieldDataType.String),
            SearchField(
                name="content_vector",
                type=SearchFieldDataType.Collection(
                    SearchFieldDataType.Single
                ),
                searchable=True,
                vector_search_dimensions=vector_dimension,
                vector_search_profile_name="auditChatHnswProfile",
            ),
        ]
        if custom_filter_fields is not None:
            for field in custom_filter_fields:
                fields.append(
                    SimpleField(
                        name=field,
                        type=SearchFieldDataType.String,
                        searchable=False,
                        filterable=True,
                    )
                )
        return fields

    @staticmethod
    @abc.abstractmethod
    def get_semantic_search_configuration() -> SemanticSearch:
        """Abstract method to get the semantic search configuration.

        Must be implemented by subclasses.
        """
        ...

    @staticmethod
    @abc.abstractmethod
    def get_vectorsearch_configuration() -> VectorSearch:
        """Abstract method to get the vector search configuration.

        Must be implemented by subclasses.
        """
        ...

    @classmethod
    def get_searchindex_configuration(
        cls,
        index_name: str,
        vector_dimension: int,
        custom_filter_fields: Optional[List[str]] = None,  # noqa: F841
    ) -> SearchIndex:
        """Return the search index configuration.

        Parameters
        ----------
            index_name (str): The name of the search index.
            vector_dimension (int): The dimension of the vector.
            custom_filter_fields (Optional[List[str]]): User-Defined Filterable Text Fields.

        Returns
        -------
            SearchIndex: The search index configuration.

        """
        search_index = SearchIndex(
            name=index_name,
            fields=cls.get_field_object_list(
                vector_dimension, custom_filter_fields=custom_filter_fields
            ),
            vector_search=cls.get_vectorsearch_configuration(),
            semantic_search=cls.get_semantic_search_configuration(),
        )
        return search_index

    @abc.abstractmethod
    def emit_dict_for_user_file_upload_acs_search(
        self, keys: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Abstract method to emit a dictionary for user file upload ACS search.

        Must be implemented by subclasses.
        """
        ...


@overload
def assign_ids_to_documents(chunks: List[Dict[str, Any]]) -> None:
    """Assign unique UUIDs to a list of document chunks represented as dictionaries.

    Parameters
    ----------
        chunks (List[Dict[str, Any]]): List of document chunks.

    Example Usage:
        chunks = [{'text': 'sample text'}]
        assign_ids_to_documents(chunks)

    """
    used_ids = set()

    def get_unique_id() -> uuid.UUID:
        new_id = uuid.uuid4()
        while new_id in used_ids:
            new_id = uuid.uuid4()
        used_ids.add(new_id)
        return new_id

    for chunk in chunks:
        chunk["uuid"] = get_unique_id()


@overload
def assign_ids_to_documents(
    chunks: List[AzureSearchIndexDocument],
) -> None:  # noqa: F811
    """Assign unique UUIDs to a list of AzureSearchIndexDocument instances.

    Parameters
    ----------
        chunks (List[AzureSearchIndexDocument]): List of AzureSearchIndexDocument instances.

    Example Usage:
        docs = [AzureSearchIndexDocument.create_instance(text='sample text')]
        assign_ids_to_documents(docs)

    """
    used_ids = set()

    def get_unique_id() -> uuid.UUID:
        new_id = uuid.uuid4()
        while new_id in used_ids:
            new_id = uuid.uuid4()
        used_ids.add(new_id)
        return new_id

    for chunk in chunks:
        chunk.uuid = get_unique_id()


@dispatch
def assign_ids_to_documents(chunks: Any) -> None:  # noqa: F811
    """Register all overloads with plum-dispatch.

    Parameters
    ----------
        chunks: The chunks to assign IDs to.

    """
    pass


@dispatch(precedence=-1)
def assign_ids_to_documents(chunks: Optional[Any]) -> None:  # noqa: F811
    """Assign IDs to documents. Default implementation.

    Parameters
    ----------
        chunks (Optional[Any]): The chunks to assign IDs to.

    Raises
    ------
        NotImplementedError: If the type is not handled by this function yet.

    """
    raise NotImplementedError("This type is not handled by this function yet")
