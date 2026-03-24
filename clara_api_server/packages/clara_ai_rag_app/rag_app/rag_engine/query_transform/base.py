from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum

from beartype.typing import Any, Dict, List, Optional, Tuple

from clara_ai.openai.openai_utils import AzureOpenAiApi


@dataclass
class QueryBundle:
    """Class to bundle query information.

    Attributes:
        query_str (str): The query string.
        custom_embedding_strs (Optional[List[str]]): Optional list of custom embedding strings.
        custom_metadata (Optional[Dict[str, Any]]): Optional dictionary of custom metadata.

    """

    query_str: str
    custom_embedding_strs: Optional[List[str]] = None
    custom_metadata: Optional[Dict[str, Any]] = None


@dataclass
class SearchResult:
    """Class to store search results with their scores.

    Attributes:
        content (str): The content of the search result.
        score (float): The score of the search result.
        metadata (Optional[Dict[str, Any]], optional): Additional metadata associated with the search result.

    """

    content: str
    score: float
    metadata: Optional[Dict[str, Any]] = None


class QueryResponse:
    """Enhanced query response class to support synthesis.

    Attributes:
        response (str): The synthesized response to the query.
        source_nodes (List[SearchResult]): The list of source nodes associated with the response.
        metadata (Optional[Dict[str, Any]]): Additional metadata for the response.
        sub_responses (Optional[List[Tuple[str, str]]]): List of question-answer pairs for sub-responses.

    """

    def __init__(
        self,
        response: str,
        source_nodes: List[SearchResult],
        metadata: Optional[Dict[str, Any]] = None,
        sub_responses: Optional[List[Tuple[str, str]]] = None,
    ):
        self.response = response
        self.source_nodes = source_nodes
        self.metadata = metadata or {}
        self.sub_responses = sub_responses or []

    def __str__(self) -> str:
        """Returns the synthesized response as a string."""
        return self.response


class BaseQueryEngine(ABC):
    """Abstract base class for query engines."""

    def __init__(self, callback_manager: Optional[Any] = None):
        """Initialize the BaseQueryEngine.

        Args:
            callback_manager (Optional[Any]): An optional callback manager object.

        """
        self.callback_manager = callback_manager

    @abstractmethod
    async def query(self, query_bundle: QueryBundle) -> QueryResponse:
        """Execute a query and return the results.

        Args:
            query_bundle (QueryBundle): The query bundle containing the query details.

        Returns:
            QueryResponse: The response containing the query results.

        """
        pass


class ResponseMode(str, Enum):
    """Enum class to represent available response synthesis modes.

    Attributes:
        ACCUMULATE (str): Mode to accumulate multiple responses.
        COMPACT (str): Mode to compact multiple responses.
        SUMMARIZE (str): Mode to summarize multiple responses.

    """

    ACCUMULATE = "accumulate"  # Accumulate multiple responses
    COMPACT = "compact"  # Compact multiple responses
    SUMMARIZE = "summarize"  # Summarize multiple responses


class BaseSynthesizer(ABC):
    """Base class for response synthesizers."""

    def __init__(
        self,
        openai_client: AzureOpenAiApi,
        prompt_template: Optional[str] = None,
        **kwargs: Any,
    ):
        """Initialize the BaseSynthesizer.

        Args:
            openai_client (AzureOpenAiApi): The OpenAI client used for text synthesis.
            prompt_template (Optional[str]): The template for generating prompts. Defaults to None.
            **kwargs (Any): Additional keyword arguments.

        """
        self.openai_client = openai_client
        self.prompt_template = prompt_template
        self.kwargs = kwargs

    @abstractmethod
    async def synthesize(
        self,
        query: QueryBundle,
        responses: List[Tuple[str, str]],
        **kwargs: Any,
    ) -> str:
        """Synthesize a final response from multiple sub-responses.

        Args:
            query (QueryBundle): The query bundle containing the input query.
            responses (List[Tuple[str, str]]): List of (question, answer) pairs.
            **kwargs (Any): Additional keyword arguments.

        Returns:
            str: The synthesized final response.

        """
        pass


class BaseQueryTransform(ABC):
    """Abstract base class for query transformations.

    This class serves as the base for all query transformation classes. It is an abstract class that defines the
    interface for transforming a query bundle using provided metadata.

    Attributes:
        None

    Methods:
        transform: Transform a query bundle using provided metadata.

    """

    @abstractmethod
    async def transform(
        self, query_bundle: QueryBundle, metadata: Dict[str, Any]
    ) -> QueryBundle:
        """Transform a query bundle using provided metadata.

        This method takes a query bundle and metadata as input and performs the necessary transformations on the
        query bundle based on the provided metadata. The transformed query bundle is then returned.

        Args:
            query_bundle (QueryBundle): The query bundle to be transformed.
            metadata (Dict[str, Any]): The metadata used for transformation.

        Returns:
            QueryBundle: The transformed query bundle.

        """
        pass
