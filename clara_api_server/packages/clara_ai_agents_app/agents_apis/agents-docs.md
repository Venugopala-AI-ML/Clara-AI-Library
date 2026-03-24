# Documentation for Agents

## Overview
Agents are standalone microservice applications developed using Python FastAPI. These agents are designed to operate independently with minimal reliance on external applications, utilizing OpenAI and some Azure services. Each agent is equipped with a REST endpoint to manage input requests and provide timely updates and final responses.
### Key Components
- FastAPI Framework
- Azure Services
### Functionality
- Input Handling
    - Each agent has a unique REST endpoint.
    - Requests to these endpoints must include all necessary information for processing.
    - The format and structure of the request payload are defined by the specific agent's requirements.
    - Each request must include an header “Authorization”.
    - Currently, only .pdf files are accepted as input source.
    - Please check the source file/blob name for leading or trailing spaces before submitting a request.
- Prompts
    - Each agent is designed with a specific prompt tailored to Agent's function.
    - The prompt details and its respective parameters are included as part of the request payload.
- Processing Requests
    - Agents process the input data based on the logic defined within the microservice.
    - The processing steps are executed sequentially or concurrently as per the agent's design.
    - For all the agents, the images inside the source files are ignored completely. The processing is done based on the text and tabular content inside the file.
- Timely Updates
    - Requesters can set a flag in the request to receive updates.
    - Updates are sent to Azure Service Bus at each step completion.
    - These updates inform the requester about the progress of the request.
- Final Response
    - Once all processing steps are complete, the final response is generated.
    - If the response is a file or a lengthy message, it is stored in an Azure Blob Storage container.
    - The final step completion notification, along with the response (or a link to the blob storage if applicable), is sent to the requester.
- Endpoints
    - Each agent has a unique REST endpoint. Below is a general template for the endpoint:
    - POST /skills/<agent-name>
- Azure Service Bus Integration
    - Purpose: To provide timely updates to the requester.
    - Mechanism: Each step completion sends a message to the Azure Service Bus.
- Content: The message contains details about the completed step and the current status of the request.
    - Azure Blob Storage Integration
    - Purpose: To store large files or lengthy responses.
    - Mechanism: If the final response is too large to be sent directly, it is stored in a designated blob storage container.
    - Access: The requester receives the blob name to access the stored response.
- Final Response Delivery
    - Direct Response: If the response is small, it is sent directly to the requester along with the final step completion notification.
    - Blob Storage Link: If the response is large, a link to the blob storage is provided in the final notification.

## Agents
### Document Proofreading
- Request Creation Endpoint: /skills/proofread
- Sample Request Payload:
    ```json
    	{
        "id": "req_2025_04_14_11_33",
        "document_intelligence_config": {
            "endpoint": "https://goaudadidevclaraaichat.cognitiveservices.azure.com/",
            "api_key": "key",
            "source_blob_container": "",
            "source_blob_path": ""
        },
        "blob_config": {
            "endpoint": "https://devkpmgclaraai.blob.core.windows.net",
            "source_blob_container": "agent-testing",
            "source_blob_path": "Proofreader_8thapril.pdf",
            "output_blob_container": "agent-testing",
            "api_key": "key"
        },
        "send_status_update": true,
        "status_message_data": {
            "file_id": "",
            "file_name": "Proofreader_8thapril.pdf",
            "request_id": " req_2025_04_14_11_33",
            "step_id": "",
            "all_integration_id": "",
            "setting_id": "",
            "environment_id": "",
            "retry": 0
        },
        "service_bus_config": {
            "fully_qualified_namespace": "<namespace>",
            "topic_name": "test-agentskils",
            "transport_type": "amqp_over_websockets"
        },
        "prompt_message": [
            {
            "prompt_key": "PROOFREAD_SYSTEM_PROMPT",
            "prompt": "You are an assistant that helps in proofreading documents. You are designed to output JSON. You will be provided with contents of document and tables present in the document pages. The id of a div tag is the page number where the content inside the div tag originates from. For example <div id='pg1'> means the content inside it is from page number 1. The id of the p tag denotes the paragraph number. The id of the table tag is the table number. The id of the td tag of the table denotes the table number and the cell number. For example t0c1.0 means the data is from table 1, cell (row 1 column 0). You need to perform the following things: \n1. Identify non tallying tabular data. \n\t- Provide `error_text` and respective `corrected_text`. \n\t- Provide `explanation` if reason of text correction is not clear. \n2. Identify all the misspelled words.\n\t- Identify all the grammatical errors, name errors like known nouns.\n\t- Provide `error_text` and respective `corrected_text`. \n\t- Provide `explanation` if reason of text correction is not clear. \n\nProvide final output in json format which can represent the following python dataclass `DocErrors`:\n\nclass Error:\n\terror_type: Literal['FACT', 'MISSPELLED', 'GRAMMAR']\n\treference: str\n\terror_text: str\n\tcorrected_text: str\n\texplanation: str | None\n\nclass DocErrors:\n\tdoc_errors: list[Error]\n\nThe reference is the id where the error is present.\nEnsure to recognize and correct all proper nouns, like city names, without requiring an exhaustive list.",
            "temperature": 0,
            "top_p": 0.95,
            "frequency_penalty": 0,
            "presence_penalty": 0,
            "stream": true,
            "response_format": {"type": "json_object"}
            },
            {
            "prompt_key": "PROOFREAD_USER_PROMPT",
            "prompt": "Following is the content from document with page number: ```%s```",
            "temperature": 0,
            "top_p": 0.95,
            "frequency_penalty": 0,
            "presence_penalty": 0,
            "stream": true,
            "response_format": {"type": "json_object"}
            }
        ],
        "llm_config": {
            "endpoint": "https://auddevpocopenai2.openai.azure.com/",
            "model": "gpt-4o",
            "api_key": "key"
        },
        "ignorable_terms": "",
        "status_message_application_properties": {
            
        }
        }
    ```

