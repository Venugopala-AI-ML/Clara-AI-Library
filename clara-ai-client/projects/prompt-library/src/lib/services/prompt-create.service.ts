import { Injectable } from '@angular/core';
import { HttpWrapper, Globals } from '@kpmgclara-aichat-lib/aichatservices';
import { map, Observable } from 'rxjs';
import { v4 as uuidv4 } from 'uuid';

@Injectable({
  providedIn: 'root'
})
export class PromptCreateService {

  public baseUrl: string;
  constructor(private httpWrapper: HttpWrapper, private globals: Globals) {
    this.baseUrl = globals.hostApi;
  }


  setContext(){
    return this.globals.GetContext();
  }
  generateUserPrompt(payload: any, endpoint: string = 'ApplicationPromptLibaries/GenerateUserPrompt'): Observable<any> {
    // console.log(payload)
    var temp = {
      "PromptName": payload.name,
      "Persona": payload.persona,
      "Goal": payload.goal,
      "Instructions": payload.instructions,
      "Example": payload.example,
      "Context": this.setContext(),
    }
    return this.httpWrapper.post(this.baseUrl + endpoint,
      JSON.stringify(temp)).pipe((response: any) => {
        return response;
      });
  }
  getUUID(): string {
    return uuidv4().replaceAll('-', '');
  }
  getSendPrompts(payload: any, endpoint: string = 'UserSession'): Observable<any> {
    const guuid = this.getUUID();
        const _request = {
        "ID": guuid, // new <GUID>
        "DocType": "SUMMARY",
        "UserId": "",
        "CountryName": "US",
        "UserCountry": "",
        "ApplicationId": "",
        "LogType":"external", // Pass logtype as "external"
        "Agent":"", // Pass logtype as "promptimprover"
        "AgentId": "",
        "UserChatSession": [
          {
            "SessionId": guuid, // new <GUID> (same as ID field)
            "Name": payload.name,
            "CreatedDate": "2025-03-13T14:01:06.311Z",
            "ModifiedDate": "2025-03-13T14:01:06.311Z",
            "LastChatDate": "2025-03-13T14:01:06.311Z",
            "IsActive": true,
            "ApplicationId": "",
            "ChatSessionContext": [
            {
            "key": "",
            "value": ""
            }
            ],
            "FolderId": "",
            "": [
            ""
            ]
            }
            ],
            "Context": this.setContext(),
           }
    return this.httpWrapper.post(this.baseUrl + endpoint,
      JSON.stringify(_request)).pipe(map((response: any) => {
        return guuid;
      }));
  }
  savePrompt(payload: any, endpoint: string = 'ApplicationPromptLibaries/SaveUserPrompt'): Observable<any> {
    // console.log(payload);
    const guuid = this.getUUID();
    var temp = {
      "Id": guuid,
      "IsActive": true,
      // "CreatedOn": "0001-01-01T00:00:00",
      // "ModifiedOn": "0001-01-01T00:00:00",
      // "CreatedBy": "",
      // "ModifiedBy": "",
      "Name": payload.name,
      "Description": "",
      "Properties": {
      "PromptIdentifierId": "",
      "PromptType": "User",
      "PromptTier": "",
      "SortOrder": "",
      "CategoryId": "",
      "Category": "",
      "PrimaryCategory": "",
      "SubCategory": "0",
      "ExamplePrompt": "",
      "Shortprompt": payload.name,
      "LongPrompt": payload.prompt,
      "UpdatedPrompt": "",
      "PersonaId": "",
      "DatasourceId": "",
      "Ranking": "0",
      "PostiveCount": "",
      "NegativeCount": "",
      "StatusId": "1",
      "PublishTypeId": "",
      "ConversationStyleId": "",
      "ConversationTemperature": ""
      
      },
      "Tags": [
        {
        "Key": "",
        "Value":[""]
        }
       ],
      "ValidationMessage": ""
     }
    return this.httpWrapper.post(this.baseUrl + endpoint,
      JSON.stringify(temp)).pipe((response: any) => {
        return response;
      });
    }

  generatePrompt(payload: any, endpoint: string = 'Chat/GeneratePrompt'): Observable<any> {
    // console.log(payload);
    const guuid = this.getUUID();
    var temp = {
      "PromptName": payload.name,
      "Persona": payload.persona,
      "Goal": payload.goal,
      "Instructions": payload.instructions,
      "Example": payload.example,
      "Context": this.setContext(),
      "chatRequest": {
        "history": [
          {
            "user": "",
            "bot": ""
          }
        ],
        "approach": "rrr",
        "overrides": {
          "promptTemplate": ""
        },
        "promptPersonaId": "",
        "dataSourceId": "",
        "datasourceProvider": "NativePlugin",
        "DatasourceFilters": [],
        "chatSessionId": "",        
        "EnableStreaming": false,
        "connectionId": "",
        "ChatId": guuid,
        "PromptLibraryIdentifierId": "",
        "PromptLibraryId": "",
        "LanguageUsed": "en-US",
        "ChatSessionContext": [],
        "ChatHistoryId": guuid,
        "EnableAddChatHistoryOnServer": true,
        "IsFileUploaded": "",
        "ConversationStyle": "focused",
        "ModelSelector": "gpt_4o"
      }
    }
    return this.httpWrapper.post(this.baseUrl + endpoint,
      JSON.stringify(temp)).pipe((response: any) => {
        return response;
      });
  }
  getPersona(endpoint: string = 'ApplicationPromptPersona/GetAll'): Observable<any> {
     const _request = this.setContext();
    return this.httpWrapper.post(this.baseUrl + endpoint,
      JSON.stringify(_request)).pipe((response: any) => {
        return response;
      });
  }

  getSupportLLM(endpoint: string = 'AiIntegration/GetSupportedLLMModels'): Observable<any> {
    const _request = this.setContext();
    return this.httpWrapper.post(this.baseUrl + endpoint,
      JSON.stringify(_request)).pipe((response: any) => {
        return response;
      });
  }


  getApplicationSettings(endpoint: string = '/ApplicationSettings'): Observable<any> {
    const _request = this.setContext();
   
   return this.httpWrapper.post(this.baseUrl + endpoint,
     JSON.stringify(_request)).pipe((response: any) => {
       return response;
     });
 }

 editSavePrompt(payload:any,endpoint: string = 'ApplicationPromptLibaries/SaveUserPrompt'): Observable<any> {
 return this.httpWrapper.post(this.baseUrl + endpoint,
  JSON.stringify(payload)).pipe((response: any) => {
     return response;
   });
}

deleteRuns( ids: string,endpoint: string = 'ApplicationPromptLibaries/',): Observable<any> {
    const body = ids;
    return this.httpWrapper.delete(this.baseUrl + endpoint + body).pipe((response: any) => {
      return response;
    });
  }
  savePromptIdea(payload:any, endpoint: string = 'ApplicationPromptLibaries/SaveUserPrompt'): Observable<any> {
   return this.httpWrapper.post(this.baseUrl + endpoint,
     JSON.stringify(payload)).pipe((response: any) => {
       return response;
     });
 }
}
