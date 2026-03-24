import { Injectable } from '@angular/core';
import { HttpWrapper, Globals } from '@kpmgclara-aichat-lib/aichatservices';
import { Observable } from 'rxjs';

@Injectable({
  providedIn: 'root'
})
export class AgentLibraryService {

  public baseUrl: string = '';

  constructor(private httpWrapper: HttpWrapper, private globals: Globals) {
    this.baseUrl = globals.hostApi;
  }

  setContext(){
    return this.globals.GetContext();
  }
  getAllAgents(visibilityState:Array<number>=[],endpoint: string = 'Agent/GetAll'): Observable<any> {

       if (visibilityState.length > 0) {
      const queryString = visibilityState
        .map(val => `visibilityState=${val}`)
        .join('&');
      endpoint += `?${queryString}`;
    }
    const _request = this.setContext();
    return this.httpWrapper.post(this.baseUrl + endpoint,
      JSON.stringify(_request)).pipe((response: any) => {
        return response;
      });
  }
  uploadFile(generated_guid: string,formData:any, endpoint: string = `FileStorage/Agent/`): Observable<any> {
    // const _request = {
    //   "context": this.globals.GetContext()
    // }

    const _request = {
      //"context": [{"Language":"en-US"},{"key":"Country","value":"US"},{"key":"SCREEN.TYPE","value":"Standalone"}],
      "file":formData
    }
    return this.httpWrapper.UploadFile(this.baseUrl + endpoint + generated_guid,
      formData).pipe((response: any) => {
        return response;
      });
  }

  validateWebContent(item: string, endpoint: string = 'Validation/weburl'): Observable<any> {
    return this.httpWrapper.post(this.baseUrl + endpoint,
      JSON.stringify(item)).pipe((response: any) => {
        return response;
      });
  }

  validatSharePoint(item: string,endpoint: string = 'Validation/sharepointurl'): Observable<any> {
    return this.httpWrapper.post(this.baseUrl + endpoint,
      JSON.stringify(item)).pipe((response: any) => {
        return response;
      });
  }
  deleteFile(agentId:string, fileId: string,  endpoint: string = `Agent/DeleteFile/${agentId}/File/${fileId}`): Observable<any> {
    return this.httpWrapper.delete(this.baseUrl + endpoint).pipe((response: any) => {
        return response;
      });
  }

  getTools(endpoint: string = 'ToolCatalog'): Observable<any> {
    return this.httpWrapper.get(this.baseUrl + endpoint).pipe((response: any) => {
        return response;
      });
  }

  getModels(endpoint: string = 'AiIntegration/GetSupportedLLMModels'): Observable<any> {
   const _request = this.setContext();
    return this.httpWrapper.post(this.baseUrl + endpoint,
      JSON.stringify(_request)).pipe((response: any) => {
        return response;
      });
  }
  saveAgent(agent: any, endpoint: string = 'Agent/Create'): Observable<any> {
    return this.httpWrapper.post(this.baseUrl + endpoint,
      JSON.stringify(agent)).pipe((response: any) => {
        return response;
      });
  }
  editAgent(agent: any, endpoint: string = 'Agent'): Observable<any> {
    return this.httpWrapper.put(this.baseUrl + endpoint,
      JSON.stringify(agent)).pipe((response: any) => {
        return response;
      });
  }
  
  getAgentById(agentId: string, endpoint: string = `Agent/Edit/${agentId}`): Observable<any> {
    return this.httpWrapper.get(this.baseUrl + endpoint).pipe((response: any) => {
        return response;
      });
  }

  cancelAgent(agentId: string,endpoint: string = `Agent/Cancel/${agentId}`): Observable<any> {
    return this.httpWrapper.post(this.baseUrl + endpoint).pipe((response: any) => {
        return response;
      });
  }
  publishAgent(agentId: string,endpoint: string = `Agent/Publish/${agentId}`): Observable<any> {
    return this.httpWrapper.post(this.baseUrl + endpoint).pipe((response: any) => {
        return response;
      });
  }

  getAgentStatusByID(agentId: string, endpoint: string = `Agent/State/${agentId}`): Observable<any> {
    return this.httpWrapper.get(this.baseUrl + endpoint).pipe((response: any) => {
        return response;
      });
  }
  getCYOATool(endpoint: string = `ToolCatalog/GetCYOATools`): Observable<any> {
    return this.httpWrapper.get(this.baseUrl + endpoint).pipe((response: any) => {
       return response;
      });
  }

  deleteAgent(agentId:string,endpoint: string = `Agent/Delete/${agentId}`): Observable<any> {
    return this.httpWrapper.delete(this.baseUrl + endpoint).pipe((response: any) => {
        return response;
      });
  }
  getFunctionalArea(endpoint: string = 'MetaData/AgentLibrary'): Observable<any> {
    const _request = this.setContext();
    return this.httpWrapper.post(this.baseUrl + endpoint,
      JSON.stringify(_request)).pipe((response: any) => {
        return response;
      });
  }

  
}