- Steps:
    - Step 1: Reading source file from azure blob storage
    - Step 2: Generating analyzed chunks
    - Step 3: Fetching all errors
    - Step 4: Annotating document
    - Step 5: Uploading annotated file to blob storage

### Comments Extraction
- Request Creation Endpoint: /skills/extract-comments
- Sample Request Payload:
    ```json
    {
        "id": "req_2025_04_07_12_50",
        "blob_config": {
            "endpoint": "devkpmgclaraai",
            "key": "key",
            "source_blob_container": "agent-testing",
            "source_blob_path": "The Independence of India.pdf",
            "output_blob_container": "agent-testing"
        },
        "send_status_update": true,
        "status_message_data": {
            "file_id": "",
            "file_name": "The Independence of India.pdf",
            "request_id": "req_2025_04_07_12_50",
            "step_id": "",
            "all_integration_id": "",
            "setting_id": "",
            "environment_id": "",
            "retry": 0
        },
        "service_bus_config": {
            "fully_qualified_namespace": "shared_access_key_for_the_topic",
            "topic_name": "test-agentskils",
            "transport_type": "amqp_over_websockets"
        },
        "status_message_application_properties": {}
    }
    ```

- Steps: 
    i.	Reading source file from azure blob storage
    ii.	Extracting comments from file
    iii.	Uploading output file to azure blob storage.

