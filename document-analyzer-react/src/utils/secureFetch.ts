import { v4 as uuidv4 } from 'uuid';
import webSocketService from '@/socket';
import MsalSingleton from '@/msalSingleton';
import { AuthenticationResult } from '@azure/msal-browser';
import { loginRequest } from '@/authConfig';

export async function secureFetch(url: string, options: RequestInit = {}): Promise<Response> {
  const clientId = webSocketService.getSocketUrl().split('/').at(-1);
  const reqId = uuidv4().replace(/-/g, '');
  const msal = MsalSingleton.getInstance();
  const msalApp = msal.getMsalApp();

  let response = await makeRequest(url, options, reqId, clientId);

  if (response.status === 401) {
    console.warn('secureFetch: Received 401, attempting to refresh token...');
    const refreshed = await attemptSilentTokenRefresh();
    if (refreshed) {
      response = await makeRequest(url, options, reqId, clientId);
      if (response.status === 401) {
        await msalApp.loginRedirect(loginRequest);
      }
    } else {
      await msalApp.loginRedirect(loginRequest);
    }
  }

  return response;
}

async function makeRequest(
  url: string,
  options: RequestInit,
  reqId: string,
  clientId: string | undefined,
): Promise<Response> {
  const token = localStorage.getItem('idToken');

  const headers = {
    ...options.headers,
    Authorization: `${token}`,
    'X-Rest-Id': reqId,
    'Ws-Client-Id': `${clientId}`,
  };

  const fetchOptions: RequestInit = {
    ...options,
    headers,
  };

  try {
    return await fetch(url, fetchOptions);
  } catch (error) {
    console.error('Error in fetch request:', error);
    throw new Error('Network request failed.');
  }
}

async function attemptSilentTokenRefresh(): Promise<boolean> {
  const msal = MsalSingleton.getInstance();
  const msalApp = msal.getMsalApp();

  const account = msalApp.getActiveAccount();
  if (!account) {
    console.error('No active account found for token refresh.');
    return false;
  }

  try {
    const result: AuthenticationResult = await msalApp.acquireTokenSilent({
      ...loginRequest,
      account,
    });
    localStorage.setItem('idToken', result.idToken);
    localStorage.setItem('accessToken', result.accessToken);
    return true;
  } catch (error) {
    console.error('Silent token acquisition failed:', error);
    return false;
  }
}
