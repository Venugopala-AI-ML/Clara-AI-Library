"""Slim Analyze Result Data Model for Azure AI SDK."""
from azure.ai.documentintelligence.models import (
    AnalyzedDocument,
    AnalyzeOutputOption,
    AnalyzeResult,
    DocumentContentFormat,
    DocumentFigure,
    DocumentIntelligenceWarning,
    DocumentKeyValuePair,
    DocumentLanguage,
    DocumentPage,
    DocumentParagraph,
    DocumentSection,
    DocumentStyle,
    DocumentTable,
    StringIndexType,
)
from beartype.typing import List, Optional, Union
from pydantic import Field

from clara_ai.datamodels.pydantic.data_model import BaseClaraAiDataModel


class CustomAnalyzeResult(BaseClaraAiDataModel):
    """Smaller AnalyzeResult Data Model.
    
    Represents a slimmed-down version of the AnalyzeResult for use in the Azure AI SDK.
    This model is used to store the results of an analysis operation with minimal data.
    """

    # api_version: str = Field(
    #     ..., 
    #     title="API Version", 
    #     description="API version used to produce this result. Required."
    # )
    model_id: str = Field(
        ..., 
        title="Model ID", 
        description="Document model ID used to produce this result. Required."
    )
    # string_index_type: Union[str, StringIndexType] = Field(
    #     ..., 
    #     title="String index type", 
    #     description=(
    #         'Method used to compute string offset and length. Required. '
    #         'Known values are: "textElements", "unicodeCodePoint", '
    #         'and "utf16CodeUnit".'
    #     )
    # )
    # content_format: Optional[Union[str, DocumentContentFormat]] = Field(
    #     None,
    #     title="Content Format", 
    #     description=(
    #         'Format of the analyze result top-level content. '
    #         'Known values are: "text" and "markdown".'
    #     )
    # )
    # content: str = Field(
    #     ..., 
    #     title="Content", 
    #     description=(
    #         "Concatenate string representation of all textual and "
    #         "visual elements in reading order. Required."
    #     )
    # )
    # pages: List[DocumentPage] = Field(
    #     ..., 
    #     title="Analyzed Pages",
    #     description=(
    #         "Analyzed pages. Required."
    #     )
    # )
    paragraphs: Optional[List[DocumentParagraph]] = Field(
        None,
        title="Extracted paragraphs."
    )
    tables: Optional[List[DocumentTable]] = Field(
        None, 
        title="Extracted tables."
    )
    figures: Optional[List[DocumentFigure]] = Field(
        None, 
        title="Extracted figures."
    )
    sections: Optional[List[DocumentSection]] = Field(
        None, 
        title="Extracted sections."
    )
    # key_value_pairs: Optional[List[DocumentKeyValuePair]] = Field(
    #     None, 
    #     title="Extracted Key Value Pairs"
    # )
    # styles: Optional[List[DocumentStyle]] = Field(
    #     None, 
    #     title="Extracted font styles."
    # )
    # languages: Optional[List[DocumentLanguage]] = Field(
    #     None, 
    #     title="Detected languages."
    # )
    # documents: Optional[List[AnalyzedDocument]] = Field(
    #     None, 
    #     title="Extracted documents."
    # )
    # warnings: Optional[List[DocumentIntelligenceWarning]] = Field(
    #     None, 
    #     title="List of warnings encountered."
    # )

    @classmethod
    def from_analyze_result(
        cls, 
        analyze_result: AnalyzeResult
    ) -> "CustomAnalyzeResult":
        """Create an instance from a full AnalyzeResult."""
        return cls(
            # api_version=analyze_result.api_version,
            model_id=analyze_result.model_id,
            # string_index_type=analyze_result.string_index_type,
            # content_format=analyze_result.content_format,
            # content=analyze_result.content,
            # pages=analyze_result.pages,
            paragraphs=analyze_result.paragraphs,
            tables=analyze_result.tables,
            figures=analyze_result.figures,
            sections=analyze_result.sections,
            # key_value_pairs=analyze_result.key_value_pairs,
            # styles=analyze_result.styles,
            # languages=analyze_result.languages,
            # documents=analyze_result.documents,
            # warnings=analyze_result.warnings
        )


AnyAnalyzeResult = Union[
    AnalyzeResult,
    CustomAnalyzeResult,
]
