# Document Analyzer Clara AI v5 Python Backend REST API Documentation
This document provides REST API requirements from python backend.

## Submit RDE extraction using LLM request
**POST** `/doc-analyzer/api/v1/extract-rdes/llm`  
 
**Request Headers**:  
*Authorization*: {Auth token}  
*X-Rest-Id(optional)*: {unique id to track rest api call}  

**Request Body**
```json
{
  "doc_type_input_rdes": {
    "doc_type_id": 0,
    "selected_rdes": [  // at least one of selected_rdes or custom_rdes should be provided
      0
    ],
    "custom_rdes": [
      {
        "name": "string",
        "description": "string"
      }
    ]
  },
  "blob_config": {
    "endpoint": "string",
    "source_blob_container": "string",
    "source_blob_path": "string",
    "output_blob_container": "string"
  },
  "send_status_update": false,
  "status_message_data": {},
  "service_bus_config": {
    "fully_qualified_namespace": "string",
    "topic_name": "string"
  },
  "llm_config": {         // optional
    "endpoint": "string",  // endpoint will be picked up from environment variable by default
    "model": "string" // model will be picked up from environment variable by default
  }
}
```

**Blob Input**  
Below is the json structure of document analyzer result json which should be present in blob storage  
```json
{
    "apiVersion": "string",
    "modelId": "string",
    "stringIndexType": "string",
    "content": "string",
    "pages": [
        {
            "pageNumber": 0,
            "angle": 0.0,
            "width": 0.0,
            "height": 0,
            "unit": "string",
            "words": [
                {
                    "content": "string",
                    "polygon": [
                        0.0,
                        0.0,
                        0.0,
                        0.0,
                        0.0,
                        0.0,
                        0.0,
                        0.0
                    ],
                    "confidence": 0.0,
                    "span": {
                        "offset": 0,
                        "length": 0
                    }
                }
            ],
            "lines": [
                {
                    "content": "string",
                    "polygon": [
                        0.0,
                        0.0,
                        0.0,
                        0.0,
                        0.0,
                        0.0,
                        0.0,
                        0.0
                    ],
                    "spans": [
                        {
                            "offset": 0,
                            "length": 0
                        }
                    ]
                }
            ],
            "spans": [
                {
                    "offset": 0,
                    "length": 0
                }
            ]
        }
    ],
    "tables": [
        {
            "rowCount": 0,
            "columnCount": 0,
            "cells": [
                {
                    "rowIndex": 0,
                    "columnIndex": 0,
                    "content": "string",
                    "boundingRegions": [
                        {
                            "pageNumber": 0,
                            "polygon": [
                                0.0,
                                0.0,
                                0.0,
                                0.0,
                                0.0,
                                0.0,
                                0.0,
                                0.0
                            ]
                        }
                    ],
                    "spans": [
                        {
                            "offset": 0,
                            "length": 0
                        }
                    ],
                    "elements": [
                        "string"
                    ]
                }
            ]
        }
    ],
    "paragraphs": [
        {
            "spans": [
                {
                    "offset": 0,
                    "length": 0
                }
            ],
            "boundingRegions": [
                {
                    "pageNumber": 0,
                    "polygon": [
                        0.0,
                        0.0,
                        0.0,
                        0.0,
                        0.0,
                        0.0,
                        0.0,
                        0.0
                    ]
                }
            ],
            "content": "string"
        }
    ],
    "styles": [
        {
            "confidence": 0.0,
            "spans": [
                {
                    "offset": 0,
                    "length": 0
                }
            ],
            "isHandwritten": true
        }
    ],
    "contentFormat": "string",
    "sections": [
        {
            "spans": [
                {
                    "offset": 0,
                    "length": 0
                },
                {
                    "offset": 0,
                    "length": 0
                }
            ],
            "elements": [
                "string"
            ]
        }
    ],
    "figures": [
        {
            "id": "string",
            "boundingRegions": [
                {
                    "pageNumber": 0,
                    "polygon": [
                        0.0,
                        0.0,
                        0.0,
                        0.0,
                        0.0,
                        0.0,
                        0.0,
                        0.0
                    ]
                }
            ],
            "spans": [
                {
                    "offset": 0,
                    "length": 0
                }
            ],
            "elements": [
                "string"
            ]
        }
    ]
}

```

**Response Headers**  
*X-Rest-Id*: {Same as provided in request header. If not provided, a new uuid to track.}  

**Response Body**  
```json
{
  "data": "string",  // expected output blob path after processing
  "message": "string",
  "success": true
}
```

