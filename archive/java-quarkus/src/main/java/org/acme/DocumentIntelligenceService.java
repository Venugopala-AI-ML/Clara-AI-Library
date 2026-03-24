package org.acme;

import org.eclipse.microprofile.rest.client.inject.RegisterRestClient;
import org.jboss.resteasy.reactive.multipart.FileUpload;

import jakarta.ws.rs.Consumes;
import jakarta.ws.rs.FormParam;
import jakarta.ws.rs.GET;
import jakarta.ws.rs.HeaderParam;
import jakarta.ws.rs.POST;
import jakarta.ws.rs.Produces;
import jakarta.ws.rs.core.MediaType;
import jakarta.ws.rs.core.Response;

@RegisterRestClient
public interface DocumentIntelligenceService {

    @POST
    @Consumes(MediaType.MULTIPART_FORM_DATA)
    Response sendFile(@HeaderParam("Ocp-Apim-Subscription-Key") String diKey,
            @FormParam("file") FileUpload file);

    @GET
    @Produces(MediaType.APPLICATION_JSON)
    Response pollOperation(@HeaderParam("Ocp-Apim-Subscription-Key") String diKey);
}