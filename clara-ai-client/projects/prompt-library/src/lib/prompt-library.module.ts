import { NgModule } from '@angular/core';
import { CommonModule } from '@angular/common';
import { PromptLibraryComponent } from './components/prompt-library/prompt-library.component';
import { PromptItemComponent } from './components/prompt-item/prompt-item.component';
import { PromptViewerComponent } from './components/prompt-viewer/prompt-viewer.component';
import { FormsModule } from '@angular/forms';
import { AuditChatTabComponent } from './components/full-prompt-library-components/audit-chat-tab/audit-chat-tab.component';
import { FullPromptLibraryWrapperComponent } from './components/full-prompt-library-components/full-prompt-library-wrapper/full-prompt-library-wrapper.component';
import { ClaraAiTranslatePipe } from '@kpmgclara-aichat-lib/aichatservices';
import { PromptCreateComponent } from './components/prompt-create/prompt-create.component';
import { InputTextareaModule } from 'primeng/inputtextarea';
import { PromptIdeaComponent } from './components/prompt-idea/prompt-idea.component';
import { PromptViewComponent } from './components/prompt-view/prompt-view.component';
import { MyPromptComponent } from './components/full-prompt-library-components/my-prompt/my-prompt.component';
import { PublishedFullPromptComponent } from './components/full-prompt-library-components/published-full-prompt/published-full-prompt.component';
import { AddPublishedPromptComponent } from './components/full-prompt-library-components/add-published-prompt/add-published-prompt.component';
import { DesignLibraryModule } from '@kpmgclara-aichat-lib/design-library';





@NgModule({
  declarations: [
    PromptLibraryComponent,
    PromptItemComponent,
    PromptViewerComponent,
    AuditChatTabComponent,
    PromptCreateComponent,
    FullPromptLibraryWrapperComponent,
    PromptIdeaComponent,
    PromptViewComponent,
    MyPromptComponent,
    PublishedFullPromptComponent,
    AddPublishedPromptComponent
  ],
  imports: [
    DesignLibraryModule,
    CommonModule,
    FormsModule,
    InputTextareaModule,
    ClaraAiTranslatePipe
  ],
  exports:[
    PromptLibraryComponent,
    PromptItemComponent,
    PromptViewerComponent,
    AuditChatTabComponent,
    PromptCreateComponent,
    FullPromptLibraryWrapperComponent,
    PromptIdeaComponent,
    PromptViewComponent,
    MyPromptComponent,
    AddPublishedPromptComponent,
    PublishedFullPromptComponent
  ],
  providers:[
    // ClaraAiTranslatePipe
  ]
})
export class PromptLibraryModule { }
