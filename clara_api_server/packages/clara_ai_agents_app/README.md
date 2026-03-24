# Documentation for Agents

## Overview
Agents are standalone microservice applications developed using Python Fast API. These agents are designed to operate independently with minimal reliance on external applications, utilizing OpenAI and some Azure services. Each agent is equipped with a REST endpoint to manage input requests and provide timely updates and final responses.

## Key Components
- Fast API Framework
- Azure Services

## Error Codes
| Error Code                          | Error Message                                                |
|-------------------------------------|--------------------------------------------------------------|
| ANALYZED_CHUNK_GENERATION_FAILED    | Error while generating analyzed chunks.                      |
| AZ_BLOB_READ_ERROR                  | Error while reading file data from Azure Blob Storage.       |
| AZ_BLOB_UPLOAD_ERROR                | Error while uploading file to Azure Blob Storage.            |
| AZ_INVALID_BLOB_STORAGE_CREDENTIALS | Error while connecting to Azure Blob storage                 |
| AZ_INVALID_OUTPUT_CONTAINER         | Output Container doesn't exist in the storage account.       |
| AZ_INVALID_SOURCE_BLOB              | Source Blob doesn't exist in the source container.           |
| AZ_INVALID_SOURCE_CONTAINER         | Source Container doesn't exist in the storage account.       |
| CHUNK_EXTRACTION_FAILED             | Error while extracting text from pages and tables.           |
| COMMENT_EXTRACTION_FAILURE          | Error while extracting comments from file.                   |
| COMMENT_EXTRACTION_OTHER_FAILURE    | Other error while extracting comments from file.             |
| DI_CREDENTIALS_ERROR                | Invalid Document Intelligence Credentials.                   |
| DI_EXECUTION_ERROR                  | Error while getting result from Document Intelligence.       |
| DI_HTML_CONVERSION_ERROR            | Error while converting Document Intelligence result to HTML. |
| DOCUMENT_ANNOTATION_FAILED          | Error while annotating document.                             |
| ERROR_CONSOLIDATION_FAILED          | Error while consolidation lang and fact errors.              |
| FAILED_FETCHING_LANG_FACT_ERRORS    | Failed while fetching lang/fact errors.                      |
| FAILED_FILE_CLASSIFICATION_USING_OPENAI | Error while classifying file.                           |
| FILE_SUMMARIZATION_FAILURE          | Error while summarizing file.                                |
| OPEN_AI_CALL_ERROR                  | Error while calling OpenAI API.                              |
| OPEN_AI_JSON_PARSE_ERROR            | Error while parsing JSON response from OpenAI.               |
| UNSUPPORTED_DI_OUTPUT_FILE_FORMAT   | The document intelligence output file format is not supported. Supported formats are .pkl and .json |
| ZIP_FILE_GENERATION_FAILURE         | Error while generating zip file.                             |
| CALLING_OPENAI_IN_BATCHES_FAILURE   | Error while calling OpenAI for chunk batches.                |
| GET_REFERENCE_COORDINATES_ERROR     | Error while getting reference coordinates.                   |

## Functionality

### Input Handling
- Each agent has a unique REST endpoint.
- Requests to these endpoints must include all necessary information for processing.
- The format and structure of the request payload are defined by the specific agent's requirements.
- Each request must include a header “Authorization”.
- Endpoints are validated for the presence of valid suffixes. If validation fails, responses such as `404: The '<endpoint>' must contain '.servicebus.windows.net'.` will be returned.
- Required parameters must be provided; otherwise, responses such as `The ‘<endpoint>’ must be provided.` will be returned.
- Endpoints must be secured (https); otherwise, responses such as `515: The ‘<endpoint>’ must start with ‘https://’.` will be returned.
- Connection to the service bus is checked with the provided parameters, and a status message with `on_step = 0` is sent to the specified topic, indicating successful connection and request progress.
- Connection failures to the service bus return a response with status code 515.
- Input files must be “.pdf”. Other file types are rejected with status code 400.
- If all conditions are met, a 200 response is sent back, and a background process is created.

### Processing Requests
- Agents process the input data based on the logic defined within the microservice.
- Processing steps are executed sequentially or concurrently as per the agent's design.
- Errors during processing result in job abortion with a specified error code in the status message data.

### Timely Updates
- Status notifications are sent to the service bus topic specified in the request payload after each successful step.
- Errors or failures during execution send the error code in the “error_message” field, and the “is_error” field becomes True.
- Steps range from 1 to n, indicated by “on_step” and “total_steps” in status update messages.
- The “is_complete” field is false until the last step.

### Final Response
- Once all processing steps are complete, the final response is generated.
- Large responses are stored in Azure Blob Storage.
- Final step completion notifications, along with the response or a link to blob storage, are sent to the requester using the “output” field in the status message.

### Endpoints
- Each agent has a unique REST endpoint. Below is a general template for the endpoint:
  - `POST /skills/<agent-name>`

### Azure Blob Storage Integration
- **Purpose**: To store large files or lengthy responses.
- **Mechanism**: Large responses are stored in a designated blob storage container.
- **Access**: The requester receives the blob name to access the stored response.

