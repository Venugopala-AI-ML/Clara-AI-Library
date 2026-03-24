import { APP_INITIALIZER, InjectionToken, NgModule } from '@angular/core';
import { CommonModule } from '@angular/common';
import { HTTP_INTERCEPTORS } from '@angular/common/http';
import {
  IPublicClientApplication,
  PublicClientApplication,
  InteractionType,
  LogLevel,
} from '@azure/msal-browser';
import {
  MsalGuard,
  MsalInterceptor,
  MsalBroadcastService,
  MsalInterceptorConfiguration,
  MsalModule,
  MsalService,
  MSAL_GUARD_CONFIG,
  MSAL_INSTANCE,
  MSAL_INTERCEPTOR_CONFIG,
  MsalGuardConfiguration,
} from '@azure/msal-angular';
import { ConfigService, AichatInterceptor } from '@kpmgclara-aichat-lib/aichatservices';

const AUTH_CONFIG_URL_TOKEN = new InjectionToken<string>('AUTH_CONFIG_URL');
const isIE =
  window.navigator.userAgent.indexOf('MSIE ') > -1 ||
  window.navigator.userAgent.indexOf('Trident/') > -1;

//let envProtectedResourceMap:any =environment.protectedResourceMap

export function loggerCallback(logLevel: LogLevel, message: string) {
  console.log(message);
}

export function initializerFactory(env: ConfigService,envjson:any): any {
  const promise = env.initSettingJson(envjson).then((value) => {   
  });
  return () => promise;
}

export function MSALInstanceFactory(
  configService: ConfigService
): IPublicClientApplication {
 
  return new PublicClientApplication({
    auth: {
      clientId: configService.GetConfigurationSettings('clientID'),
      authority: configService.GetConfigurationSettings('authority'),
      redirectUri: configService.GetConfigurationSettings('redirectUri'),
      postLogoutRedirectUri: configService.GetConfigurationSettings('redirectUri'),
      navigateToLoginRequestUrl: false,
    },
    cache: {
      cacheLocation: 'localStorage',
      storeAuthStateInCookie: true, // set to true for IE 11. Remove this line to use Angular Universal
      
    },
    system: {
      loggerOptions: {
        loggerCallback,
        logLevel: LogLevel.Error,
        piiLoggingEnabled: false,
      },
      allowRedirectInIframe: true,
    },
  });
}

export function MSALInterceptorConfigFactory( 
  configService: ConfigService
): MsalInterceptorConfiguration {
  const protectedResourceMap = new Map<string, Array<string>>(   
    configService.GetConfigurationSettings('protectedResourceMap')
  );
  return {
    interactionType: configService.GetConfigurationSettings('interactionType'),
    protectedResourceMap,
  };
}
export function MSALGuardConfigFactory(
  configService: ConfigService
): MsalGuardConfiguration { 
  return {
    interactionType: configService.GetConfigurationSettings('interactionType'),
    authRequest: {
      scopes: ['user.read'],
    },
    loginFailedRoute: '/chatai',
  };
}

@NgModule({
  declarations: [],
  imports: [CommonModule, MsalModule],
  providers: [],
  bootstrap: [],
})
export class MsalAppModule {
  static forRoot(configFile: any) {
    return {
      ngModule: MsalAppModule,
      providers: [
        ConfigService,
        MsalService,
        MsalGuard,
        MsalBroadcastService,
        { provide: AUTH_CONFIG_URL_TOKEN, useValue: configFile },
        {
          provide: APP_INITIALIZER,
          useFactory: initializerFactory,
          deps: [ConfigService, AUTH_CONFIG_URL_TOKEN],
          multi: true,
        },
        {
          provide: MSAL_INSTANCE,
          useFactory: MSALInstanceFactory,
          deps: [ConfigService],
        },
        {
          provide: MSAL_GUARD_CONFIG,
          useFactory: MSALGuardConfigFactory,
        },
        {
          provide: MSAL_INTERCEPTOR_CONFIG,
          useFactory: MSALInterceptorConfigFactory,
          deps: [ConfigService],
        },    
        // {
        // provide: HTTP_INTERCEPTORS,
        // useClass: MsalInterceptor,
        // multi: true,
        // },       
      ],
    };
  }
}
