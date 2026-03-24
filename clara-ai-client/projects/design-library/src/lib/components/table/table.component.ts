import { Component, Input, Output, EventEmitter, OnInit, TemplateRef, ViewChild, ViewEncapsulation, ChangeDetectorRef, } from '@angular/core';
import { Table } from 'primeng/table';

@Component({
  selector: 'lib-table',
  encapsulation: ViewEncapsulation.None,
  templateUrl: './table.component.html',
  styleUrl: './table.component.scss'
})
export class TableComponent implements OnInit {

  @Input() title: string = '';
  @Input() titleButton1Text: string = '';
  @Input() resetFilterButtonText: string = ''
  @Input() tableDAta: any[] = [];
  @Input() tableHeader: any[] = [];
  @Input() globalFilter: any[] = [];
  @Input() tableHeight: string = "73vh !important";
  @Input() tableBodyTemplate: TemplateRef<any> | null = null;
  @Input() noDataText: string = "No Record Found";
  @ViewChild('dt1') table: Table | undefined;
  @Output() titleButton1Click: EventEmitter<any> = new EventEmitter<any>();
  @Output() filteredDataChange: EventEmitter<any> = new EventEmitter<any>();
  headerArrayJSONType: boolean = false
  searchValue: string = '';
  nameOptions: { label: string; value: string; }[] = [];
  clonedArray: any[] = [];
  backupArray: any[] = [];
  filteredList: any;
  localFilter: any[] = []
  selectedSortType: any = {};
  filteredTableData: any;
  activeKey: any;

  constructor() { }
  ngOnInit(): void {

  }
  ngOnChanges() {
    this.clonedArray = JSON.parse(JSON.stringify(this.tableDAta));
    this.backupArray = JSON.parse(JSON.stringify(this.tableDAta));
    this.setFilterData(this.tableDAta);
    // this.tableHeader = ["Name", "stage", "agent", "status", "exectiontime", "action"];
    this.headerArrayJSONType = this.tableHeader.every(item => typeof item === 'string');
  }
  onSearchChange(event: any) {
    this.searchValue = event;
    this.table?.filterGlobal(event, 'contains');
  }
  setFilterData(data: any[]) {
    const keys = Object.keys(data[0]);
    const result: any = {};
    this.tableHeader.forEach(element => {
      (element.filter && !this.localFilter.includes(element.key)) ? this.localFilter.push(element.key) : "";
    })
    this.clonedArray?.forEach((element) => {
      // this.nameOptions.push({ 'label': element.name, 'value': element.name });
      this.localFilter?.forEach((key) => {
        if (!result[key]) {
          result[key] = [];
        }
        // Push the value into the array for the key
        if (!result[key].some((item: any) => item.name === element[key])) {
          result[key].push({ name: element[key], label: element[key], status: true });
        }
      })
    })
    this.filteredList = result;
  }
  // applyMultiFilter(selectedValues: any[]) {
  //   this.table?.filter(selectedValues, 'name', 'in');
  // }

  applyFilter(value: any[], key: any) {
    if (this.table) {
      this.table.filter(value, key, 'in');
      this.activeKey = key;
    }
  }

  emitFilteredData(data: any) {
    this.filteredDataChange.emit(data.filteredValue);
    this.updateFilterOptions(data.filteredValue, this.activeKey); // Pass the active key to preserve its options
  }

  // emitFilteredData(data:any){
  //   console.log(data)
  //   console.log(data.filteredValue)
  //   this.filteredDataChange.emit(data);
  // }

  // emitFilteredData(activeKey?: string) {
  //   if (this.table) {
  //     let filteredData = this.backupArray;
  //     this.localFilter.forEach((key) => {
  //       const filterValues = this.filteredList[key].filter((item: any) => item.status).map((item: any) => item.name);
  //       if (filterValues.length > 0) {
  //         filteredData = filteredData.filter((item: any) => filterValues.includes(item[key]));
  //       }
  //     });
  //     console.log(filteredData)
  //     this.filteredDataChange.emit(filteredData);
  //     this.updateFilterOptions(filteredData, activeKey); // Pass the active key to preserve its options
  //   }
  // }
  updateFilterOptions(filteredData: any[], activeKey?: string) {

    const result: any = {};

    this.localFilter.forEach((key) => {
      if (key === activeKey) {
        // Preserve the current filter options for the active column
        result[key] = this.filteredList[key];
      } else {
        // Update the filter options for other columns based on filtered data
        result[key] = [];
        const uniqueValues = Array.from(new Set(filteredData.map((item: any) => item[key])));
        uniqueValues.forEach((value) => {
          const existingOption = this.filteredList[key].find((option: any) => option.name === value);
          if (existingOption) {
            // existingOption.status = true; // Set status to true for existing options
            result[key].push(existingOption);
          } else {
            result[key].push({ name: value, label: value, status: true });
          }
        });
      }
    });

    this.filteredList = result;
  }

