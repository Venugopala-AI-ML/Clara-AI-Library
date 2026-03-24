# Trigger Agent Ingestion

A self-contained script, **`trigger_agent_ingestion.py`**, submits a batch-ingestion job to the RAG API and then listens for progress over Azure Service Bus.

## Prerequisites

1. **RAG API** is already deployed and running (e.g., in an Azure Container App).
2. **Seed data** is extracted *as-is* and uploaded to a Blob container—recommended name: `cai5-agent-seed`.
   Download the ZIP from SharePoint:

   * Lower environments (dev, QA, …) – *([link](https://spo-global.kpmg.com/:u:/s/GO-ClaraAI/EdiFdowUlrZNhR9lKi0AMucBDqBc_KaOVInYc1Msqtiy4g?e=3g5HSO))*
   * Higher environments (UAT, prod) – *([link](https://spo-global.kpmg.com/:u:/r/sites/GO-ClaraAI/Shared%20Documents/General/03-Development/06-Environment%20details/Clara%20AI%20v5.0/RAG/clara-ai-v5-agent-seed-higher.zip?csf=1&web=1&e=E6I2az))*

   ```
   cai5-agent-seed/
   ├── ACCOUNTING Knowledge Agent/
   ├── AUDIT Knowledge Agent/
   ├── ASSURANCE Knowledge Agent/
   ├── cai5_accounting_agent_manifest_manuals.json
   ├── cai5_assurance_agent_manifest_manuals.json
   ├── cai5_assurance_agent_manifest_gamm_ppls.json
   ├── cai5_audit_agent_manifest_manuals.json
   └── cai5_audit_agent_manifest_gamm_ppls.json
   ```

## Setup

```bash
# 1 – Python 3.11 recommended
python -m venv venv          # 2 – create venv
source venv/bin/activate     # 3 – activate (Windows: venv\\Scripts\\activate)
pip install -r requirements.txt  # 4 – deps
```

### Required environment variables

| Variable                                        | Purpose                          | Example                                     |
| ----------------------------------------------- | -------------------------------- | ------------------------------------------- |
| **AZURE\_TENANT\_ID**                           | Tenant for the SPN               | `xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx`      |
| **AZURE\_CLIENT\_ID**                           | Client ID of the SPN             | `xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx`      |
| **AZURE\_CLIENT\_SECRET**                       | Client secret of the SPN         | `…`                                         |
| **API\_ENDPOINT**                               | RAG API base URL                 | `https://abc.kpmgdevcloud.kpmg.com/rag/api` |
| **AZURE\_STORAGE\_ENDPOINT**                    | Blob service URL                 | `https://abc.blob.core.windows.net`         |
| **AZURE\_STORAGE\_CONTAINER**                   | Container with seed data         | `cai5-agent-seed`                           |
| **AZURE\_STORAGE\_OUTPUT\_CONTAINER**           | Container for artifacts          | `cai5-agent-seed-artifacts`                 |
| **AZURE\_OPENAI\_ENDPOINT**                     | Azure OpenAI endpoint            | `https://abc.openai.azure.com/`             |
| **AZURE\_OPENAI\_COMPLETION\_DEPLOYMENT\_NAME** | Chat/Completion model            | `gpt-4o-global`                             |
| **AZURE\_OPENAI\_EMBEDDING\_DEPLOYMENT\_NAME**  | Embedding model                  | `text-embedding-3-large-global`             |
| **AZURE\_SEARCH\_ENDPOINT**                     | Azure AI Search endpoint         | `https://abc.search.windows.net`            |
| **DOCUMENT\_INTELLIGENCE\_ENDPOINT**            | Azure Document Intelligence      | `https://abc.cognitiveservices.azure.com/`  |
| **SERVICE\_BUS\_CONNECTION\_STRING**            | Service Bus namespace connection | `Endpoint=sb://…`                           |
| **SERVICE\_BUS\_TOPIC\_NAME**                   | Topic for status messages        | `notification`                              |
| **SERVICE\_BUS\_SUBSCRIPTION\_NAME**            | Subscription to that topic       | `notification`                              |


## Running an Ingestion

The pattern is always:

```bash
python trigger_agent_ingestion.py <manifest-file> <search-index-name>
```

### Assurance Knowledge Agent

```bash
# Manual seed
python trigger_agent_ingestion.py cai5_assurance_agent_manifest_manuals.json assurance-knowledge-agent-v5-manuals

# GAMM / PPL seed
python trigger_agent_ingestion.py cai5_assurance_agent_manifest_gamm_ppls.json assurance-knowledge-agent-v5-gamm-ppls
```

### Audit Knowledge Agent

```bash
# Manual seed
python trigger_agent_ingestion.py cai5_audit_agent_manifest_manuals.json audit-knowledge-agent-v5-manuals

# GAMM / PPL seed
python trigger_agent_ingestion.py cai5_audit_agent_manifest_gamm_ppls.json audit-knowledge-agent-v5-gamm-ppls
```

### Accounting Knowledge Agent

```bash
python trigger_agent_ingestion.py cai5_accounting_agent_manifest_manuals.json accounting-knowledge-agent-v5-manuals
```

---

### What Happens Under the Hood

1. The script fires a POST to `/ingestion/batch` (RAG API).
2. A **status listener** attaches to the Service Bus topic and renders a live progress bar for each document.
3. Ingestion continues on the server even if the local listener disconnects