### Final Response Delivery
- **Direct Response**: Small responses are sent directly to the requester.
- **Blob Storage Link**: Large responses provide a link to blob storage in the final notification.

### Connectivity from App to Azure
- Agents are deployed as a Fast API microservice in a container app.
- Connectivity to Azure resources is performed using:
  - Endpoint and api_key defined in the payload for each resource configuration
  - Managed Identity from the Default Azure Credentials.
- Key-based authentication is performed if the api_key is provided; otherwise, Managed Identity Authentication is used.
- Authentication to the service bus namespace checks if the fully_qualified_name is the complete connection string.

## Agents

### Document Proofreading
- Works only with the model GPT-4o.
- Request Creation Endpoint: `/skills/proofread`
- **Sample Request Payload**: 
- **Steps**:
  1. Reading source file from Azure Blob Storage
  2. Generating analyzed chunks
  3. Fetching page text and tables from document
  4. Fetching all errors
  5. Annotating document
  6. Uploading annotated file to blob storage
- Output is an annotated `.pdf` file stored in the specified container. The blob name is sent in the output field of the status message.

### Comments Extraction
- Request Creation Endpoint: `/skills/extract-comments`
- **Sample Request Payload**:  
- **Steps**: 
  1. Reading source file from Azure Blob Storage
  2. Extracting comments from file
  3. Uploading output file to Azure Blob Storage.
- Output is a `.zip` file stored in the specified container. The blob name is sent in the output field of the status message. The zip file contains the `.xlsx` file with all comments and links to the source file.

### Document Summarization
- Works with GPT-4 and GPT-4o
- Request Creation Endpoint: `/skills/summarization`
- **Sample Payload**:  
- **Steps**: 
  1. Reading source file from Azure Blob Storage
  2. Generating analyzed chunks
  3. Extracting file text
  4. Process Summarization of input file
  5. Uploading summary output file to blob storage
- Output is a `.txt` file stored in the specified container. The blob name is sent in the output field of the status message.

### File Classification
- Works with GPT-4 and GPT-4o
- Request Creation Endpoint: `/skills/file-classification`
- **Sample Request Payload**:  
- **Steps**: 
  1. Reading source file from Azure Blob Storage
  2. Generating analyzed chunks
  3. Extracting text content from analyzed chunks
  4. Processing file classification using OpenAI
- Output is a classification sent in the output field of the status message.

## Status Update Notification

### Intermediate Status
json { "on_step": 4, "total_steps": 6, "is_error": false, "is_completed": false, "error_message": null, "data": { "file_id": "", "file_name": "fsa_test_input_gram_error.pdf", "request_id": "req_2025_03_05", "step_id": "", "all_integration_id": "", "setting_id": "", "environment_id": "", "retry": 0 }, "output": "" }




### Final Status
json { "on_step": 5, "total_steps": 5, "is_error": false, "is_completed": true, "error_message": null, "data": { "file_id": "", "file_name": "Input_call_transcript.pdf", "request_id": "req_2025_03_05", "step_id": "", "all_integration_id": "", "setting_id": "", "environment_id": "", "retry": 0 }, "output": "summary_output_Input_call_transcript.txt" }




### On Error
json { "on_step": 1, "total_steps": 6, "is_error": true, "is_completed": false, "error_message": "Error while reading file data from Azure Blob Storage.", "data": { "file_id": "", "file_name": "fsa_test_input_gram_error.pdf", "request_id": "req_2025_03_05", "step_id": "", "all_integration_id": "", "setting_id": "", "environment_id": "", "retry": 0 }, "output": "" }




- The status notification message will be sent to the Azure Service Bus topic only when the `send_status_update` flag in the request payload is set to true. The `status_message_data` provided in the request will be returned unchanged in the data field of the notification message.

### Fields in the Status Notification
- **on_step**: The step that has been completed.
- **total_steps**: The total number of steps in the agent.
- **is_error**: A boolean flag indicating whether an error has occurred. If true, no further messages will be received for the request, and it will be aborted.
- **is_completed**: A boolean flag indicating the overall status of the request.
- **error_message**: The error message string, provided if the `is_error` flag is true.

## Output
- The output value in the final step represents the location where the output is present:
  - If the output is present in the storage container, the value will be for the blob name.
  - If the output is direct, the value will be the final value.
  - If the output is present in the Cosmos DB, the value will be the `_id` field value of the document.

## Application Logs
- Application logs are logged into the app insights. (Not implemented yet)
- Each log would have the request id as part of it for easier tracking.

## Integration of Messages with Subscriptions
- The `status_message_application_properties` field in the input payload is used to add custom properties to messages when sending them to the Azure Service Bus. These application properties can be leveraged to create filters on a subscription, allowing you to filter out messages based on specific criteria.
- Add the custom properties as follows:
  
json "status_message_application_properties": { "agent": "proofread" } 



- Create the subsection with the following filter:
  
    agent = ‘proofread’ 