**Blob Output**  
Below is the json structure of file which will be saved blob storage.  
```json
{
  "doc_rdes": [
    {
      "id": 0,
      "name": "string",
      "value": "string",
      "coords": {
        "x": 0.0,
        "y": 0.0,
        "height": 0.0,
        "width": 0.0,
        "page": 0
      },
      "confidence": 0.0 // optional
    }
  ],
  "table_rdes": [
    {
      "table_name": "string",
      "cols": [
        {
          "id": 0,
          "name": "string"
        }
      ],
      "rows": [
        [
          {
            "value": "string",
            "coords": {
              "x": 0.0,
              "y": 0.0,
              "height": 0.0,
              "width": 0.0,
              "page": 0
            },
            "confidence": 0.0 // optional
          }
        ]
      ]
    }
  ]
}
```

## Submit RDE extraction using ACU request
**POST** `/doc-analyzer/api/v1/extract-rdes/acu`  
 
**Request Headers**:  
*Authorization*: {Auth token}  
*X-Rest-Id(optional)*: {unique id to track rest api call}  

**Request Body**
```json
{
  "doc_type_input_rdes": {
    "doc_type_id": 0,
    "selected_rdes": [
      0
    ]
  },
  "blob_config": {
    "endpoint": "string",
    "source_blob_container": "string",
    "source_blob_path": "string",
    "output_blob_container": "string"
  },
  "send_status_update": false,
  "status_message_data": {},
  "service_bus_config": {
    "fully_qualified_namespace": "string",
    "topic_name": "string"
  },
  "acu_config": {         // optional
    "endpoint": "string",  // endpoint will be picked up from environment variable by default
    "analyzer_id": "string" // analyzer_id will be picked up from master data based on `doc_type_id`
  }
}
```

**Blob Input**
PDF file should be provided in blob storage.

**Response Headers**  
*X-Rest-Id*: {Same as provided in request header. If not provided, a new uuid to track.}  

**Response Body**  
```json
{
  "data": "string",    // expected output blob path after processing
  "message": "string",
  "success": true
}
```

**Blob Output**  
Below is the json structure of file which will be saved blob storage.  
```json
{
  "doc_rdes": [
    {
      "id": 0,
      "name": "string",
      "value": "string",
      "coords": {
        "x": 0.0,
        "y": 0.0,
        "height": 0.0,
        "width": 0.0,
        "page": 0
      },
      "confidence": 0.0 // optional
    }
  ],
  "table_rdes": [
    {
      "table_name": "string",
      "cols": [
        {
          "id": 0,
          "name": "string"
        }
      ],
      "rows": [
        [
          {
            "value": "string",
            "coords": {
              "x": 0.0,
              "y": 0.0,
              "height": 0.0,
              "width": 0.0,
              "page": 0
            },
            "confidence": 0.0 // optional
          }
        ]
      ]
    }
  ]
}
```

## Generate Workpaper request
**POST** `/doc-analyzer/api/v1/generate-workpaper`  
 
**Request Headers**:  
*Authorization*: {Auth token}  
*X-Rest-Id(optional)*: {unique id to track rest api call}  

**Request Body**
```json
{
  "blob_config": {
    "endpoint": "string",
    "source_blob_container": "string",
    "source_blob_path": "string",
    "output_blob_container": "string"
  }
}
```

**Blob Input**  
Below is the json structure of file which should be provided in blob storage.  
```json
{
  "author": "string",
  "doctype_rde_list": [
    {
      "doc_type_id": 0,
      "doc_name": "string",
      "rdes": {
        "doc_rdes": [
          {
            "id": 0,
            "name": "string",
            "value": "string",
            "coords": {
              "x": 0.0,
              "y": 0.0,
              "height": 0.0,
              "width": 0.0,
              "page": 0
            },
            "confidence": 0.0
          }
        ],
        "table_rdes": [
          {
            "table_name": "string",
            "cols": [
              {
                "id": 0,
                "name": "string"
              }
            ],
            "rows": [
              [
                {
                  "value": "string",
                  "coords": {
                    "x": 0.0,
                    "y": 0.0,
                    "height": 0.0,
                    "width": 0.0,
                    "page": 0
                  },
                  "confidence": 0.0
                }
              ]
            ]
          }
        ]
      }
    }
  ]
}
```

**Response Headers**  
*X-Rest-Id*: {Same as provided in request header. If not provided, a new uuid to track.}  

**Response Body**  
```json
{
  "data": "string",    // expected output blob path after processing
  "message": "string",
  "success": true
}
```

