import { Component } from '@angular/core';
import { Router } from '@angular/router';

@Component({
  selector: 'app-callback',
  templateUrl: './callback.component.html',
  styleUrls: ['./callback.component.css']
})
export class CallbackComponent{

  constructor(private router: Router) {
  }
  ngOnInit(): void {
//Query string is needed retain after authentication completed, User Story 2048595: [Technical]Support Query String URL after re-direct from AAD
    let loginUrlQueryParams = sessionStorage.getItem("ConsumerQueryParams");

    const isValid = this.validateQueryParams(loginUrlQueryParams);

    if (isValid) {

      if (loginUrlQueryParams == '' || loginUrlQueryParams == 'undefined' || loginUrlQueryParams == null) {
        this.router.navigateByUrl("/chat");
      }
      else {
        sessionStorage.removeItem("ConsumerQueryParams");
        this.router.navigateByUrl("/chat?" + loginUrlQueryParams);
      }
    }
    else
    {
      this.router.navigateByUrl("/chat");
    }
  }

  private validateQueryParams(querystring: any): boolean {
    const queryParams = this.fromQueryString(querystring);
    const isBoolean = (value: string) => value.toLocaleLowerCase() === 'true' || value.toLocaleLowerCase() === 'false';
    const isGuid = (value: string) => /^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[4-9a-bA-B][0-9a-fA-F]{3}-[89abAB][0-9a-fA-F]{3}-[0-9a-fA-F]{12}$/.test(value);
    const allowedQueryParams: { [key: string]: (value: string) => boolean } = {
      'headless': isBoolean,
      'standalone': isBoolean,   // param1 must be a boolean
      'aiintegrationid': isGuid      // param2 must be a GUID
    };
    
    for (const param in queryParams) {
      if (!allowedQueryParams.hasOwnProperty(param)) {
        return false;
      }
 
      const validateValue = allowedQueryParams[param];
      if (!validateValue(queryParams[param])) {
        return false;
      }
    }
    return true;
  }

  private fromQueryString(queryString: string): any {
    const params:any = {};
    if (queryString != '' && queryString != 'undefined' && queryString != null) {
    const pairs = queryString.split('&');
    for (const pair of pairs) {
      const [key, value] = pair.split('=');
      if (key && value) {
        params[decodeURIComponent(key)] = decodeURIComponent(value);
      }
    }
  }
    return params;
  }
}
