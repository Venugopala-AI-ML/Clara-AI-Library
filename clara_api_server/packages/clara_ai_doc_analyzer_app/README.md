**Overview**: This package implements the Document Analyzer service used to extract RDEs (required data elements) from documents. It exposes a FastAPI application, orchestrates extraction via LLM (Azure OpenAI) or ACU (Azure Content Understanding), and generates workpapers (Excel) to store results.

**Architecture**
- **API**: [clara_api_server/packages/clara_ai_doc_analyzer_app/doc_analyzer_apis/app.py](clara_api_server/packages/clara_ai_doc_analyzer_app/doc_analyzer_apis/app.py#L1)
- **Entry point**: [main.py](clara_api_server/packages/clara_ai_doc_analyzer_app/doc_analyzer_apis/main.py#L1)
- **Router**: `doc_analyzer` router defined in [doc_analyzer_controller.py](clara_api_server/packages/clara_ai_doc_analyzer_app/doc_analyzer_apis/doc_analyzer/doc_analyzer_controller.py#L1)

**Quick Links**
- API docs and examples: [DocAnalyzer-Clara-AI-APIDoc.md](clara_api_server/packages/clara_ai_doc_analyzer_app/DocAnalyzer-Clara-AI-APIDoc.md#L1)
- ACU model management and notes: [ACU-Model-Management.md](clara_api_server/packages/clara_ai_doc_analyzer_app/ACU-Model-Management.md#L1)

**How to run (local)**
1. Set required env vars from `doc_analyzer_apis/configs/env_config.py`.
2. Start: `python -m clara_api_server.packages.clara_ai_doc_analyzer_app.doc_analyzer_apis.main --port 5000`

**Next steps**: See the module README for `doc_analyzer_apis` for detailed flow and file-level explanation.
