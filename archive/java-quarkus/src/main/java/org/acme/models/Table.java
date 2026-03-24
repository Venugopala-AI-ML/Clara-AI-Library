package org.acme.models;

import java.util.Optional;

public record Table(
    int rowCount,
    int columnCount,
    Cell[] cells,
    Span[] spans,
    Optional<BoundingRegion[]> boundingRegions,
    Optional<Caption> caption,
    Optional<Footnote[]> footnotes
){}