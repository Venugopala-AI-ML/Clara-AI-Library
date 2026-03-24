package org.acme;

import jakarta.ws.rs.Consumes;
import jakarta.ws.rs.GET;
import jakarta.ws.rs.POST;
import jakarta.ws.rs.Path;
import jakarta.ws.rs.Produces;
import jakarta.ws.rs.WebApplicationException;
import jakarta.ws.rs.core.MediaType;
import jakarta.ws.rs.core.Response;

import org.acme.models.AnalyzedResultStatus;

@Path("/")
public class DocumentIntelligenceResource {

    @GET
    @Path("/chatgpt/api/health")
    @Produces(MediaType.TEXT_PLAIN)
    public Response getHealthStatus(){
        return Response.ok("Ok!").build();
    }

    @POST
    @Path("/get-di-result/java")
    @Consumes(MediaType.MULTIPART_FORM_DATA)
    @Produces(MediaType.APPLICATION_JSON)
    public Response getDIResult(
            MultipartBody multipartFormReq) {

        DocumentIntelligenceService documentIntelligenceService = RestClientFactory
                .createClient(multipartFormReq.diEndpoint);

        try {
            Response response = null;
            try{
                response = documentIntelligenceService.sendFile(
                    multipartFormReq.diKey, multipartFormReq.file);
            }
            catch (WebApplicationException e){
                String resText = e.getResponse().readEntity(String.class);
                System.out.println(resText);
                e.printStackTrace();
                return Response.status(e.getResponse().getStatus()).entity(resText).build();
            }
            if (response.getStatus() >= 400) {
                return Response.status(response.getStatus()).entity(response.readEntity(String.class)).build();
            }

            String operationLocation = response.getHeaderString("operation-location");
            if (operationLocation == null || operationLocation.isEmpty()) {
                return Response.status(Response.Status.INTERNAL_SERVER_ERROR)
                        .entity("Operation location not found in response headers").build();
            }

            documentIntelligenceService = RestClientFactory.createClient(operationLocation);

            long timeoutMillis = 120000;
            long pollingIntervalMillis = 5000;
            long startTime = System.currentTimeMillis();

            while ((System.currentTimeMillis() - startTime) < timeoutMillis) {
                Response pollResponse = documentIntelligenceService.pollOperation(multipartFormReq.diKey);
                if (pollResponse.getStatus() >= 400) {
                    return Response.status(pollResponse.getStatus()).entity(pollResponse.readEntity(String.class))
                            .build();
                }

                AnalyzedResultStatus resJson = pollResponse.readEntity(AnalyzedResultStatus.class);
                String status = resJson.status();

                if ("succeeded".equals(status)) {
                    return Response.ok(resJson.analyzeResult().get()).build();
                } else if ("failed".equals(status)) {
                    return Response.status(Response.Status.INTERNAL_SERVER_ERROR)
                            .entity("Request failed. Reason: " + resJson).build();
                }

                Thread.sleep(pollingIntervalMillis);
            }

            return Response.status(Response.Status.INTERNAL_SERVER_ERROR).entity("Operation timed out").build();
        } catch (InterruptedException e) {
            return Response.status(Response.Status.INTERNAL_SERVER_ERROR).entity(e.getMessage()).build();
        }
    }
}