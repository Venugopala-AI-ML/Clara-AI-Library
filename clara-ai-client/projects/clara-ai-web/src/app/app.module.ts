import { NgModule ,CUSTOM_ELEMENTS_SCHEMA } from '@angular/core';
import { CommonModule } from '@angular/common';
import { AppComponent } from './app.component';
import { BrowserModule } from '@angular/platform-browser';
import { MsalModule, MsalService } from '@azure/msal-angular';
import { InteractionType, PublicClientApplication } from '@azure/msal-browser';
import { environment } from '../environments/environment';

// enable this code to load prompt library directly from relative path
 import { PromptLibraryModule } from '../../../prompt-library/src/lib/prompt-library.module';
import { ErrorlogService,EnvironmentService, HttpWrapper } from '@kpmgclara-aichat-lib/aichatservices';
import { BrowserAnimationsModule } from '@angular/platform-browser/animations';
// import { AichatWorkspaceModule } from '@kpmgclara-aichat-lib/aichat-workspace';
import { HttpClient } from '@microsoft/signalr';
import { HttpClientModule } from '@angular/common/http';
import { StoreModule } from '@ngrx/store';
import { EffectsModule } from '@ngrx/effects';
// import { FeatureLibraryModule } from '../../../feature-library/src/lib/feature-library.module';
import { AichatWorkspaceModule } from '../temp-workspace/aichat-workspace.module';
// import { FeatureLibraryModule } from '../../../feature-library/src/public-api';
// import { FeatureLibraryModule } from '@kpmgclara-aichat-lib/feature-library';
 


// enable below code to load prompt library and aichat-workspace after instaling the packages
// import { PromptLibraryModule } from '@kpmgclara-aichat-lib/prompt-library';
// import { AgentLibraryModule } from '@kpmgclara-aichat-lib/agent-library';
// import { AichatWorkspaceModule } from '@kpmgclara-aichat-lib/aichat-workspace';

@NgModule({
  declarations: [
    AppComponent
  ],
  imports: [
    AichatWorkspaceModule,
    HttpClientModule,
    CommonModule,
    BrowserModule,
    PromptLibraryModule,
    // DesignLibraryModule,
    BrowserAnimationsModule,
    // FeatureLibraryModule,
    //  AichatWorkspaceModule,
    StoreModule.forRoot({}),
    EffectsModule.forRoot(),
    MsalModule.forRoot(
      new PublicClientApplication({
        auth: {
          clientId: environment.clientID,
          authority: environment.authority, 
          redirectUri: environment.redirectUri,
        },
        cache: {
          cacheLocation: 'localStorage', // Use localStorage for cache
          storeAuthStateInCookie: false, // Set to true if supporting IE11
        },
      }),
      {
        interactionType: InteractionType.Popup,
        authRequest: {
          scopes: ['user.read'], // Scopes you need for your application
        },
      },
      {
        interactionType: InteractionType.Redirect,
        protectedResourceMap: new Map([
          ["https://graph.microsoft.com/v1.0/me", ["user.read"]],
          ["http://localhost:50225/", ["https://kcw5.dev.kpmgdev.com/.default"]]
      ]),
      }
    ),
  ],
  providers: [
    MsalService,
    HttpWrapper,
    EnvironmentService,
    { provide: 'ENV_CONFIG', useValue: environment }
  ],
  schemas:[CUSTOM_ELEMENTS_SCHEMA],
  bootstrap:[
    AppComponent
  ]
})
export class AppModule { }