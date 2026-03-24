package org.acme.models;

import java.util.Optional;

public record Section(
    Span[] spans,
    Optional<String[]> elements
){}