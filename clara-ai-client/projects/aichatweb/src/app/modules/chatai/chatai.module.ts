import { NgModule } from '@angular/core';
import { CommonModule } from '@angular/common';
import { ChatAIRoutingModule } from './chatai-routing.module';
import { ChatComponent } from './components/chat/chat.component';
import { CUSTOM_ELEMENTS_SCHEMA } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ReactiveFormsModule } from '@angular/forms';
import { PromptPersonaModule } from '@kpmgclara-aichat-lib/promptpersona';
import { AichatModule } from '@kpmgclara-aichat-lib/aichat';
import { CallbackComponent } from './components/callback/callback.component';
import { AichatWorkspaceModule } from '@kpmgclara-aichat-lib/aichat-workspace';


@NgModule({
  declarations: [
    ChatComponent,
    CallbackComponent,    
  ],
  imports: [
    CommonModule,
    ChatAIRoutingModule,
    FormsModule,    
    ReactiveFormsModule,   
    PromptPersonaModule,
    AichatModule,
    AichatWorkspaceModule
    
   
  ],
  schemas: [CUSTOM_ELEMENTS_SCHEMA],
  providers:[]
})
export class ChataiModule { }
