// msalSingleton.ts
import {
  IPublicClientApplication,
  PublicClientApplication,
  InteractionRequiredAuthError,
  AuthenticationResult,
} from '@azure/msal-browser';
import { loginRequest, msalConfig } from './authConfig';

class MsalSingleton {
  private static _instance: MsalSingleton | null = null;
  private msalApp: IPublicClientApplication;

  private constructor() {
    this.msalApp = new PublicClientApplication(msalConfig);
  }

  public static getInstance(): MsalSingleton {
    if (!MsalSingleton._instance) {
      MsalSingleton._instance = new MsalSingleton();
    }
    return MsalSingleton._instance;
  }

  public async initialize(): Promise<void> {
    try {
      await this.msalApp.initialize();

      const response = await this.msalApp.handleRedirectPromise();
      if (response?.account) {
        this.msalApp.setActiveAccount(response.account);
        await this.setTokensInLocalStorage();
        return;
      }

      const activeAccount = this.msalApp.getActiveAccount();
      if (activeAccount) {
        await this.setTokensInLocalStorage();
        return;
      }
      await this.msalApp.loginRedirect(loginRequest);
    } catch (error) {
      console.error('Error during MSAL initialization:', error);
      // Optional: redirect to login or show an error page
    }
  }

  private async setTokensInLocalStorage(): Promise<void> {
    const response = await this.acquireTokenSilent();
    localStorage.setItem('accessToken', response.accessToken);
    localStorage.setItem('idToken', response.idToken);
  }

  private async acquireTokenSilent(): Promise<AuthenticationResult> {
    const account = this.msalApp.getActiveAccount();
    if (!account) {
      throw new InteractionRequiredAuthError('No active account found. Please sign-in.');
    }
    const response = await this.msalApp.acquireTokenSilent({
      ...loginRequest,
      account,
    });
    if (!response) {
      throw new InteractionRequiredAuthError('No token found. Please sign-in.');
    }
    return response;
  }

  public getMsalApp(): IPublicClientApplication {
    return this.msalApp;
  }
}

export default MsalSingleton;
