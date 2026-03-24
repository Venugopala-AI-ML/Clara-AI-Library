import { Component, EventEmitter, Input, Output, ViewEncapsulation } from '@angular/core';
import { AuditPrompt } from '../../models/audit-prompt.model';

@Component({
  selector: 'lib-prompt-viewer',
  templateUrl: './prompt-viewer.component.html',
  styleUrl: './prompt-viewer.component.scss',
})
export class PromptViewerComponent {
  @Input() promptInfo: AuditPrompt = new AuditPrompt();
  @Input() promptUseButtonText: string = '';
  @Output() promptClose = new EventEmitter<void>();
  @Output() promptUse = new EventEmitter<AuditPrompt>();

  constructor() { }
  ngOnInit() {

  }

  onPromptUse() {
    this.promptUse.emit(this.promptInfo);
  }

  onClosePromptViewer() {
    this.promptClose.emit();
  }

}
