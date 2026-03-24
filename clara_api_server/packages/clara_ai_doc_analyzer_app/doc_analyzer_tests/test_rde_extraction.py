import pytest
from os import environ as env

import requests
from azure.identity import DefaultAzureCredential

api_endpoint = env.get("API_ENDPOINT", "http://localhost:5000/doc-analyzer/api/v1")
scope = env.get("SCOPE", "https://management.azure.com/.default")
blob_endpoint = env["BLOB_ENDPOINT"]
output_container = "doc-analyzer-output"
if env.get("AUTH", "False").lower() in ('true', '1'):
    default_credential = DefaultAzureCredential()
    print(scope)
    token = default_credential.get_token(scope).token
else:
    token = ""

headers = {"Authorization": token}

proxies = {
        'http': 'http://usmdcsbrcache00.us.kworld.kpmg.com:80',
        'https': 'http://usmdcsbrcache00.us.kworld.kpmg.com:80'
    }
    

def test_healthcheck():
    response = requests.get(api_endpoint + "/health-check", headers=headers, 
                            # proxies=proxies
                            verify=False
                            )
    if response.status_code == 200:
        print(f"Request successful | Response: {response.json()}")
        assert True
    else:
        print(f"Request failed | Status: {response.status_code} | Response: {response.text}")
        assert False

def test_rde_extraction_using_llm_request_submission():
    bank_statement_rdes = {"doc_type_id":26,
                            "selected_rdes":[1096,1097,1098,1099,1100,1101,1102,1103,1104,1105,1106,1107,1108,1109,1110,1111],
                            "custom_rdes":[{"name": "Account Number", "description": "Account number in the statement"}]}
    credit_agreement_rdes = {"doc_type_id":25,"selected_rdes":[632,633,634,635,636,637,638,639,640,641,642,643,644,645,646,647,648,649,650,651,652,653,654,655,656,657,658,659,660,661,662,663,664,665,666,667,668,669,670,671,672,673,674,675,676,677,678,679,680,681,682,683,684],"custom_rdes":[{"name":"Price","description":"price"}]}
    report_409A = {"doc_type_id":24,"selected_rdes":[629,630,631,632,633,634,635,636,637,638,639,640,641,642,643,644,645,646,647,648,649,650,651,652,653,654,655,656,657,658,659,660,661,662,663],"custom_rdes":[{"name":"Report Title","description":"Title of the report"}]}
    json_data = {
        # Bank Statement
        "doc_type_input_rdes": bank_statement_rdes,
        "blob_config": {
            "endpoint": blob_endpoint,
            "source_blob_container": "doc-analyzer-input",
            "source_blob_path": "bank-statement-di-json-result.json",
            # "source_blob_path": "Credit Agreement_Example 1_The Bears Club KPMG RA Linesheet - Copy.json",
            # "source_blob_path": "409A-di-json-result.json",
            "output_blob_container": output_container
        }
    }
    response = requests.post(api_endpoint + "/extract-rdes/llm", json=json_data, headers=headers,
    # proxies=proxies
    verify=False
    )
    if response.status_code == 200:
        request_id = response.headers['X-Rest-Id']
        print(f"Request successful | Response: {response.json()} | RequestId: {request_id}")
        assert True
    else:
        print(f"Request failed | Status: {response.status_code} | Response: {response.text}")
        assert False




def test_rde_extraction_using_acu_request_submission():
    bank_statement_rdes = {"doc_type_id":26,
                            "selected_rdes":[1096,1097,1098,1099,1100,1101,1102,1103,1104,1105,1106,1107,1108,1109,1110,1111],
                            "custom_rdes":[{"name": "Account Number", "description": "Account number in the statement"}]}
    credit_agreement_rdes = {"doc_type_id":25,"selected_rdes":[632,633,634,635,636,637,638,639,640,641,642,643,644,645,646,647,648,649,650,651,652,653,654,655,656,657,658,659,660,661,662,663,664,665,666,667,668,669,670,671,672,673,674,675,676,677,678,679,680,681,682,683,684],"custom_rdes":[{"name":"Price","description":"price"}]}
    report_409A = {"doc_type_id":24,"selected_rdes":[629,630,631,632,633,634,635,636,637,638,639,640,641,642,643,644,645,646,647,648,649,650,651,652,653,654,655,656,657,658,659,660,661,662,663],"custom_rdes":[{"name":"Report Title","description":"Title of the report"}]}
    json_data = {
        # Bank Statement
        "doc_type_input_rdes": bank_statement_rdes,
        "blob_config": {
            "endpoint": blob_endpoint,
            "source_blob_container": "doc-analyzer-input",
            "source_blob_path": "Bank-Statement-Template-4-TemplateLab_2.pdf",
            # "source_blob_path": "Credit Agreement_Example 1_The Bears Club KPMG RA Linesheet - Copy.json",
            # "source_blob_path": "409A-di-json-result.json",
            "output_blob_container": output_container
        },
        "acu_config": {
            "analyzer_id": "BankStatement_Model_1_V1_Eng"
        }
    }
    response = requests.post(api_endpoint + "/extract-rdes/acu", json=json_data, headers=headers,
    # proxies=proxies
    verify=False
    )
    if response.status_code == 200:
        request_id = response.headers['X-Rest-Id']
        print(f"Request successful | Response: {response.json()} | RequestId: {request_id}")
        assert True
    else:
        print(f"Request failed | Status: {response.status_code} | Response: {response.text}")
        assert False

def test_generate_workpaper():
    json_data = {
        "blob_config": {
            "endpoint": blob_endpoint,
            "source_blob_container": "generate-workpaper-input",
            "source_blob_path": "extracted-rde_2doc.json",
            "output_blob_container": output_container
        }
    }
    response = requests.post(api_endpoint + "/generate-workpaper", json=json_data, headers=headers,
    # proxies=proxies
    verify=False
    )
    if response.status_code == 200:
        request_id = response.headers['X-Rest-Id']
        print(f"Request successful | Response: {response.json()} | RequestId: {request_id}")
        assert True
    else:
        print(f"Request failed | Status: {response.status_code} | Response: {response.text}")
        assert False