import { Component, EventEmitter, Input, Output } from '@angular/core';
import { Tab } from '../../../models/tab.model';

@Component({
  selector: 'lib-audit-chat-tab',
  templateUrl: './audit-chat-tab.component.html',
  styleUrl: './audit-chat-tab.component.scss'
})
export class AuditChatTabComponent {
  @Input() tabs: Tab[] = [];
  @Output() tabSelected = new EventEmitter<Tab>();
  @Input() testLabel: string = "";
  @Input() leftFlag: boolean = false;
  selectTab(tab: Tab) {
    this.tabs.forEach((t) => (t.isSelected = false));
    tab.isSelected = true;
    this.tabSelected.emit(tab);
  }
}
