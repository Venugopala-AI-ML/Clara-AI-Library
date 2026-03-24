## POST /ingestion
Extracts, chunks, and embeds content from source documents in blob storage, preparing them for search and retrieval. Supports configuration for document analysis, image handling, and enrichment.

### `blob_config`
| Parameter                 | Description                                               |
|--------------------------|-----------------------------------------------------------|
| `endpoint`               | URL of the Azure Blob Storage account                     |
| `api_key`               | Optional api key for authenticating to the storage account (rbac/managed id used if not provided)               |
| `source_blob_container`  | Name of the container holding the source files            |
| `source_blob_path`       | Path to the specific blob or process                      |
| `image_blob_container`   | Container where extracted or processed images are stored  |
| `output_blob_container`  | Container to store output artifacts (e.g., JSON, pickles) |
| `save_image_to_blob`     | Whether to save extracted images to blob storage          |

---

### `chunking_config`
| Parameter                          | Description                                                                 |
|-----------------------------------|-----------------------------------------------------------------------------|
| `chunk_by`                        | Strategy for chunking (either `section` or `paragraph`)                   |
| `target_section_chunk_size`       | Ideal number of characters per section chunk                                |
| `target_section_chunk_overlap_size` | Number of overlapping characters between adjacent chunks                   |
| `apply_text_analytics_enrichment` | Whether to enrich content using Azure Text Analytics                             |
| `text_analytics_endpoint`         | Endpoint for the Text Analytics service                                     |

---

### `embedding_config`
| Parameter             | Description                                                       |
|----------------------|-------------------------------------------------------------------|
| `endpoint`           | Endpoint for the embedding model service                                  |
| `embedding_model_name` | Name of the model used to generate vector embeddings                    |
| `vectorstore_dimensions` | Dimensionality of the generated embedding vectors                     |
| `api_key`            | Optional API key to authenticate with the embedding service               |
| `service_type`       | Type of embedding service (either `azure_openai` or `azure_infernece`)    |
| `deployment_name`    | Specific deployment name of the embedding model (required for Azure OpenAI) |

---

### `search_config`
| Parameter    | Description                                        |
|-------------|----------------------------------------------------|
| `endpoint`  | Endpoint of the Azure AI Search service            |
| `index_name`| Name of the index to upload content                |
| `api_key`   | Optional API key to access the search service      |

---

### `document_intelligence_config`
| Parameter   | Description                                         |
|-------------|-----------------------------------------------------|
| `endpoint`  | Endpoint for the Azure Document Intelligence service   |
| `model_id`  | ID of the model to use for document analysis (e.g. `prebuilt-layout`)   |
| `api_key`   | Optional API key to authenticate with the service  |

---

### `filterable_metadata`
| Parameter          | Description                                                 |
|--------------------|-------------------------------------------------------------|
| `additionalPropX`  | Custom metadata fields for the document can be used to filter the index during retrieval   |

---

### Top-Level Flags
| Parameter                    | Description                                                  |
|-----------------------------|--------------------------------------------------------------|
| `upload_output_artifacts`   | Whether to upload pickle artifacts to blob storage       |
| `save_analyze_result_to_json` | Save the Document Intelligence result as JSON to blob storage        |
| `interpret_images_llm_vision` | Use LLM with vision capability to interpret images         |
| `embed_images_directly`     | Whether to embed images directly using multimodal embedding model    |
| `send_status_update`        | Whether to send real-time status updates via Azure Service Bus       |
| `is_system_assistant_index_request`  |  Process files one at a time (for assistant indexing or large files)     |
---

### `completion_config`
| Parameter         | Description                                           |
|------------------|-------------------------------------------------------|
| `endpoint`        | Endpoint for the Azure OpenAI Service        |
| `deployment_name` | Deployment name for the LLM model                    |
| `api_key`         | Optional API key to authenticate with the completion service  |

---

### `status_message_data`
| Parameter          | Description                                         |
|--------------------|-----------------------------------------------------|
| `additionalPropX`  | Custom payload fields included in status messages   |

---

### `service_bus_config`
| Parameter                  | Description                                           |
|---------------------------|-------------------------------------------------------|
| `fully_qualified_namespace` | Azure Service Bus namespace or connection string                        |
| `topic_name`               | Name of the topic to publish status updates to       |


## POST /ingestion/content-extraction
Sends the document to Azure Document Intelligence for content extraction and saves the analyzed output as JSON to blob storage. This endpoint is designed for processing documents where only content extraction is required.

## Returns
The target path for the extracted content JSON file

### blob_config
| Parameter                | Description                                                                  |
|--------------------------|------------------------------------------------------------------------------|
| `endpoint`                | URL of the Azure Blob Storage account
| `api_key`    | Optional api key for authenticating to the storage account                                      |
| `source_blob_container`    | Name of the container holding the source file                              |
| `source_blob_path`         | Path to the specific blob or document to be processed                        |
| `image_blob_container`     | Container where images extracted from documents are stored                   |
| `output_blob_container`    | Container to store the JSON output from Document Intelligence                |
| `save_image_to_blob`       | Flag indicating whether to save extracted images to blob storage             |

---

### document_intelligence_config
| Parameter  | Description                                                                    |
|------------|--------------------------------------------------------------------------------|
| `endpoint`   | Endpoint for the Azure Document Intelligence service                           |
| `model_id`   | Identifier for the document analysis model (e.g., `prebuilt-layout`)             |
| `api_key`    | Optinal API key for authenticating with the Document Intelligence service              |

---

## POST /retrieval
Fetches relevant document chunks by querying the search index and leveraging vector embeddings to ensure semantic relevance. This endpoint processes the user's query to return the most relevant content fragments.

### Query Parameters
| Parameter | Description                                                  |
|-----------|--------------------------------------------------------------|
| `query`     | Search query to retrieve relevant document chunks            |
| `filter`    | Additional filter criteria to further refine the search results |

---

### search_config
| Parameter  | Description                                                         |
|------------|---------------------------------------------------------------------|
| `endpoint`   | Endpoint of the Azure AI Search service                             |
| `index_name` | Name of the search index to query for document chunks               |
| `api_key`    | Optional API key to access the search service (if required)                   |

---

### embedding_config
| Parameter              | Description                                                              |
|------------------------|--------------------------------------------------------------------------|
| `endpoint`               | Endpoint for the embedding model service                                 |
| `embedding_model_name`   | Name of the model used to generate vector embeddings                      |
| `vectorstore_dimensions` | Dimensionality of the generated embedding vectors                         |
| `api_key`                | API key to authenticate with the embedding service (if required)          |
| `service_type`           | Type of embedding service (e.g., azure_openai, azure_inference)            |
| `deployment_name`        | Deployment name of the embedding model (required for Azure OpenAI)         |

---

## DELETE /documents
Deletes documents from the search index based on specified filter criteria. This endpoint is used to remove unwanted or outdated document chunks from the index.

### Filter Parameter
| Parameter | Description                                                      |
|-----------|------------------------------------------------------------------|
| `filter`    | Filter expression to identify the documents to be deleted        |

---

### search_config
| Parameter  | Description                                                         |
|------------|---------------------------------------------------------------------|
| `endpoint`   | Endpoint of the Azure AI Search service                             |
| `index_name` | Name of the index from which documents will be deleted                |
| `api_key`    | Optional API key to authenticate with the search service (if required)          |
