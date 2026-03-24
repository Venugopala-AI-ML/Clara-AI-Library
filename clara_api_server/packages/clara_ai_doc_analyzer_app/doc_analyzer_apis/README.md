# Document Analyzer — Module README

## Overview
This module `doc_analyzer_apis` implements the Document Analyzer microservice. It accepts requests to extract RDEs (Required Data Elements) from documents using either an LLM-based pipeline or Azure Content Understanding (ACU), and can generate Excel workpapers summarizing extracted data.

## Architecture (high-level)
The system is organized as layered components:

- Client (UI, CLI) → FastAPI app (`app.py`) → Middleware (`ApplicationMiddleware`) → Controller (`doc_analyzer_controller.py`) → Service (`DocAnalyzerService`) → Repositories & AI Engines → Storage (Azure Blob).

### Mermaid architecture diagram
```mermaid
flowchart TB
  subgraph Client
    A[Client / UI / curl]
  end
  subgraph API
    B[FastAPI app (app.py)\nincludes router doc_analyzer]
    C[ApplicationMiddleware]
  end
  subgraph Controller
    D[doc_analyzer_controller.py]
  end
  subgraph ServiceLayer
    E[DocAnalyzerService]
  end
  subgraph Repositories
    F[DocAnalyzerRepo (blob ops)]
    G[DocAnalyzerMasterRepo (master lists & prompts)]
  end
  subgraph AI
    H[AzureOpenAiApi (LLM)]
    I[AsyncAzureContentUnderstandingClient (ACU)]
  end
  subgraph Workpaper
    J[WorkPaperService -> Excel workbook generation]
  end
  subgraph Storage
    K[Azure Blob Storage: source PDFs, structured JSON, outputs]
  end

  A --> B --> C --> D --> E
  E --> F --> K
  E --> G --> K
  E --> H --> K
  E --> I --> K
  E --> J --> K

  subgraph RAG[Retrieval-Augmented Pattern]
    R1[master doc-type & prompt] --> E
    R2[document chunks] --> E
  end
  G --> R1
  F --> R2
```

## 3D Diagram (conceptual)
Visualize layers as depth stacks: front (Client) → API → Controller → Service → AI Engines & Repos → Storage at the back.

ASCII (simple):

     _________
    / Client  /|
   /_________/ |
   |  API    | |
   | Layer   | |
   |_________|/
   / Service /
  / Layer   /|
 /_________/ |
 | AI     |  |
 | Engines|  |
 |_______|  /
 / Storage /
/_/_______/_/

### How to read the 3D view
- Top/front box: Client (UI or caller).
- Middle stack: FastAPI entrypoint, middleware (auth, logging), controller.
- Core: `DocAnalyzerService` orchestrator; depth shows AI engines (LLM, ACU) and repositories (master data + blob I/O).
- Back layer: Azure Blob Storage (source PDFs, structured JSON, master-data, prompts, outputs).
- Side module: `WorkPaperService` produces Excel outputs and writes them back to blob.

## End-to-end flow (detailed)
1. Client calls `POST /doc-analyzer/api/v1/extract-rdes/{extraction_method}` with `RdeExtractionRequestDTO`.
2. `ApplicationMiddleware` assigns `X-Rest-Id`, logs request, validates token (unless ENV=local).
3. Controller (`doc_analyzer_controller.py`) creates `DocAnalyzerService` and schedules background task for extraction.
4. `DocAnalyzerService.validate_request()` validates DTO and selected RDE ids using master data.
5. For LLM path (`extract_rde_llm`):
   - a. Fetch structured document JSON from blob via `DocAnalyzerRepo.fetch_structured_doc_content_from_blob()`.
   - b. Fetch master doc-type list and stored LLM prompt via `DocAnalyzerMasterRepo`.
   - c. Convert structured doc to HTML pages and chunk by pages (`LLM_CALL_CHUNK_PAGES`).
   - d. Call `AzureOpenAiApi.async_get_open_ai_response(...)` per chunk (batched by `LLM_CALL_CHUNK_COUNT`).
   - e. Parse LLM JSON responses and map to `FieldRde`/`TableRde` objects; compute coordinates by matching element locators to `AnalyzeResult`.
   - f. Upload annotated JSON to output blob container and optionally send service-bus status updates.
6. For ACU path (`extract_rde_acu`):
   - a. Fetch raw PDF bytes and master list.
   - b. Call ACU analyzer via `AsyncAzureContentUnderstandingClient.begin_analyze()` and poll results.
   - c. Convert ACU field/table outputs to DTOs and upload annotated JSON to blob.
7. `generate-workpaper` endpoint aggregates annotated RDE JSONs and uses `WorkPaperService` to create Excel workbooks and save them to blob.

