import { Component, EventEmitter, Input, Output } from '@angular/core';
import { NameValue } from '../../models/nameValue.model';

@Component({
  selector: 'lib-tabs',
  templateUrl: './tabs.component.html',
  styleUrls: ['./tabs.component.scss']
})
export class TabsComponent {
  @Input() tabs: NameValue[] = [];
  @Input() horizontalView: boolean = true;
  @Input() testLabel: string = '';
  @Input() capsuleTab:boolean=false;
  @Output() tabChange = new EventEmitter<NameValue>();

  selectTab(selectedTab: NameValue) {
    selectedTab.selected = true;
    this.tabs.forEach(tab => {
      tab.selected = tab.value === selectedTab.value ? true : false;
    });
    this.tabChange.emit(selectedTab);
  }
}
