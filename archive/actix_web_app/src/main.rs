mod content_extraction_service;
use actix_multipart::form::{MultipartForm, tempfile::TempFile, text::Text};
use actix_web::middleware::Logger;
use actix_web::{post, get};
use actix_web::{App, HttpResponse, HttpServer, Responder};
use std::fs;

use content_extraction_service::extract_essentials;
use reqwest::Client;
use std::sync::Arc;

#[derive(MultipartForm)]
struct DocIntelModel {
    #[multipart(limit = "100MB")]
    file: TempFile,
    di_endpoint: Text<String>,
    di_key: Text<String>,
}

#[post("/get-di-result/rust")]
async fn extract_content_handler(
    doc_intel_req: MultipartForm<DocIntelModel>,
    client: actix_web::web::Data<Arc<Client>>) -> impl Responder {
    let check_name: String = doc_intel_req
        .file
        .file_name
        .clone()
        .unwrap_or_else(|| "null".to_owned());
    if !check_name.ends_with(".pdf") {
        return HttpResponse::BadRequest().body("Invalid file type".to_owned());
    }

    let file_path = doc_intel_req.file.file.path().to_string_lossy().to_string();

    let file = match fs::read(&file_path) {
        Ok(f) => f,
        Err(_) => return HttpResponse::InternalServerError().body("Failed to read file"),
    };

    let file_name = doc_intel_req
        .file
        .file_name
        .clone()
        .unwrap_or_else(|| "file.pdf".to_owned());

    let _ = std::fs::remove_file(file_path);

    match extract_essentials(client.get_ref().clone(), doc_intel_req.di_endpoint.to_string(), 
            doc_intel_req.di_key.to_string(), file, file_name).await{
        Ok(Some(res)) =>  HttpResponse::Ok()
                                    .json(res),
        Ok(None) =>  HttpResponse::InternalServerError().body("No response"),
        Err(err) => HttpResponse::InternalServerError().body(err.to_string())
    }
}

#[get("/chatgpt/api/health")]
async fn health_check_handler() -> impl Responder{
    return HttpResponse::Ok().body("Ok!")
}

#[actix_web::main]
async fn main() -> std::io::Result<()> {
    let client = Arc::new(Client::new());
    HttpServer::new(move || {
        App::new()
            .wrap(Logger::default())
            .app_data(actix_web::web::Data::new(client.clone()))
            .service(extract_content_handler)
            .service(health_check_handler)
    })
    .bind("0.0.0.0:5000")?
    .run()
    .await
}
