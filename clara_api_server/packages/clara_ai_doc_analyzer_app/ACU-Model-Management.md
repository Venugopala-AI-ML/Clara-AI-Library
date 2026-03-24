# ACU Model Management
This document describes the process to manage Azure Content Understanding (ACU) models through endpoints exposed in document analyzer app.

## Pre-requisite
All model data should be migrated to Global storage in one container (preferred container name `acu-analyzers`). Azure storage explorer can be used for this purpose. Model data should be kept in model specific folder inside same container e.g.  
container-name:  
    └─── analyzer-id  
    &nbsp;&nbsp;└─── analyzer-data  

`analyzer-data` should contain a `train` folder and `analyzer.json` at any child path. `train` folder should contain training documents. Both the `analyzer.json` and `train` folder should be placed under any child path of analyzer-id named folder. e.g. `ShippingDocument_Model_1_V1_Eng` for the `generate-manifest` endpoint to work which helps to create input jsons required to generate all the models.

## Create ACU models

### Create single model

**POST** `/doc-analyzer/api/v1/create-model/acu` 

**Request Headers**:  
*Authorization*: {Auth token}  
*X-Rest-Id(optional)*: {unique id to track rest api call} 
*Content-Type*: application/json

**Request Body**:  
```json
{
  "acu_config": {
    "endpoint": "string",
    "api_version": "2024-12-01-preview",  // Optional
    "analyzer_id": "string",  // Provide a unique analyzer id for new model
    "access_key": "string"  // Optional
  },
  "training_storage_container_sas_url": "string",  // Storage container SAS url where training data is placed. Should be generated with all permissions.
  "analyzer_template_blob_path": "string",  // Blob path of `analyzer.json`
  "training_data_path_prefix": "string",  // Blob path of `train` folder
  "overwrite": false,  // Deletes existing model with same name before creating new one if set to true
  "send_status_update": false,
  "service_bus_config": {
    "fully_qualified_namespace": "string",
    "topic_name": "string",
    "named_access_key": {  // Optional
      "name": "string",
      "key": "string"
    },
    "transport_type": "amqp"  // Optional | amqp or amqp_over_websockets
  }
}
```

**Response Body**  
```json
{
  "data": null,
  "message": "string",
  "success": true
}
```

**Service Bus Message Format**
```json
{
    "rest_id": "string",  // The unique identifier for the request.
    "on_step": 0,  // The current step number in the process.
    "total_steps": 0,  // The total number of steps in the process.
    "is_error": false,  // Indicates if there is an error. Defaults to False.
    "is_completed": true,  // Indicates if the process is completed. Defaults to False.
    "is_recoverable": false,  // Indicates if the error is recoverable. Defaults to False.
    "error_message": null,  // The error message if an error occurred. Defaults to None.
    "data": null  // Generic data that can be set at payload and will be present in all status updates. Defaults to None.
}
```

### Create multiple models

**POST** `/doc-analyzer/api/v1/create-models/acu` 

**Request Headers**:  
*Authorization*: {Auth token}  
*X-Rest-Id(optional)*: {unique id to track rest api call} 
*Content-Type*: application/json

**Request Body**:  
```json
{
  "acu_config": {
    "endpoint": "string",
    "api_version": "2024-12-01-preview",  // Optional
    "access_key": "string"  // Optional
  },
  "training_storage_container_sas_url": "string",  // Storage container SAS url where training data is placed. Should be generated with all permissions.
  "analyzer_data_configs": [{  // Only 10 models are allowed at a time.
    "analyzer_id": "string",  // Provide a unique analyzer id for new model
    "analyzer_template_blob_path": "string",  // Blob path of `analyzer.json`
    "training_data_path_prefix": "string",  // Blob path of `train` folder
  }],
  "overwrite": false,  // Deletes existing models with same name before creating new one if set to true
  "send_status_update": false,
  "service_bus_config": {
    "fully_qualified_namespace": "string",
    "topic_name": "string",
    "named_access_key": {  // Optional
      "name": "string",
      "key": "string"
    },
    "transport_type": "amqp"  // Optional | amqp or amqp_over_websockets
  }
}
```

**Response Body**  
```json
{
  "data": null,
  "message": "string",
  "success": true
}
```

**Service Bus Message Format**
```json
{
    "rest_id": "string",  // The unique identifier for the request.
    "on_step": 0,  // The current step number in the process.
    "total_steps": 0,  // The total number of steps in the process.
    "is_error": false,  // Indicates if there is an error. Defaults to False.
    "is_completed": true,  // Indicates if the process is completed. Defaults to False.
    "is_recoverable": false,  // Indicates if the error is recoverable. Defaults to False.
    "error_message": null,  // The error message if an error occurred. Defaults to None.
    "data": {
        "status_list": [
            {
                "analyzer_id": "string",
                "success": false,
                "error": "string"
            }
        ]
    }
}
```

## View ACU models

### View basic infos of created models

**POST** `/doc-analyzer/api/v1/get-models/acu`  

**Request Headers**:  
*Authorization*: {Auth token}  
*X-Rest-Id(optional)*: {unique id to track rest api call} 
*Content-Type*: application/json

**Request Body**:  
```json
{
    "endpoint": "string",
    "api_version": "2024-12-01-preview",  // Optional
    "access_key": "string"  // Optional
}
```

