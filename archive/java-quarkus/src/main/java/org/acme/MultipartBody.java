package org.acme;
import org.jboss.resteasy.reactive.PartType;
import org.jboss.resteasy.reactive.multipart.FileUpload;

import jakarta.ws.rs.FormParam;

public class MultipartBody {
    @FormParam("file")
    @PartType("application/pdf")
    public FileUpload file;
    @FormParam("di_endpoint")
    public String diEndpoint;
    @FormParam("di_key")
    public String diKey;
}