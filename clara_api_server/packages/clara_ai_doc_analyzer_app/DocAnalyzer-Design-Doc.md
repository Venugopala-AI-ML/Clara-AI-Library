# Document Analyzer Design Document
This document provides details on architectural design of Document Analyzer.


## Introduction
Document Analyzer is a module which allows user to upload document and extract Relevant Data Elements (RDE) in interactive manner. It also allows user to generate consolidated list of RDEs they verified into an excel called workpaper.

Below python APIs are present in Document Analyzer and meant to be called from Clara AI .Net application:  
- RDE extraction using LLM
- RDE extraction using Azure Content Understanding
- Generate Workpaper

## RDE Extraction using LLM
- Client submits request to **Clara AI .Net Backend**.
- Clara AI .Net Backend calls RAG pipeline to get **Document Intelligence (DI)** result json uploaded to blob storage.
- Clara AI .Net Backend submits message to **Azure Service Bus (SB)** with **Cosmos DB** and input RDE details.
- A SB triggered **Azure Function App** calls the **Extraction API at python backend** with output **Cosmos DB details** (DB url, container and document) and input RDE details. (Master data and LLM prompt’s Cosmos DB details will reside in python backend itself)
- After validating the request, extraction API sends output Cosmos DB document id in response and continues execution in **FastAPI’s background task**.
- It **calls LLM for RDEs**.
- After getting response from LLM, it maps the RDEs with input DI result to get the **coordinates**.
- It keeps updating the status in SB.
- On completion, it inserts the **output extracted RDEs in Cosmos DB**.

<div style="text-align: center;">
    <img src="./docs/images/extract-rde-llm.svg" width="700" alt="Architecture Diagram">
</div>

## RDE Extraction using Content Understanding
- Client submits request to **Clara AI .Net Backend**.
- Clara AI .Net Backend submits message to **Azure Service Bus (SB)** with output Cosmos DB details and input RDE details. (Master data Cosmos DB details will reside in python backend itself)
- A SB triggered Azure Function App calls the **Extraction using Content Understanding API at python backend** with CU model to be used and input RDE details.
- After validating the request, extraction API sends output Cosmos DB document id in response and continues execution in **FastAPI’s background task**.
- It calls **Azure Content Understanding (CU)** to get the extracted RDEs.
- It keeps updating the status in SB.
- On completion, it inserts the **output extracted RDEs in Cosmos DB**.

<div style="text-align: center;">
    <img src="./docs/images/extract-rde-acu.svg" width="700" alt="Architecture Diagram">
</div>

## Generate Workpaper
- Client will submit request to **Clara AI .Net Backend**. 
- Clara AI .Net backend will call **Workpaper Generation (WG) API at python backend** with annotated documents’ blob details and updated rde’s **Cosmos DB details**.
- **Considering that no long running task is involved** in this API, so this API should be able to provide response synchronously within first call itself. Thus, **the WG API will upload the zip of excel and annotated documents to blob storage and provide blob path as response**.

<div style="text-align: center;">
    <img src="./docs/images/generate-workpaper.svg" width="700" alt="Architecture Diagram">
</div>

## Key Points
- RAG app should upload the **DI result to blob storage in JSON** to keep it language agnostic. Comparison has been done between pickle and JSON format of DI result. It was found that pickle version doesn’t save much storage as compared to JSON. But JSON should be saved without formatting and indentation because that increases the space usage drastically.
- We are currently considering that **workpaper generation should not require to run in background** as there are no long running tasks involved and also based on experience with existing doc pilot application.
- There is no AI involved during workpaper API, it can be kept in Clara AI dotnet side. But to keep the ownership of module at one place, it is being kept in python backend.
- **Business will train** required **models for Content Understanding**.
- As models for all document types may not be available, so Clara AI .Net will have to keep the models in DB, based on user **request if document type is out of one of trained models** then it will submit message for **Extraction using CU otherwise it will submit message for Extraction using LLM**.
- Authentication between Clara API Backend to Python Backend will happen using **Client ID and Secret**. For connecting to Azure Services managed identity based authentication will be followed.
