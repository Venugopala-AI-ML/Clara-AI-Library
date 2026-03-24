package org.acme;

import java.net.URI;

import org.eclipse.microprofile.rest.client.RestClientBuilder;

public class RestClientFactory {

    public static DocumentIntelligenceService createClient(String baseUrl) {
        return RestClientBuilder.newBuilder()
                .baseUri(URI.create(baseUrl))
                .build(DocumentIntelligenceService.class);
    }
}