## RAG Implementation (where and how)
 - Retrieval sources used to ground LLM:
   - Master doc-type & RDE definitions: `DocAnalyzerMasterRepo.fetch_doc_type_elements_master_data()` (blob file `DOC_RDE_MASTER_LIST_FILE_NAME`).
   - LLM system prompt: `DocAnalyzerMasterRepo.fetch_llm_prompt()` (blob file `LLM_PROMPT_FILE_NAME`).
   - Document content (context): structured JSON produced by Document Intelligence (AnalyzeResult) fetched by `DocAnalyzerRepo.fetch_structured_doc_content_from_blob()`.
 - Retrieval happens concurrently in `DocAnalyzerService.extract_rde_llm()` via `asyncio.gather(...)`.
 - Augmentation: the prompt + document-type metadata + document chunk are combined into LLM messages (system + user) before calling `AzureOpenAiApi`.
 - Chunking: performed by `convert_di_result_to_html(...)` and controlled with `LLM_CALL_CHUNK_PAGES` and `LLM_CALL_CHUNK_COUNT`.
 - Mapping: LLM output JSON is parsed with `extract_json_string` and `_map_extracted_rdes` maps elements to ids and coordinates.
 - Coordinate mapping: `_get_paragraph_element_coordinates` and `_get_table_cell_coordinates` match content positions in `AnalyzeResult` and convert bounds with `convert_di_bounds_to_syncfusion_bounds` from `packages.clara_ai_sdk_azure`.

## Packages & modules (structure & responsibilities)
 - `doc_analyzer_apis/` (module)
   - `app.py` — FastAPI app and router
   - `main.py` — uvicorn runner
   - `middlewares/` — `ApplicationMiddleware` (auth, rest-id, logging)
   - `doc_analyzer/` — controller, service, repo, models
   - `utilities/` — `workpaper_service.py`, logging, response wrappers
   - `configs/` — `env_config.py` (env var-driven configs)
   - `acu_mgmt/` — ACU model management helpers
   - `common_data_models/`, `constants/` — shared constants and models

 - External local packages used
   - `packages.clara_ai_sdk_azure` — coordinate conversions & ACU helpers
   - `packages.clara_ai_sdk_openai` — `AzureOpenAiApi` wrapper for LLM calls
   - `packages.clara_ai_sdk_api_utils` — common API utils and exceptions
   - `clara_ai.azure.blob_storage` — `AsyncAzureContainerManager` for blob operations

## Config / Environment
 - Key env vars are defined/read in `doc_analyzer_apis/configs/env_config.py` (examples):
   - `OAUTH_CONFIG` — JSON for token validation
   - `MASTER_DATA_BLOB_ENDPOINT` — blob account URL for master data
   - `LLM_ENDPOINT`, `ACU_ENDPOINT` — service endpoints
   - `API_SERVICE_URL` — base route for endpoints
   - `DOC_RDE_MASTER_LIST_FILE_NAME`, `LLM_PROMPT_FILE_NAME`

## How to run (local)
Set required environment variables (example):

```powershell
$env:OAUTH_CONFIG='{"client_id":"...","tenant_id":"...","authority":"..."}'
$env:MASTER_DATA_BLOB_ENDPOINT='https://<account>.blob.core.windows.net'
$env:LLM_ENDPOINT='https://<openai-endpoint>'
python -m clara_api_server.packages.clara_ai_doc_analyzer_app.doc_analyzer_apis.main --port 5000
```

## README.md structure (recommended template)
Use this template for each package README to keep a consistent structure:

1. **Title** — short package name and purpose
2. **Overview** — 1–2 sentences
3. **Architecture (diagram)** — mermaid or ASCII
4. **Entry Points** — `main.py`, `app.py`
5. **APIs / Endpoints** — list and short description
6. **Flow** — numbered steps (request → middleware → controller → service → repo → AI → storage)
7. **RAG Details** — retrieval sources, chunking, prompt file
8. **Config / Env** — key vars and defaults
9. **Dependencies** — local packages and third-party libraries
10. **How to run** — commands
11. **Testing** — how to run tests
12. **Files to inspect** — key files with short descriptions
13. **Troubleshooting** — common issues and fixes
14. **Contributing / Notes**

## Files to inspect first
 - `doc_analyzer_controller.py` — endpoints and request handling
 - `doc_analyzer_service.py` — orchestration and extraction pipelines
 - `doc_analyzer_repo.py` — blob I/O and AnalyzeResult parsing
 - `workpaper_service.py` — excel generation

## Troubleshooting / Common gotchas
 - Missing master-data blob or prompt file → extraction validation fails.
 - LLM timeouts or partial responses → service logs exceptions; enable retries and increase `ASYNC_TASK_TIMEOUT`.
 - Authentication errors → ensure `OAUTH_CONFIG` and `Authorization` header are correct and `ENVIRONMENT` is set appropriately.

## Next steps
 - Optionally generate per-subpackage README files using the above template.
 - Optionally create sequence diagrams (PlantUML) for LLM and ACU flows.

---

If you want, I can now create README skeletons for `doc_analyzer/`, `utilities/`, and `acu_mgmt/` using this template, or generate a PlantUML sequence diagram for the `extract-rdes` flow.
