import { Injectable } from '@angular/core';
import { Globals, HttpWrapper } from '@kpmgclara-aichat-lib/aichatservices';
import { Observable } from 'rxjs';
import { v4 as uuidv4 } from 'uuid';

@Injectable({
  providedIn: 'root'
})
export class FeedbackPageService {

  setContext(){
    return this.globals.GetContext();
  }
  public baseUrl: string;
  public endpoint: string = 'ApplicationFeedback/AddFeedback';
  constructor(private httpWrapper: HttpWrapper, private globals: Globals) {
    this.baseUrl = globals.hostApi;
  }

  getUUID(): string {
    return uuidv4().replaceAll('-', '');
  }

  addNewFeedack(feedback: any): Observable<any> {
    const context = this.setContext();
    const _request = { ...feedback, "Context": context }
    return this.httpWrapper.post(this.baseUrl + this.endpoint, JSON.stringify(_request)).pipe((response: any) => {
      return response;
    });
  }

}
