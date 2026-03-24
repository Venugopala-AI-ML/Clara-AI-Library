import { Injectable } from '@angular/core';
import { HttpWrapper, Globals } from '@kpmgclara-aichat-lib/aichatservices';
import { Observable } from 'rxjs';


@Injectable({
  providedIn: 'root'
})
export class DashboardService {

  setContext(){
    return this.globals.GetContext();
  }

  public baseUrl: string;
  constructor(private httpWrapper: HttpWrapper, private globals: Globals) {
    this.baseUrl = globals.hostApi;
  }

  getDashboardTable(endpoint: string = 'ActivityDashboard', fromDate: string, toDate: string, agentId: string = '', runId: string = '', folderId: string = ''): Observable<any> {
    const _request = {
      "Context": this.setContext(),
      FromDate: fromDate,
      ToDate: toDate,
      "AgentId": agentId,
      "AgentRunId": runId,
      "AgentFolderId": folderId
    }
    return this.httpWrapper.post(this.baseUrl + endpoint,
      JSON.stringify(_request)).pipe((response: any) => {
        return response;
      });
  }
  downloadDashboardfile(requestId: string, endpoint: string = 'ChatHistory/DownloadChat'): Observable<any> {
    const request = {
      "Context": [
        { "Language": "" },
        { "key": "Country", "value": "US" },
        { "key": "SCREEN.TYPE", "value": "Standalone" }],
      "SessionId": requestId,//SessionId is the AgentRunId
      "Type": "agentrun"//Download the session history of a specific AgentRun based on the given AgentRunId
    }

    return this.httpWrapper.getBlob(this.baseUrl + endpoint,
      JSON.stringify(request)).pipe((response: any) => {
        return response;
      });
  }

  // deleteRun(requestId: string, endpoint: string = 'ActivityDashboard/Agent/'): Observable<any> {
  //   return this.httpWrapper.delete(this.baseUrl + endpoint + requestId).pipe((response: any) => {
  //     return response;
  //   });
  // }

  deleteRuns(endpoint: string = 'ActivityDashboard/AgentRuns', ids: string[]): Observable<any> {
    const body = ids;
    return this.httpWrapper.delete(this.baseUrl + endpoint, body).pipe((response: any) => {
      return response;
    });
  }





  deleteDashboardTable(endpoint: string = '/ActivityDashboardControlller/GetAll'): Observable<any> {
    const _request = {
      "Context": this.setContext()
    }
    return this.httpWrapper.post(this.baseUrl + endpoint,
      JSON.stringify(_request)).pipe((response: any) => {
        return response;
      });
  }



}
