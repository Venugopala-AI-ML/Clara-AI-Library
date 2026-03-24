import { NgModule } from '@angular/core';
import { CommonModule } from '@angular/common';
import { AuditChatSingleSelectDropdownComponent } from './shared/components/audit-chat-single-select-dropdown/audit-chat-single-select-dropdown.component';
import { FormsModule, ReactiveFormsModule } from '@angular/forms';
import { TableModule } from 'primeng/table';
import { MultiSelectModule } from 'primeng/multiselect';
import { ButtonModule } from 'primeng/button';
import { InputTextareaModule } from 'primeng/inputtextarea';
import { TooltipModule } from 'primeng/tooltip'; // Import TooltipModule
import { InputTextModule } from 'primeng/inputtext';
import { DropdownModule } from 'primeng/dropdown';
import { FeedbackPageComponent } from './feature-feedback/components/feedback-page/feedback-page.component';
import { DashboardTableComponent } from './feature-dashboard/components/dashboard-table/dashboard-table.component';
import { CreateNewAgentComponent } from './feature-agent-library/component/create-agent/create-new-agent.component';
import { AuditChatTextAreaReactiveComponent } from './shared/components/audit-chat-text-area-reactive/audit-chat-text-area-reactive.component';
import { AgentLibraryDetailsModalComponent } from './feature-agent-library/component/agent-library-details-modal/agent-library-details-modal.component';
import { AgentLibraryWrapperComponent } from './feature-agent-library/component/agent-library-wrapper/agent-library-wrapper.component';
import { AgentTileComponent } from './feature-agent-library/component/agent-tile/agent-tile.component';
import { FilterBoxComponent } from './shared/components/filter-box/filter-box.component';
import { SliderModule } from 'primeng/slider';
import { PromptImproverComponent } from './feature-prompt-improver/components/prompt-improver/prompt-improver.component';
import { ClaraAiTranslatePipe, SignalRService } from '@kpmgclara-aichat-lib/aichatservices';
import { StoreModule } from '@ngrx/store';
import { EffectsModule, EffectsRootModule } from '@ngrx/effects';
import { SettingsEffects, settingsReducer, themesReducer, TranslatorEffects } from '@kpmgclara-aichat-lib/aichatstore';
// import { DesignLibraryModule } from '../../../design-library/src/lib/design-library.module';
import { DesignLibraryModule } from '@kpmgclara-aichat-lib/design-library';




@NgModule({
  declarations: [
    FeedbackPageComponent,
    AuditChatSingleSelectDropdownComponent,
    DashboardTableComponent,
    PromptImproverComponent,
    AuditChatTextAreaReactiveComponent,
    CreateNewAgentComponent,
    AgentLibraryDetailsModalComponent,
    AgentLibraryWrapperComponent,
    AgentTileComponent,
    FilterBoxComponent,
    PromptImproverComponent
  ],
  imports: [
    ClaraAiTranslatePipe,
    CommonModule,
    FormsModule,
    TableModule,
    MultiSelectModule,
    ButtonModule,
    InputTextModule,
    DropdownModule,
    InputTextareaModule,
    TooltipModule,
    DesignLibraryModule,
    ReactiveFormsModule,
    SliderModule,
    TableModule,
    MultiSelectModule,
    ButtonModule,
    InputTextModule,
    DropdownModule,
    InputTextareaModule,
    TooltipModule,
    StoreModule.forFeature('themes',themesReducer), // Feature state for themes
    StoreModule.forFeature('settings',settingsReducer), // Feature state for settings
    EffectsModule.forFeature([SettingsEffects, TranslatorEffects]),
  ],
  exports: [
    FeedbackPageComponent,
    AuditChatSingleSelectDropdownComponent,
    DashboardTableComponent,
    AuditChatTextAreaReactiveComponent,
    CreateNewAgentComponent,
    AgentLibraryDetailsModalComponent,
    AgentLibraryWrapperComponent,
    AgentTileComponent,
    FilterBoxComponent,
    PromptImproverComponent,
    PromptImproverComponent,
    AuditChatTextAreaReactiveComponent,
  ],
  providers:[
      ClaraAiTranslatePipe,
      SignalRService,
      EffectsModule,
      EffectsRootModule,
  ]
})
export class FeatureLibraryModule { }
