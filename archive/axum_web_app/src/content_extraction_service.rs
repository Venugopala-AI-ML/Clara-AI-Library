#![allow(non_snake_case)]

use reqwest::Client;
use std::time::Duration;

use serde::{Deserialize, Serialize};

#[derive(Deserialize, Serialize)]
struct Span {
    offset: u32,
    length: u32,
}

#[derive(Deserialize, Serialize)]
struct BoundingRegion {
    pageNumber: u32,
    polygon: Vec<f32>,
}

#[derive(Deserialize, Serialize)]
struct Paragraph {
    spans: Vec<Span>,
    content: String,
    boundingRegions: Option<Vec<BoundingRegion>>,
    role: Option<String>,
}

#[derive(Deserialize, Serialize)]
struct Cell {
    rowIndex: u32,
    columnIndex: u32,
    content: String,
    spans: Vec<Span>,
    boundingRegions: Option<Vec<BoundingRegion>>,
    elements: Option<Vec<String>>,
    rowSpan: Option<u32>,
    columnSpan: Option<u32>,
    kind: Option<String>,
}

#[derive(Deserialize, Serialize)]
struct Caption {
    content: String,
    spans: Vec<Span>,
    boundingRegions: Option<Vec<BoundingRegion>>,
    elements: Option<Vec<String>>,
}

#[derive(Deserialize, Serialize)]
struct Footnote {
    content: String,
    spans: Vec<Span>,
    boundingRegions: Option<Vec<BoundingRegion>>,
    elements: Option<Vec<String>>,
}

#[derive(Deserialize, Serialize)]
struct Table {
    rowCount: u32,
    columnCount: u32,
    cells: Vec<Cell>,
    spans: Vec<Span>,
    boundingRegions: Option<Vec<BoundingRegion>>,
    caption: Option<Caption>,
    footnotes: Option<Vec<Footnote>>,
}

#[derive(Deserialize, Serialize)]
struct Figure {
    id: String,
    spans: Vec<Span>,
    boundingRegions: Option<Vec<BoundingRegion>>,
    elements: Option<Vec<String>>,
}

#[derive(Deserialize, Serialize)]
struct Section {
    spans: Vec<Span>,
    elements: Option<Vec<String>>,
}

#[derive(Deserialize, Serialize)]
pub struct AnalyzedResultEssentials {
    modelId: String,
    tables: Option<Vec<Table>>,
    paragraphs: Option<Vec<Paragraph>>,
    sections: Option<Vec<Section>>,
    figures: Option<Vec<Figure>>,
}

#[derive(Deserialize, Serialize)]
pub struct AnalyzedResultStatus {
    status: String,
    analyzeResult: Option<AnalyzedResultEssentials>,
}

pub async fn extract_essentials(di_endpoint: String, di_key: String, file_bytes: Vec<u8>, file_name: String) -> Result<Option<AnalyzedResultEssentials>, String>{
    let client = Client::new();
    let file_part = reqwest::multipart::Part::bytes(file_bytes)
        .file_name(
            file_name,
        )
        .mime_str("application/pdf")
        .unwrap();
    let form = reqwest::multipart::Form::new().part("file", file_part);

    let response = client
        .post(&di_endpoint)
        .header(
            "Ocp-Apim-Subscription-Key",
            &di_key,
        )
        .multipart(form)
        .send()
        .await;

    match response {
        Ok(resp) => {
            // let status: StatusCode = resp.status();
            if let Some(op_location) = resp.headers().get("Operation-Location") {
                let op_url = op_location.to_str().unwrap_or_default();
                // Polling loop with a timeout
                let mut poll_resp;
                let mut attempts = 0;
                loop {
                    if attempts >= 270 {
                        // Limit the number of attempts
                        return Err("Polling timeout".to_string());
                    }
                    poll_resp = client
                        .get(op_url)
                        .header(
                            "Ocp-Apim-Subscription-Key",
                            &di_key,
                        )
                        .send()
                        .await;
                    match poll_resp {
                        Ok(r) => {
                            let body = r.text().await.unwrap_or_default();
                            if body.contains("\"status\":\"succeeded\"")
                                || body.contains("\"status\":\"failed\"")
                            {
                                let json_value: AnalyzedResultStatus = match serde_json::from_str(&body) {
                                    Ok(val) => val,
                                    Err(_) => {
                                        return Err("Invalid JSON from API".to_string());
                                    }
                                };
                                return Ok(json_value.analyzeResult);
                            }
                        }
                        Err(_) => {
                            return Err("Polling failed".to_string());
                        }
                    }
                    attempts += 1;
                    tokio::time::sleep(Duration::from_secs(5)).await;
                }
            } else {
                // No Operation-Location header, just return the response
                let response_text = resp
                    .text()
                    .await
                    .unwrap_or_else(|_| "Error reading response".to_string());
                Err(response_text)
            }
        }
        Err(_) => {
            Err("Error calling document intelligence API".to_string())
        }
    }
}