### Document Summarization
- Request Creation Endpoint: /skills/summarization
- Sample Request Payload:
    ```json
        {
        "id": "req_2025_04_07_18_30",
        "document_intelligence_config": {
            "endpoint": "https://goaudadidevclaraaichat.cognitiveservices.azure.com/",
            "api_key": "key",
            "source_blob_container": "",
            "source_blob_path": ""
        },
        "blob_config": {
            "endpoint": "https://devkpmgclaraai.blob.core.windows.net",
            "api_key": "key",
            "source_blob_container": "agent-testing",
            "source_blob_path": "coronavirus-compensation-benefits.pdf",
            "output_blob_container": "agent-testing"
        },
        "send_status_update": true,
        "status_message_data": {
            "file_id": "",
            "file_name": "coronavirus-compensation-benefits.pdf",
            "request_id": "req_2025_04_07_18_00",
            "step_id": "",
            "all_integration_id": "",
            "setting_id": "",
            "environment_id": "",
            "retry": 0
        },
        "service_bus_config": {
            "fully_qualified_namespace": "<namespace>",
            "topic_name": "test-agentskils",
            "transport_type": "amqp_over_websockets"
        },
        "prompt_message": [
            {
            "prompt_key": "SUMMARY_SYSTEM_PROMPT",
            "prompt": "You are an assistant that helps in summarizing the documents. \n You are designed to output JSON.\nYou will be provided with contents of document and tables present in the document pages.\nThe id of a div tag is the page number where the content inside the div tag originates from. For example <div id='pg1'> means the content inside it is from page number 1. The id of the p tag denotes the paragraph number. The id of the table tag is the table number.\nThe id of the td tag of the table denotes the table number and the cell number. For example t0c1.0 means the data is from table 1, cell (row 1 column 0).\nYou need to perform the following things: After you fully understand all the contents within, write a cohesive and concise summary of the given document that captures the key points, insights, and conclusions outlined in the entirety of the given document. Ensure to provide only the most relevant TOP 5 paragraph IDs that are used to create your summary. It is not necessary for Paragraph IDs to be in sequence, their sequence should be relevant to the summary generated. Provide final output in json format which can represent following python dataclass `summary: str\n    reference: str\n. The reference is the id where the summary is present.\nOutput the summary in json format. Format the output as a JSON object with the following keys: 'summary' and 'reference'.\n",
            "temperature": 0,
            "top_p": 0.95,
            "frequency_penalty": 0,
            "presence_penalty": 0,
            "stream": true,
            "response_format": {"type": "json_object"}
            },
            {
            "prompt_key": "SUMMARIZE_SUMMARY_SYSTEM_PROMPT",
            "prompt": "You are an expert at writing detailed, professional, accurate and complete summary descriptions that fully capture all  the information within the various summary texts that you are given. You will be given a collection of summaries,  each of which was previously written to summarize document chunks, so your goal is to write a new summary that includes all the information within the text that you are provided with. First, gain a complete and full understanding of all the text that you are given. Second, write a cohesive and concise summary of the extracted text that captures the key points, insights, and conclusions outlined in the entirety of the extracted text. Ensure that the summary is clear, comprehensive, and highlights the most important information. Ensure to provide only the most relevant TOP 5 paragraph IDs that are used to create your summary. It is not necessary for Paragraph IDs to be in sequence, their sequence should be relevant to the summary generated. Provide final output in json format which can represent following python dataclass `summary: str\n    reference: str\n. The reference is the id where the summary is present.Output the summary in json format. Format the output as a JSON object with the following keys: 'summary' and 'reference'.\n",
            "temperature": 0,
            "top_p": 0.95,
            "frequency_penalty": 0,
            "presence_penalty": 0,
            "stream": true,
            "response_format": {"type": "json_object"}
            },
            {
            "prompt_key": "SUMMARY_USER_PROMPT",
            "prompt": "Following is the content from document with page number: ",
            "temperature": 0,
            "top_p": 0.95,
            "frequency_penalty": 0,
            "presence_penalty": 0,
            "stream": true,
            "response_format": {"type": "json_object"}
            }
        ],
        "llm_config": {
            "endpoint": "https://auddevpocopenai2.openai.azure.com/",
            "api_key": "key",
            "model": "gpt-4o"
        },
        "status_message_application_properties": {
        }
        }
    ```

- Steps: 
    i.Reading source file from azure blob storage
    ii.Generating analyzed chunks
    iii.Extracting file text
    iv.Process Summarization of input file
    v.Uploading summary output file to blob storage

### File Classification
- The classification is based on the content of first 10 pages of the source file.
- Request Creation Endpoint: /skills/file-classification
- Sample Request Payload:
    ```json
        {
        "id": "req_2025_04_07_18_30",
        "document_intelligence_config": {
            "endpoint": "https://goaudadidevclaraaichat.cognitiveservices.azure.com/",
            "api_key": "key",
            "source_blob_container": "",
            "source_blob_path": ""
        },
        "blob_config": {
            "endpoint": "https://devkpmgclaraai.blob.core.windows.net",
            "api_key": "key",
            "source_blob_container": "agent-testing",
            "source_blob_path": "Input_call_transcript.pdf",
            "output_blob_container": "agent-testing"
        },
        "send_status_update": true,
        "status_message_data": {
            "file_id": "",
            "file_name": "Input_call_transcript.pdf",
            "request_id": "req_2025_04_07_18_00",
            "step_id": "",
            "all_integration_id": "",
            "setting_id": "",
            "environment_id": "",
            "retry": 0
        },
        "service_bus_config": {
            "fully_qualified_namespace": "<namespace>",
            "topic_name": "test-agentskils",
            "transport_type": "amqp_over_websockets"
        },
        "prompt_message": [
            {
            "prompt_key": "FILE_CLASSIFICATION_SYSTEM_PROMPT",
            "prompt": "You are an expert in classifying documents as a provided category. You will be provided with few initial pages of a document and a 'classification type'. Your task is to determine if that document belongs to the provided classification type. If it does, then respond True and if not then respond with False.\n",
            "temperature": 0,
            "top_p": 0.95,
            "frequency_penalty": 0,
            "presence_penalty": 0,
            "stream": true
            },
            {
            "prompt_key": "FILE_CLASSIFICATION_USER_PROMPT",
            "prompt": "Following are the initial few pages of document %s.\nPlease determine if file belongs to '%s' category\n",
            "temperature": 0,
            "top_p": 0.95,
            "frequency_penalty": 0,
            "presence_penalty": 0,
            "stream": true
            }
        ],
        "llm_config": {
            "endpoint": "https://auddevpocopenai2.openai.azure.com/",
            "api_key": "key",
            "model": "gpt-4o"
        },
        "status_message_application_properties": {
        }
        }
    ```

- Steps: 
    i.	Reading source file from azure blob storage
    ii.	Generating analyzed chunks
    iii.	Extracting text content from analyzed chunks
    iv.	Processing file classification using OpenAI

### Status Update Notification:
- Intermediate Status:
    ```json
    {
        "on_step": 4,
        "total_steps": 6,
        "is_error": false,
        "is_completed": false,
        "error_message": null,
        "data": {
            "file_id": "",
            "file_name": "fsa_test_input_gram_error.pdf",
            "request_id": "req_2025_03_05",
            "step_id": "",
            "all_integration_id": "",
            "setting_id": "",
            "environment_id": "",
            "retry": 0
        }
    }
    ```
- Final Status:
    ```json
    {
        "on_step": 5,
        "total_steps": 5,
        "is_error": false,
        "is_completed": true,
        "error_message": null,
        "data": {
            "file_id": "",
            "file_name": "Input_call_transcript.pdf",
            "request_id": "req_2025_03_05",
            "step_id": "",
            "all_integration_id": "",
            "setting_id": "",
            "environment_id": "",
            "retry": 0
        },
        "output": "summary_output_Input_call_transcript.txt"
    }
    ```
- On Error:

    ```json
    {
        "on_step": 1,
        "total_steps": 6,
        "is_error": true,
        "is_completed": false,
        "error_message": "Error while reading file data from Azure Blob Storage.",
        "data": {
            "file_id": "",
            "file_name": "fsa_test_input_gram_error.pdf",
            "request_id": "req_2025_03_05",
            "step_id": "",
            "all_integration_id": "",
            "setting_id": "",
            "environment_id": "",
            "retry": 0
        },
        "output": ""
    }
    ```
-	The status notification message will be sent to the Azure Service Bus topic only when the send_status_update flag in the request payload is set to true. The status_message_data provided in the request will be returned unchanged in the data field of the notification message.

-	Fields in the status notification:

    - on_step: The step that has been completed.
    - total_steps: The total number of steps in the agent.
    - is_error: A boolean flag indicating whether an error has occurred. If true, no further messages will be received for the request, and it will be aborted.
    - is_completed: A boolean flag indicating the overall status of the request.
    - error_message: The error message string, provided if the is_error flag is true.
Output:
-	The output value in the final step represents the location where the output is present:
    - If the output is present in the storage container, the value will be for the blob name
    - If the output is direct, the value will be the final value.
    - If the output is present in the Cosmos DB, the value will be the _id field value of the document
Error Codes:


| Error Code | Error Message |
|------------|----------------|
| ANALYZED_CHUNK_GENERATION_FAILED | Error while generating analyzed chunks. |
| AZ_BLOB_READ_ERROR | Error while reading file data from Azure Blob Storage. |
| AZ_BLOB_UPLOAD_ERROR | Error while uploading file to Azure Blob Storage. |
| AZ_INVALID_BLOB_STORAGE_CREDENTIALS | Error while connecting to Azure Blob storage |
| AZ_INVALID_OUTPUT_CONTAINER | Output Container doesn't exist in the storage account. |
| AZ_INVALID_SOURCE_BLOB | Source Blob doesn't exist in the source container. |
| AZ_INVALID_SOURCE_CONTAINER | Source Container doesn't exist in the storage account. |
| CHUNK_EXTRACTION_FAILED | Error while extracting text from pages and tables. |
| COMMENT_EXTRACTION_FAILURE | Error while extracting comments from file. |
| COMMENT_EXTRACTION_OTHER_FAILURE | Other error while extracting comments from file. |
| DI_CREDENTIALS_ERROR | Invalid Document Intelligence Credentials. |
| DI_EXECUTION_ERROR | Error while getting result from Document Intelligence. |
| DI_HTML_CONVERSION_ERROR | Error while converting Document Intelligence result to HTML. |
| DOCUMENT_ANNOTATION_FAILED | Error while annotating document. |
| ERROR_CONSOLIDATION_FAILED | Error while consolidation lang and fact errors. |
| FAILED_FETCHING_LANG_FACT_ERRORS | Failed while fetching lang/fact errors. |
| FAILED_FILE_CLASSIFICATION_USING_OPENAI | Error while classifying file. |
| FILE_SUMMARIZATION_FAILURE | Error while summarizing file. |
| OPEN_AI_CALL_ERROR | Error while calling OpenAI API. |
| OPEN_AI_JSON_PARSE_ERROR | Error while parsing JSON response from OpenAI. |
| UNSUPPORTED_DI_OUTPUT_FILE_FORMAT | The document intelligence output file format is not supported. Supported formats are .pkl and .json |
| ZIP_FILE_GENERATION_FAILURE | Error while generating zip file. |
| CALLING_OPENAI_IN_BATCHES_FAILURE | Error while calling OpenAI for chunk batches.|
| GET_REFERENCE_COORDINATES_ERROR | Error while getting reference coordinates.|
| PREPARING_PROMPT_FAILURE | Error while preparing prompt for OpenAI. |


Application Logs:
-	Each log would have the request id as part of it for easier tracking.
