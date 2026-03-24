import { Component, Input, Output, EventEmitter, OnInit } from '@angular/core';
import { NameValue } from '@kpmgclara-aichat-lib/design-library';

@Component({
  selector: 'lib-filter-box',
  templateUrl: './filter-box.component.html',
  styleUrls: ['./filter-box.component.scss']
})
export class FilterBoxComponent implements OnInit {
  
  @Input() filterItems: NameValue[] = [];
  @Input() filterTitle: string = '';
  @Input() multiSelect: boolean = false;
  @Input() isAllSelected: boolean = false;
  @Input() selectAllTextLabel: string = 'Select All';
  @Output() filterChange = new EventEmitter<NameValue[]>();

  selectedItems: Set<string> = new Set<string>();
  ngOnInit(): void {
      if (this.isAllSelected) {
        this.updateSelectAllState(this.isAllSelected);
      }
    }

  updateSelectAllState(isAllSelected: boolean): void {
    if (isAllSelected) {
      this.filterItems.forEach(item => item.selected = true);
      this.isAllSelected = true;
    } else {
      this.filterItems.forEach(item => item.selected = false);
      this.isAllSelected = false;
    }
    this.emitFilterChange();
  }

  onSelectAll(event: Event): void {
    const checkbox = event.target as HTMLInputElement;
    if (checkbox.checked) {
      this.updateSelectAllState(true);
    } else {
      this.updateSelectAllState(false);
    }

  }

  onFilterItemChange(item: NameValue): void {
    const target = this.filterItems.find(data => data.name === item.name);
    if (target) {
      target.selected = !target.selected;
    }
    this.isAllSelected = this.filterItems.length > 0 && this.filterItems.every(i => i.selected);
    this.emitFilterChange();
  }

  emitFilterChange(): void {
    this.filterChange.emit(this.filterItems);
  }
}