**Response Body**  
```json
{
  "data": [
    {
        "analyzerId": "string",
        "createdAt": "string",  // YYYY-mm-ddTHH:MM:SSZ
        "trainingData": {
            "containerUrl": "string",  // Blob container used for training data
            "kind": "string",  // blob
            "prefix": "string"  // Training data path prefix
        },
        "status": "string"  // Status of model | ok to use if "ready"
    }
  ],
  "message": "string",
  "success": true
}
```

### View schema of created model

**POST** `/doc-analyzer/api/v1/get-model/acu`  

**Request Headers**:  
*Authorization*: {Auth token}  
*X-Rest-Id(optional)*: {unique id to track rest api call} 
*Content-Type*: application/json

**Request Body**:  
```json
{
    "endpoint": "string",
    "analyzer_id": "string",
    "api_version": "2024-12-01-preview",  // Optional
    "access_key": "string"  // Optional
}
```

**Response Body**  
```json
{
  "data": [
    {
        "analyzerId": "string",
        "createdAt": "string",  // YYYY-mm-ddTHH:MM:SSZ,
        "config": {
            "returnDetails": true,
            "enableOcr": true,
            "enableLayout": true,
            "enableBarcode": false,
            "enableFormula": false,
            "disableContentFiltering": false
        },
        "fieldSchema": {
            "fields": {
                "<Field>": {
                    "type": "string",
                    "method": "extract",
                    "description": "string",
                },
            }
        },
        "trainingData": {
            "containerUrl": "string",  // Blob container used for training data
            "kind": "string",  // blob
            "prefix": "string"  // Training data path prefix
        },
        "warnings": ["string"],
        "status": "string",  // Status of model | ok to use if "ready",
        "scenario": "document"
    }
  ],
  "message": "string",
  "success": true
}
```

## Delete ACU model
### Delete single model

**DELETE** `/doc-analyzer/api/v1/delete-model/acu`  

**Request Headers**:  
*Authorization*: {Auth token}  
*X-Rest-Id(optional)*: {unique id to track rest api call} 
*Content-Type*: application/json

**Request Body**:  
```json
{
    "endpoint": "string",
    "analyzer_id": "string",
    "api_version": "2024-12-01-preview",  // Optional
    "access_key": "string"  // Optional
}
```

**Response Body**  
```json
{
  "data": null,
  "message": "string",
  "success": true
}
```

### Delete multiple models

**DELETE** `/doc-analyzer/api/v1/delete-models/acu`  

**Request Headers**:  
*Authorization*: {Auth token}  
*X-Rest-Id(optional)*: {unique id to track rest api call} 
*Content-Type*: application/json

**Request Body**:  
```json
{
    "acu_config": {
        "endpoint": "string",
        "api_version": "2024-12-01-preview",  // Optional
        "access_key": "string"  // Optional
    },
    "analyzer_ids": ["string"]
}
```

**Response Body**  
```json
{
  "data": null,
  "message": "string",
  "success": true
}
```

## Read services bus messages

**POST** `/doc-analyzer/api/v1/read-svc-bus-messages` 

**Request Headers**:  
*Authorization*: {Auth token}  
*X-Rest-Id(optional)*: {unique id to track rest api call} 
*Content-Type*: application/json

**Request Body**:  
```json
{
  "service_bus_config": {
    "fully_qualified_namespace": "string",
    "topic_name": "string",
    "named_access_key": {  // Optional
      "name": "string",
      "key": "string"
    },
    "transport_type": "amqp"  // Optional | amqp or amqp_over_websockets
  },
  "subscription": "string"
}
```

**Response Body**  
```json
{
  "data": [
    {
        "rest_id": "string",
        "on_step": 0,
        "total_steps": 0,
        "is_error": false,
        "is_completed": true,
        "is_recoverable": false,
        "error_message": null,
        "data": null 
    }
  ],
  "message": "string",
  "success": true
}
```

## Generate Manifest

Generates manifest json for all models deployment from a blob storage container.  
Both the `analyzer.json` and `train` folder should be placed under any child path
of analyzer-id named folder.  

Each json of list of json from this endpoint can be then used as payload to `/create-model/acu` endpoint.


**POST** `/doc-analyzer/api/v1/generate-manifest/acu` 

**Request Headers**:  
*Authorization*: {Auth token}  
*X-Rest-Id(optional)*: {unique id to track rest api call} 
*Content-Type*: application/json

**Request Body**:  
```json
{
  "acu_config": {
    "endpoint": "string",
    "api_version": "2024-12-01-preview",  // Optional
    "access_key": "string"  // Optional
  },
  "training_storage_container_sas_url": "string",  // Storage container SAS url where training data is placed. Should be generated with all permissions.
  "overwrite": false,  // Deletes existing model with same name before creating new one if set to true
  "send_status_update": false,
  "service_bus_config": {
    "fully_qualified_namespace": "string",
    "topic_name": "string",
    "named_access_key": {  // Optional
      "name": "string",
      "key": "string"
    },
    "transport_type": "amqp"  // Optional | amqp or amqp_over_websockets
  }
}
```

**Response Body**  
```json
{
  "data": [
    {
      "acu_config": {
        "endpoint": "string",
        "api_version": "2024-12-01-preview",
        "analyzer_id": "string",
        "access_key": "string"
      },
      "training_storage_container_sas_url": "string",
      "analyzer_template_blob_path": "string",
      "training_data_path_prefix": "string",
      "overwrite": false,
      "send_status_update": false,
      "service_bus_config": {
        "fully_qualified_namespace": "string",
        "topic_name": "string",
        "named_access_key": {
          "name": "string",
          "key": "string"
        },
        "transport_type": "amqp"
      }
    }
  ],
  "message": "string",
  "success": true
}
```