package org.acme.models;

import java.util.Optional;

public record Cell(
    int rowIndex,
    int columnIndex,
    String content,
    Span[] spans,
    Optional<BoundingRegion[]> boundingRegions,
    Optional<String[]> elements,
    Optional<Integer> rowSpan,
    Optional<Integer> columnSpan,
    String kind
){}