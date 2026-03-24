package org.acme.models;

import java.util.Optional;

public record Paragraph(
    Span[] spans,
    String content,
    Optional<BoundingRegion[]> boundingRegions,
    String role
){}