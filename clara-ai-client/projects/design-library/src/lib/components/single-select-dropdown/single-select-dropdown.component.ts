import { Component, ElementRef, EventEmitter, HostListener, Input, OnInit, Output, SimpleChanges } from '@angular/core';
import { DomSanitizer, SafeHtml } from '@angular/platform-browser';
import { DropdownActionItemOptions, DropdownActionItems } from '../../models/drop-down.model';
// import { DropdownActionItemOptions, DropdownActionItems } from '../../../models/drop-down.model';

@Component({
  selector: 'single-select-dropdown',
  templateUrl: './single-select-dropdown.component.html',
  styleUrls: ['./single-select-dropdown.component.scss']
})
export class SingleSelectDropdownComponent implements OnInit {

  @Input() componentId: string = '';
  @Input() options: any[] = [];
  @Input() actionList: DropdownActionItems[] = []
  @Input() enableSearch: boolean = false;
  @Input() searchPlaceholderText: string = 'Search';
  @Input() initialSelectedOption: any;
  @Input() allowCustomOption: boolean = false;
  @Input() customOptionPlaceholder: string = 'Type custom option';
  @Input() defaultPlaceholder: string = 'Select';
  @Output() selectionChange = new EventEmitter<any>();
  @Output() dropdownStateChange = new EventEmitter<boolean>();
  @Output() dropdownActionClick = new EventEmitter<DropdownActionItemOptions>();

  selectedOption: any;
  showDropdown: boolean = false;
  searchText: string = '';
  filteredOptions: any[] =[];
  optionBackup: any[]= [];
  customOption: any = { name: 'Other' };
  customOptionName: string = '';
  maxItems : number = 1000;
  pencil : string =`<svg width="14" height="14" viewBox="0 0 14 14" fill="none" xmlns="http://www.w3.org/2000/svg">
<path d="M1.75 12.25H2.81875L10.15 4.91875L9.08125 3.85L1.75 11.1812V12.25ZM0.25 13.75V10.5625L10.15 0.68125C10.3 0.54375 10.4656 0.4375 10.6469 0.3625C10.8281 0.2875 11.0188 0.25 11.2188 0.25C11.4187 0.25 11.6125 0.2875 11.8 0.3625C11.9875 0.4375 12.15 0.55 12.2875 0.7L13.3188 1.75C13.4688 1.8875 13.5781 2.05 13.6469 2.2375C13.7156 2.425 13.75 2.6125 13.75 2.8C13.75 3 13.7156 3.19062 13.6469 3.37187C13.5781 3.55312 13.4688 3.71875 13.3188 3.86875L3.4375 13.75H0.25ZM9.60625 4.39375L9.08125 3.85L10.15 4.91875L9.60625 4.39375Z" fill="#1E49E2"/>
</svg>`;

  constructor(private elementRef: ElementRef, private sanitizer: DomSanitizer) { }

  ngOnInit() {
    this.optionBackup = this.options;
    // this.selectedOption = this.initialSelectedOption; // Set the initial selected option
    this.initialSelectedOption?  this.selectedOption = this.initialSelectedOption:this.selectedOption=this.options.find(element=>element.selected); 
    //  this.selectedOption=this.options.find(element=>element.selected);
  }

  ngOnChanges(changes: SimpleChanges) {
    if (changes["options"]) {
      this.optionBackup = this.options;
    }
    if (changes["initialSelectedOption"]) {
      this.selectedOption = this.initialSelectedOption;
    }
  }

  @HostListener('document:click', ['$event'])
  onDocumentClick(event: MouseEvent) {
    const targetElement = event.target as HTMLElement;
    const clickedInside = this.elementRef.nativeElement.contains(targetElement);
    if (!clickedInside) {
      this.showDropdown = false;
      this.dropdownStateChange.emit(this.showDropdown);
      this.customOptionName = '';
    }
  }

   getSanitizedSvg(svgCode: string): SafeHtml {
    return this.sanitizer.bypassSecurityTrustHtml(svgCode);
   }

  toggleDropdown() {
    this.showDropdown = !this.showDropdown;
    this.dropdownStateChange.emit(this.showDropdown);
  }

  onArrowClick(event: Event) {
    event.stopPropagation();
    this.toggleDropdown();
  }

  emitSelected(option: any): void {
    if (option === this.customOption) {
      this.selectedOption = option;
      this.customOptionName = '';
    } else {
      this.selectedOption = option;
    }
    this.selectionChange.emit(this.selectedOption);
    this.showDropdown = false; // Close the dropdown after selection
    this.dropdownStateChange.emit(this.showDropdown);
  }

  filterOptions(): void {
    if (this.searchText) {
      this.filteredOptions = [];
      this.filteredOptions = this.optionBackup?.filter(option =>
        option.name.toLowerCase().includes(this.searchText.toLowerCase())
      );
      this.options = this.filteredOptions;
    } else {
      this.options = JSON.parse(JSON.stringify(this.optionBackup));
    }
  }

  addCustomOption(): void {
    if (this.customOptionName) {
      const newOption = { name: this.customOptionName, value: this.customOptionName };
      this.options.push(newOption);
      this.selectedOption = newOption;
      this.selectionChange.emit(this.selectedOption);
      this.showDropdown = false;
      this.dropdownStateChange.emit(this.showDropdown);
      setTimeout(() => {
        this.customOptionName = '';
      }, 10);
    }
  }

  onActionClick(actionItem: DropdownActionItems, currentOption:any): void {
    let actionClickResponse = new DropdownActionItemOptions();
    actionClickResponse.action = actionItem;
    actionClickResponse.option = currentOption;
    this.dropdownActionClick.emit(actionClickResponse);
  }
}

