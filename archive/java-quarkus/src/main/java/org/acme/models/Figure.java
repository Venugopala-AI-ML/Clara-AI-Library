package org.acme.models;

import java.util.Optional;

public record Figure(
    String id,
    Span[] spans,
    Optional<BoundingRegion[]> boundingRegions,
    Optional<String[]> elements
){}