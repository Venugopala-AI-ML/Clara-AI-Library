# ACU Model Deployment Workflow
This document describes the process of Azure Content Understanding (ACU) model deployment through workflow.

## Pre-requisite
All model data should be migrated to Global storage in one container (preferred container name `acu-analyzers`). Azure storage explorer can be used for this purpose. Model data should be kept in model specific folder inside same container e.g.  
container-name:  
    └─── analyzer-id  
    &nbsp;&nbsp;└─── analyzer-data  

## Setup
- Install python 3.11.7 if not already installed.  
- Create virtual environment using below command:  
```shell
python -m venv venv
```
- Activate the virtual environment (windows):  
```shell
venv\scripts\activate
```
- Install required libraries:  
```shell
pip install -r requirements.txt
```
- Set below environment variables:  

| Name             | Description                       | Default                      | CLI Flag |
| ---------------- | --------------------------------- | ---------------------------- | ----------- |
| AZ_TENANT_ID     | Azure tenant id | | --tenant-id |
| AZ_CLIENT_ID     | Azure client id | | --client-id |
| AZ_CLIENT_SECRET | Azure client secret | | --client-secret |
| LOG_LEVEL        | Logging level | INFO | --log-level |
| API_ENDPOINT     | Endpoint of doc-analyzer python API | http://localhost:5000/doc-analyzer/api/v1 | --api-endpoint
| ACU_ENDPOINT     | Endpoint for ACU resource | | --acu-endpoint |
| ACU_KEY          | Access key for ACU resource | | --acu-key |
| SVC_BUS_CONN_STR  | Azure service bus connection string with embedding access key | | --svc-bus-conn-str |
| SVC_BUS_TRANSPORT_TYPE | Transport type for service bus communication, amqp or amqp_over_websockets | amqp | --svc-bus-transport-type |
| SVC_BUS_RETRY_LIMIT | Retry limit to get successful status message from service bus | 20 | --svc-bus-retry-limit |
| SVC_BUS_RETRY_INTERVAL | Retry interval in seconds for getting successful status message from service bus | 3 | --svc-bus-retry-interval |

## Deploy all models
To deploy all the models present in a storage container, execute `manage_acu_models.py` with storage container's SAS url:

```shell
python manage_acu_models.py "{sas-url}"
```

If you want to overwrite the existing models, pass `--overwrite` flag:

```shell
python manage_acu_models.py --overwrite "{sas-url}"
```

## Deploy one model
To deploy single model present in a storage container, execute `manage_acu_models.py` with storage container's SAS url with `--analyzer-id` flag and pass analyzer-id of the model:  

```shell
python manage_acu_models.py --analyzer-id "{analyzer-id}" "{sas-url}"
```

If you want to overwrite the existing model, pass `--overwrite` flag:

```shell
python manage_acu_models.py --overwrite --analyzer-id "{analyzer-id}" "{sas-url}"
```

**Note**: Last argument should always be storage container's SAS url.