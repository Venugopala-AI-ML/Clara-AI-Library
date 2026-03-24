import { Component, Input, Output, EventEmitter, OnInit } from '@angular/core';

@Component({
  selector: 'lib-audit-button',
  templateUrl: './audit-button.component.html',
  styleUrl: './audit-button.component.scss'
})
export class AuditButtonComponent {

  @Input() text: string = 'Click Me';
  @Input() bgColor: string = "var(--bg-btn-primary)";
  @Input() textColor: string ="var(--font-btn-primary)";
  @Input() icon: string = '';
  @Input() testLabel: string = '';
  @Input() borderRadius: number = 2;
  @Input() borderColor: string = "var(--border-btn-primary)";
  @Input() disable:boolean=false;

  @Output() handleClick: EventEmitter<void> = new EventEmitter<void>();
}
