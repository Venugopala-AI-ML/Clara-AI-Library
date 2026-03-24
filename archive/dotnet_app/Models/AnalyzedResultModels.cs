namespace dotnet_app.Models;


public record struct Span(int offset, int length);

public record struct BoundingRegion(int pageNumber, float[] polygon);

public record Paragraph(
    Span[] spans,
    string content,
    BoundingRegion[]? boundingRegions = null,
    string? role = null
);

public record Cell(
    int rowIndex,
    int columnIndex,
    string content,
    Span[] spans,
    BoundingRegion[]? boundingRegions = null,
    string[]? elements = null,
    int? rowSpan = null,
    int? columnSpan = null,
    string? kind = null
);

public record Caption(
    string content,
    Span[] spans,
    BoundingRegion[]? boundingRegions = null,
    string[]? elements = null
);

public record Footnote(
    string content,
    Span[] spans,
    BoundingRegion[]? boundingRegions = null,
    string[]? elements = null
);

public record Table(
    int rowCount,
    int columnCount,
    Cell[] cells,
    Span[] spans,
    BoundingRegion[]? boundingRegions = null,
    Caption? caption = null,
    Footnote[]? footnotes = null
);

public record Figure(
    string id,
    Span[] spans,
    BoundingRegion[]? boundingRegions = null,
    string[]? elements = null
);

public record Section(
    Span[] spans,
    string[]? elements = null
);

public record AnalyzedResultEssentials(
    string modelId,
    Table[]? tables = null,
    Paragraph[]? paragraphs = null,
    Section[]? sections = null,
    Figure[]? figures = null
);

public record AnalyzedResultStatus(
    string status,
    AnalyzedResultEssentials? analyzeResult = null
);