package org.acme.models;

import java.util.Optional;

public record Footnote(
    String content,
    Span[] spans,
    Optional<BoundingRegion[]> boundingRegions,
    Optional<String[]> elements
){}