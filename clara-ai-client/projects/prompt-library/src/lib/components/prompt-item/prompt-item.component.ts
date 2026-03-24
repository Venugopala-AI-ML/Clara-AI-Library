import { Component, EventEmitter, Input, Output, ViewEncapsulation } from '@angular/core';
import { AuditPrompt } from '../../models/audit-prompt.model';
import { PromptActions, PromptActionsAndPrompt } from '../../models/prompt-actions.model';
import { DomSanitizer, SafeHtml } from '@angular/platform-browser';

@Component({
  selector: 'lib-prompt-item',
  templateUrl: './prompt-item.component.html',
  styleUrls: ['./prompt-item.component.scss'],
})

export class PromptItemComponent {
  @Input() promptInfo: AuditPrompt = new AuditPrompt();
  @Input() promptIcons: PromptActions[] = [];
  @Input() isPromptSelected: boolean = false;

  @Output('promptClick') promptClick = new EventEmitter<AuditPrompt>();
  @Output('iconClick') iconClick = new EventEmitter<PromptActionsAndPrompt>();

  constructor(private sanitizer: DomSanitizer) { }

  onPromptClick(event: Event): void {
    // Check if the click target is not within the prompt-icons div
    if (!(event.target as HTMLElement).closest('.prompt-icons')) {
      this.promptClick.emit(this.promptInfo);
    }
  }

  onIconClick(icon: PromptActions, prompt: AuditPrompt, event: Event): void {
    event.stopPropagation(); // Prevent the click event from propagating to the parent
    const iconAndPrompt = new PromptActionsAndPrompt();
    iconAndPrompt.iconDetails = icon;
    iconAndPrompt.promptDetails = prompt;
    this.iconClick.emit(iconAndPrompt);
  }

  getSanitizedSvg(svgCode: string): SafeHtml {
    return this.sanitizer.bypassSecurityTrustHtml(svgCode);
  }

}