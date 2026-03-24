import { Injectable } from '@angular/core';
import { ConversationRequest } from '../model/conversation-request.model';
import { Observable, Subject } from 'rxjs';
import { v4 as uuidv4 } from 'uuid';
import { Globals, HttpWrapper, SignalRService } from '@kpmgclara-aichat-lib/aichatservices';
import { map } from 'rxjs/operators';

@Injectable({
  providedIn: 'root'
})
export class PromptImproverService {

  setContext(){
    return this.globals.GetContext();
  }
  public baseUrl: string;
  connectionId: string | null = '';
  constructor(private globals: Globals, private httpWrapper: HttpWrapper, private signalRService: SignalRService) {
    this.baseUrl = globals.hostApi;
   }
  getUUID(): string {
    return uuidv4().replaceAll('-', '');
  }
    getSendPrompts(userInput: string, agentId: string | undefined, agentInput?: string | undefined,  endpoint: string = 'UserSession'): Observable<any> {
    const guuid = this.getUUID();
    const _request = {
        "ID": guuid, // new <GUID>
        "DocType": "SUMMARY",
        "UserId": "",
        "CountryName": "US",
        "UserCountry": "",
        "ApplicationId": "",
        "LogType":"external", // Pass logtype as "external"
        "Agent":agentInput, // Pass logtype as "promptimprover"
        "AgentId": agentId,
        "UserChatSession": [
          {
            "SessionId": guuid, // new <GUID> (same as ID field)
            "Name": userInput,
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

  getImprovedPrompts(request: ConversationRequest,corelationSessionId: string | undefined): Observable<any> {
    const newGuuid = this.getUUID();
    const endpoint = corelationSessionId ? `Chat/PromptImprover/${corelationSessionId}` : 'Chat/PromptImprover';

    return this.httpWrapper.post(this.baseUrl + endpoint,
      JSON.stringify(request)).pipe((response: any) => {
        return response;
      });
  }
}