import { NgModule,CUSTOM_ELEMENTS_SCHEMA } from '@angular/core';
import { BrowserModule } from '@angular/platform-browser';
import { BrowserAnimationsModule } from '@angular/platform-browser/animations';
import { AppComponent } from './app.component';
import { CommonModule } from '@angular/common';
import { FormsModule, ReactiveFormsModule } from '@angular/forms';
import { ChataiModule } from './modules/chatai/chatai.module';
import { AppRoutingModule }  from './app-routing.module';
import { MsalAppModule } from './msal-app.module';
import { HttpClientModule } from '@angular/common/http';
import { LayoutComponent } from './layout/layout.component';
import { environment } from '../environments/environment'
import { AuthenticationComponent } from './authentication/authentication.component';
import { ErrorMessageComponent } from './error-message/error-message.component';
import { ClaraAiTranslatePipe, EnvironmentService, ErrorlogService, SignalRService } from '@kpmgclara-aichat-lib/aichatservices';
import { StoreModule } from '@ngrx/store';
import { EffectsModule } from '@ngrx/effects';
import { ThemesEffects, themesReducer } from '@kpmgclara-aichat-lib/aichatstore';

@NgModule({
  declarations: [
    AppComponent,
    LayoutComponent,
    AuthenticationComponent,
    ErrorMessageComponent
  ],
  imports: [
    BrowserModule,
    BrowserAnimationsModule,
    CommonModule,
    ReactiveFormsModule,
    ChataiModule,
    HttpClientModule,
    AppRoutingModule, 
    FormsModule,   
    ClaraAiTranslatePipe,
    MsalAppModule.forRoot(environment),
    StoreModule.forRoot({}),
    EffectsModule.forRoot(),
    StoreModule.forFeature('themes',themesReducer), // Feature state for themes
    EffectsModule.forFeature([ThemesEffects]),
  
  ],
  schemas: [CUSTOM_ELEMENTS_SCHEMA],
  providers: [
    ClaraAiTranslatePipe,
    ErrorlogService,
    EnvironmentService,
    SignalRService,
    { provide: 'ENV_CONFIG', useValue: environment }
],
  
  bootstrap: [AppComponent]
})
export class AppModule { }


