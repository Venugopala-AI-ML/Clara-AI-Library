package org.acme.models;

import java.util.Optional;

public record AnalyzedResultStatus(
    String status,
    Optional<AnalyzedResultEssentials> analyzeResult
){}