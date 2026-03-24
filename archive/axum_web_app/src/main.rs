use axum::{
    extract::Multipart,
    http::StatusCode,
    response::IntoResponse,
    routing::post,
    Router,
};
use serde_json::json;
use tower::ServiceBuilder;
use tracing_subscriber::{layer::SubscriberExt, util::SubscriberInitExt};

mod content_extraction_service;
use content_extraction_service::extract_essentials;


async fn extract_content_handler(
    // State(state): State<Arc<AppState>>,
    mut multipart: Multipart,
) -> impl IntoResponse {
    let mut file_bytes = Vec::new();
    let mut di_endpoint = String::new();
    let mut di_key = String::new();
    let mut file_name = String::new();

    while let Some(field) = multipart.next_field().await.unwrap() {
        let name = field.name().unwrap_or_default();

        match name {
            "file" => {
                file_name = field
                    .file_name()
                    .unwrap_or("file.pdf")
                    .to_string();
                if !file_name.ends_with(".pdf") {
                    return (StatusCode::BAD_REQUEST, "Invalid file type".to_owned()).into_response();
                }
                file_bytes = field.bytes().await.unwrap().to_vec();
            }
            "di_endpoint" => {
                di_endpoint = field.text().await.unwrap();
            }
            "di_key" => {
                di_key = field.text().await.unwrap();
            }
            _ => {}
        }
    }

    match extract_essentials(di_endpoint, di_key, file_bytes, file_name).await {
        Ok(Some(res)) => (StatusCode::OK, axum::response::Json(json!(res))).into_response(),
        Ok(None) => (StatusCode::INTERNAL_SERVER_ERROR, "No response".to_owned()).into_response(),
        Err(err) => (StatusCode::INTERNAL_SERVER_ERROR, err.to_string()).into_response(),
    }
}

#[tokio::main]
async fn main() {
    tracing_subscriber::registry()
        .with(tracing_subscriber::fmt::layer())
        .init();

    let max_file_size = 100 * 1024 * 1024; // 100 MB in bytes
    let app = Router::new()
        .route("/get-di-result/rust", post(extract_content_handler))
        .layer(ServiceBuilder::new()
            .layer(tower_http::trace::TraceLayer::new_for_http())
            .layer(tower_http::limit::RequestBodyLimitLayer::new(max_file_size))
        );

    // axum::serve::bind(&"0.0.0.0:5000".parse().unwrap())
    //     .serve(app.into_make_service())
    //     .await
    //     .unwrap();
    let listener = tokio::net::TcpListener::bind("0.0.0.0:5000").await.unwrap();
    axum::serve(listener, app).await.unwrap();
}