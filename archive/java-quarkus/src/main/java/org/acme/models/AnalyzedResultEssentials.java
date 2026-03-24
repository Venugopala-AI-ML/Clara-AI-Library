package org.acme.models;

import java.util.Optional;

public record AnalyzedResultEssentials(
    String modelId,
    Optional<Table[]> tables,
    Optional<Paragraph[]> paragraphs,
    Optional<Section[]> sections,
    Optional<Figure[]> figures
){}