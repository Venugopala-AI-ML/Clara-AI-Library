import { Component, EventEmitter, input, Input, OnInit, Output, SimpleChanges } from '@angular/core';
import { AgentLibraryDetails, Knowledge } from '../../model/agent-library.model';
import { Store } from '@ngrx/store';
import { loadSettings, loadtranslator, selectAllSettings, selectTranslation } from '@kpmgclara-aichat-lib/aichatstore';
import { ClaraAiTranslatePipe } from '@kpmgclara-aichat-lib/aichatservices';

@Component({
  selector: 'agent-library-details-modal',
  templateUrl: './agent-library-details-modal.component.html',
  styleUrl: './agent-library-details-modal.component.scss'
})

export class AgentLibraryDetailsModalComponent implements OnInit {
  sourceList: string[] = [];
  sourceListBackup: string[] = [];
  @Input() show: boolean = false;
  @Output() close: EventEmitter<boolean> = new EventEmitter<boolean>();
  @Input() agentLibraryDetails: AgentLibraryDetails = new AgentLibraryDetails();
  translateData$: any;

  constructor(private claraAiTranslatePipe: ClaraAiTranslatePipe, private store: Store) {
    
  }

  ngOnChanges(changes: SimpleChanges): void {
    if (!!changes && !!changes?.['show']) {
      this.show = changes['show']?.currentValue;
    }
    if (!!changes && !!changes['agentLibraryDetails']) {
      this.agentLibraryDetails = changes['agentLibraryDetails']?.currentValue;
    }
  }

  ngOnInit(): void {
    this.translateData$ = this.store.select(selectTranslation);
    
  }

  closeAgentLibraryDialog(): void {
    this.close.emit(true);
  }

  getSkillNmae(id: string): string {
    const skill = this.agentLibraryDetails.ToolDetails?.find((tool) => tool.Id === id);
    return skill?.DisplayName ? skill.DisplayName : '';
  }

  getSkillDescription(id: string): string {
    const skill = this.agentLibraryDetails.ToolDetails?.find((tool) => tool.Id === id);
    return skill?.Description ? skill.Description : '';
  }
  isKnowlegeSourceEmpty(knowledgeSoruce:Knowledge[]):boolean{
    for (let knowledge of knowledgeSoruce) {
      if (knowledge.value.length > 0) {
          // If any value array is not empty, return false
          return false;
      }
  }
  // If all value arrays are empty, return true
  return true;
  }

}
