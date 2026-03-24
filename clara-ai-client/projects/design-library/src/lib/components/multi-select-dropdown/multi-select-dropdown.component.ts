import { Component, Input, Output, EventEmitter, OnInit, HostListener, ElementRef, OnChanges, SimpleChanges } from '@angular/core';
import { NameValue } from '../../models/nameValue.model';

@Component({
  selector: 'lib-multi-select-dropdown',
  templateUrl: './multi-select-dropdown.component.html',
  styleUrl: './multi-select-dropdown.component.scss'
})
export class MultiSelectDropdownComponent implements OnInit, OnChanges {
  
  @Input() options: NameValue[] | any[] = [];
  @Input() isSingleSelect: boolean = false;
  @Input() showSearch: boolean = false;
  @Input() showSelectAll:boolean= false;
  @Input() displayPlaceholder:string="Select option";
  @Input() textLabel:string="";
  @Output() optionsSelected = new EventEmitter<any[]>();

  selectedOptions: NameValue[] = [];
  isDropdownOpen = false;
  searchTerm: string = '';
  
  filteredOptions: NameValue[] = [];
  inside:boolean=false;
  constructor(private elementRef: ElementRef) {}
  ngOnChanges(changes: SimpleChanges) {
     if (changes["options"]) {
       this.filterOptions();
     }
  }
  ngOnInit(): void {
    this.filterOptions();
  }

  toggleDropdown() {
    this.isDropdownOpen = !this.isDropdownOpen;
    const dropdownMenu = document.querySelector('.dropdown-toggle');
    if (dropdownMenu) {
      dropdownMenu.setAttribute('aria-expanded', this.isDropdownOpen.toString());
    }
  }

  @HostListener("click") 
  clicked() { 
   this.inside = true; 
  } 
  @HostListener('document:click', ['$event'])
  onClickOutside(event: Event) {
    // if (!this.elementRef.nativeElement.contains(event.target))
    if(!this.inside){
      this.isDropdownOpen = false;
    }
    this.inside=false;
  }

  toggleOption(incomingOption: NameValue) {
    if(this.isSingleSelect){
       this.options.forEach(option => {
        option.selected = option.value === incomingOption.value;
       })
    }else{
    this.options.forEach(option => {
      if (option.value === incomingOption.value) {
        option.selected = (!incomingOption.selected);
      }
    });
  }
    let data = this.options.filter(element => element.selected == true)

    this.optionsSelected.emit(data.map(option => option.value));
  }

  filterOptions() {
    this.filteredOptions = this.options.filter(option =>
      option.name.toLowerCase().includes(this.searchTerm.toLowerCase())
    );
  }

  getSelectedOptionsLabel(): string {
    const selectedOptions = this.options.filter(opt => opt.selected === true).map(option => option.name).join(', ');
    return selectedOptions ? selectedOptions : this.displayPlaceholder;
  }
  checkSelectALL(){
    return this.options.every(option=> option.selected === true)
  }
  selectAllList(event:any){
    (event)? this.options.forEach(option =>option.selected=true): this.options.forEach(option =>option.selected=false);
    let data = this.options.filter(element => element.selected == true)
    this.optionsSelected.emit(data.map(option => option.value));
  }
}
