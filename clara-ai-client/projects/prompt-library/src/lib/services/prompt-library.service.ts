import { Injectable } from '@angular/core';
import { HttpWrapper, Globals } from '@kpmgclara-aichat-lib/aichatservices';
import { Observable } from 'rxjs';


@Injectable({
  providedIn: 'root'
})
export class PromptLibraryService {

  public baseUrl: string;
  public standardSetter:any;
  constructor(private httpWrapper: HttpWrapper, private globals: Globals) {
    this.baseUrl = globals.hostApi;
  }

  setContext(){
    return this.globals.GetContext();
  }
  getPublishedPrompts(endpoint: string = 'ApplicationPromptLibaries/PromptType/Global'): Observable<any> {
    const _request = {
      "context": this.setContext(),
      "pageNumber": 1,
      "pageSize": 1000,
    }
    return this.httpWrapper.post(this.baseUrl + endpoint,
      JSON.stringify(_request)).pipe((response: any) => {
        return response;
      });
  }

  getMyPrompts(endpoint: string = 'ApplicationPromptLibaries/PromptType/User'): Observable<any> {
   console.log(this.globals.GetContext())
    const _request = {
      "context": this.setContext(),
      "pageNumber": 1,
      "pageSize": 1000,
    }
    return this.httpWrapper.post(this.baseUrl + endpoint,
      JSON.stringify(_request)).pipe((response: any) => {
        return response;
      });
  }

  getMetaDataFilters(endpoint: string = 'ApplicationPromptLibaries/DataFilter'): Observable<any> {
    const _request = {
      "context": this.globals.GetContext()
     }     
    return this.httpWrapper.post(this.baseUrl + endpoint,
      JSON.stringify(_request)).pipe((response: any) => {
      
        return response;
      });
  }

  getPromptConfig(endpoint: string = 'ApplicationWorkSpace/GetAll/PromptLibraryMenuGroup'): Observable<any> {
    console.log(this.globals.GetContext())
     return this.httpWrapper.post(this.baseUrl + endpoint,
       JSON.stringify( [{
        "Context": [
          { "Language": "en-US" },
          { "key": "Country", "value": "US" },
          { "key": "SCREEN.TYPE", "value": "Standalone" }],
      }])).pipe((response: any) => {
         return response;
       });
   }
}