  // emitFilteredData() {
  //   if (this.table) {
  //     let filteredData = this.backupArray;
  //     this.localFilter.forEach((key) => {
  //       const filterValues = this.filteredList[key].filter((item: any) => item.status).map((item: any) => item.name);
  //       if (filterValues.length > 0) {
  //         filteredData = filteredData.filter((item: any) => filterValues.includes(item[key]));
  //       }
  //     });
  //     this.filteredDataChange.emit(filteredData);
  //     this.updateFilterOptions(filteredData); // Update filter options based on filtered data
  //   }
  // }
  statusChange(option: any = "", key: any) {
    var tempArray: any = []
    this.filteredList[key].forEach((element: any) => {
      if (element.name == option.name) {
        element.status = !element.status
      }
      if (element.status) {
        tempArray.push(element.name)
      }
    })
    this.applyFilter(tempArray, key)
  }
  sortChange(order: string, key: any) {
    this.selectedSortType[key] = order;
    if (order === 'ascend') {
      this.tableDAta.sort((a, b) => (a[key] > b[key]) ? 1 : ((b[key] > a[key]) ? -1 : 0));
    } else if (order === 'descend') {
      this.tableDAta.sort((a, b) => (a[key] < b[key]) ? 1 : ((b[key] < a[key]) ? -1 : 0));
    }
    this.clonedArray = []
    this.clonedArray = JSON.parse(JSON.stringify(this.tableDAta));
    this.table?.reset();
    this.statusChange("", key);

  }

  trackByOption(index: number, option: any): any {
    return option ? option.name : undefined;
  }

  // selectAllFilter(isChecked:boolean, key: any) {
  //   var tempArray: any = []
  //   this.filteredList[key].forEach((element: any) => {
  //     element.status = isChecked;
  //     tempArray.push(element.name)
  //   })
  //   console.log(this.filteredList[key]);
  //   this.applyFilter(tempArray, key)
  // }

  selectAllFilter(isChecked: boolean, key: any) {
    var tempArray: any = [];
    const updatedList = this.filteredList[key].map((element: any) => {
      element.status = isChecked;
      tempArray.push(element.name);
      return { ...element }; // Create a new object to ensure immutability
    });
    this.filteredList[key] = []; // Clear the existing array reference
    setTimeout(() => {
      this.filteredList[key] = [...updatedList]; // Replace the array reference
    }, 0);
    this.applyFilter(tempArray, key);
  }

  selectAllValue(key: any) {
    return this.filteredList[key].every((item: any) => item.status === true)
  }

  clearAllFilter() {
    this.clonedArray = [];
    // Reset the table filters
    this.table?.reset();
    // Clear the search input and global filter
    this.searchValue = '';
    this.onSearchChange('');
    // Restore the clonedArray to its original state
    this.clonedArray = JSON.parse(JSON.stringify(this.backupArray));
    // Reset the filteredList to its initial state
    for (let key in this.filteredList) {
      if (Array.isArray(this.filteredList[key])) {
        this.filteredList[key].forEach(item => {
          item.status = false; // Reset the status of each filter option
        });
      }
    }
    // Clear the this.selectedSortType
    this.selectedSortType = {};
    // Do NOT clear the globalFilter, so the search box remains visible
    // Clear the local filter
    this.localFilter = [];
    //reset table data
    this.tableDAta = JSON.parse(JSON.stringify(this.backupArray));
    // Reset the filteredTableData
    this.filteredTableData = JSON.parse(JSON.stringify(this.backupArray));
    // set filter data
    this.setFilterData(this.tableDAta);

    // Emit the original data to ensure the table displays all records
    this.filteredDataChange.emit(this.clonedArray)

  }

  onTileButton1Click() {
    this.titleButton1Click.emit();
  }
}
