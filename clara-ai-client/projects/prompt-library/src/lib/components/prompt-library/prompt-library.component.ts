import { Component, EventEmitter, Input, Output, ViewEncapsulation } from '@angular/core';
import { AuditPrompt } from '../../models/audit-prompt.model';
import { PromptActions, PromptActionsAndPrompt } from '../../models/prompt-actions.model';
import { PromptFilters, PromptSearchModel } from '../../models/prompt-filters.model';
import { PromptLibraryService } from '../../services/prompt-library.service';
import { NameValue } from '../../shared/models/name-value.model';
import { Store } from '@ngrx/store';
import { Observable } from 'rxjs';
import { selectTranslation } from '@kpmgclara-aichat-lib/aichatstore';
import { ClaraAiTranslatePipe } from '@kpmgclara-aichat-lib/aichatservices';
import { PromptUIFilter } from '../../models/prompt-filter.model';



@Component({
    selector: 'lib-prompt-library',
    standalone: false,
    templateUrl: './prompt-library.component.html',
    styleUrl: './prompt-library.component.scss',
})

export class PromptLibraryComponent {
    promptContainerWidth: number = 100;
    show: boolean = true;
    backupSubCategoryList: any={}
    subCategoryList: any[] = []
    showLoadingSpinner: boolean = false;
    promptLibraryUIFilter: any[] = [];
    promptSearchInfo: PromptSearchModel = {
        value: '',
        disabled: false,
        maxLength: null,
        placeholder: 'promptLibrary.searchInPublishedPrompts',
        iconClass: '',
        iconSvgCode: `<svg width="24" height="24" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M18.9 20.3L13.3 14.7C12.8 15.1 12.225 15.4167 11.575 15.65C10.925 15.8833 10.2333 16 9.5 16C7.68333 16 6.146 15.371 4.888 14.113C3.62933 12.8543 3 11.3167 3 9.5C3 7.68333 3.62933 6.14567 4.888 4.887C6.146 3.629 7.68333 3 9.5 3C11.3167 3 12.8543 3.629 14.113 4.887C15.371 6.14567 16 7.68333 16 9.5C16 10.2333 15.8833 10.925 15.65 11.575C15.4167 12.225 15.1 12.8 14.7 13.3L20.325 18.925C20.5083 19.1083 20.6 19.3333 20.6 19.6C20.6 19.8667 20.5 20.1 20.3 20.3C20.1167 20.4833 19.8833 20.575 19.6 20.575C19.3167 20.575 19.0833 20.4833 18.9 20.3ZM9.5 14C10.75 14 11.8127 13.5627 12.688 12.688C13.5627 11.8127 14 10.75 14 9.5C14 8.25 13.5627 7.18733 12.688 6.312C11.8127 5.43733 10.75 5 9.5 5C8.25 5 7.18733 5.43733 6.312 6.312C5.43733 7.18733 5 8.25 5 9.5C5 10.75 5.43733 11.8127 6.312 12.688C7.18733 13.5627 8.25 14 9.5 14Z" fill="#1E49E2"/></svg>`
    };


    promptOriginalTabs: NameValue[] = [{ name: 'promptLibrary.publishedPrompts', value: 'publishedprompts', selected: true },
    { name: 'promptLibrary.myPrompts', value: 'myprompts', selected: false }];
    promptTabs: NameValue[] = [];
    promptTabsBackup: NameValue[] = structuredClone(this.promptTabs);

    promptFiltersList: PromptFilters[] = [];

    publishedPromptIconList: PromptActions[] = [
        {
            name: 'copy', iconClass: '', iconSvgCode: `<svg width="16" height="16" viewBox="0 0 14 14" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M10.7915 1.16699H5.5415C4.89984 1.16699 4.37484 1.69199 4.37484 2.33366V9.33366C4.37484 9.97533 4.89984 10.5003 5.5415 10.5003H10.7915C11.4332 10.5003 11.9582 9.97533 11.9582 9.33366V2.33366C11.9582 1.69199 11.4332 1.16699 10.7915 1.16699ZM10.7915 9.33366H5.5415V2.33366H10.7915V9.33366ZM2.0415 8.75033V7.58366H3.20817V8.75033H2.0415ZM2.0415 5.54199H3.20817V6.70866H2.0415V5.54199ZM6.12484 11.667H7.2915V12.8337H6.12484V11.667ZM2.0415 10.792V9.62533H3.20817V10.792H2.0415ZM3.20817 12.8337C2.5665 12.8337 2.0415 12.3087 2.0415 11.667H3.20817V12.8337ZM5.24984 12.8337H4.08317V11.667H5.24984V12.8337ZM8.1665 12.8337V11.667H9.33317C9.33317 12.3087 8.80817 12.8337 8.1665 12.8337ZM3.20817 3.50033V4.66699H2.0415C2.0415 4.02533 2.5665 3.50033 3.20817 3.50033Z" fill="var(--history-tab-icon-color-active)"/></svg>`
        },
    ];
    myPromptIconList: PromptActions[] = [
        // {
        //     name: 'Share', disabled: true, iconClass: '', iconSvgCode: `<svg width="16" height="16" viewBox="0 0 14 14" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M10.5 9.38033C10.0567 9.38033 9.66 9.55533 9.35667 9.82949L5.1975 7.40866C5.22667 7.27449 5.25 7.14033 5.25 7.00033C5.25 6.86033 5.22667 6.72616 5.1975 6.59199L9.31 4.19449C9.625 4.48616 10.0392 4.66699 10.5 4.66699C11.4683 4.66699 12.25 3.88533 12.25 2.91699C12.25 1.94866 11.4683 1.16699 10.5 1.16699C9.53167 1.16699 8.75 1.94866 8.75 2.91699C8.75 3.05699 8.77333 3.19116 8.8025 3.32533L4.69 5.72283C4.375 5.43116 3.96083 5.25033 3.5 5.25033C2.53167 5.25033 1.75 6.03199 1.75 7.00033C1.75 7.96866 2.53167 8.75033 3.5 8.75033C3.96083 8.75033 4.375 8.56949 4.69 8.27783L8.84333 10.7045C8.81417 10.827 8.79667 10.9553 8.79667 11.0837C8.79667 12.0228 9.56083 12.787 10.5 12.787C11.4392 12.787 12.2033 12.0228 12.2033 11.0837C12.2033 10.1445 11.4392 9.38033 10.5 9.38033ZM10.5 2.33366C10.8208 2.33366 11.0833 2.59616 11.0833 2.91699C11.0833 3.23783 10.8208 3.50033 10.5 3.50033C10.1792 3.50033 9.91667 3.23783 9.91667 2.91699C9.91667 2.59616 10.1792 2.33366 10.5 2.33366ZM3.5 7.58366C3.17917 7.58366 2.91667 7.32116 2.91667 7.00033C2.91667 6.67949 3.17917 6.41699 3.5 6.41699C3.82083 6.41699 4.08333 6.67949 4.08333 7.00033C4.08333 7.32116 3.82083 7.58366 3.5 7.58366ZM10.5 11.6787C10.1792 11.6787 9.91667 11.4162 9.91667 11.0953C9.91667 10.7745 10.1792 10.512 10.5 10.512C10.8208 10.512 11.0833 10.7745 11.0833 11.0953C11.0833 11.4162 10.8208 11.6787 10.5 11.6787Z" fill="#1E49E2"/></svg>`
        // },
        {
            name: 'copy', iconClass: '', iconSvgCode: `<svg width="16" height="16" viewBox="0 0 14 14" fill="none" xmlns="http://www.w3.org/2000/svg">
            <path d="M10.7915 1.16699H5.5415C4.89984 1.16699 4.37484 1.69199 4.37484 2.33366V9.33366C4.37484 9.97533 4.89984 10.5003 5.5415 10.5003H10.7915C11.4332 10.5003 11.9582 9.97533 11.9582 9.33366V2.33366C11.9582 1.69199 11.4332 1.16699 10.7915 1.16699ZM10.7915 9.33366H5.5415V2.33366H10.7915V9.33366ZM2.0415 8.75033V7.58366H3.20817V8.75033H2.0415ZM2.0415 5.54199H3.20817V6.70866H2.0415V5.54199ZM6.12484 11.667H7.2915V12.8337H6.12484V11.667ZM2.0415 10.792V9.62533H3.20817V10.792H2.0415ZM3.20817 12.8337C2.5665 12.8337 2.0415 12.3087 2.0415 11.667H3.20817V12.8337ZM5.24984 12.8337H4.08317V11.667H5.24984V12.8337ZM8.1665 12.8337V11.667H9.33317C9.33317 12.3087 8.80817 12.8337 8.1665 12.8337ZM3.20817 3.50033V4.66699H2.0415C2.0415 4.02533 2.5665 3.50033 3.20817 3.50033Z" fill="var(--history-tab-icon-color-active)"/></svg>` },
    ];
    promptList: AuditPrompt[] = [];

    @Input() showFullPromptButton:boolean=true;
    @Output() close = new EventEmitter<void>();
    @Output() promptClick = new EventEmitter<AuditPrompt>();
    @Output() promptIconClick = new EventEmitter<PromptActionsAndPrompt>();
    @Output() promptFilterChange = new EventEmitter<PromptFilters[]>();
    @Output() promptSearchChange = new EventEmitter<string>();
    @Output() fullPromptButtonClick = new EventEmitter<void>();
    @Output() promptUse = new EventEmitter<AuditPrompt>();
    @Output() expandedPromptClose = new EventEmitter<void>();

    selectedPrompt: AuditPrompt = new AuditPrompt();
    filteredPromptList: AuditPrompt[] = [];
    baseFilteredList: AuditPrompt[] = [];
    showFilters: boolean = true;
    showMetaFilters: boolean = true;
    promptIconsList: PromptActions[] = [];
    translateData$: Observable<any> | undefined;
    language: string = '';
    promptMenuList: any = [];
    promptKeyList: any = [];
    staticText: any;
    isMyPrompt: boolean = false;
    backupT1PrimaryCategry:any={};
    backupT2PrimaryCategry:any={};


    constructor(private promptLibraryService: PromptLibraryService, private store: Store, private claraAiTranslatePipe: ClaraAiTranslatePipe) {

    }

    ngOnInit(): void {
        this.promptConfig();
        this.promptIconsList = this.publishedPromptIconList;
    }
    transText() {
        this.translateData$ = this.store.select(selectTranslation);
        this.translateData$.subscribe((data) => {
            let translatedText = this.claraAiTranslatePipe.transform('header.headerAppText', data);
            // console.log('header.headerAppText: ', translatedText, data);
            this.staticText = data
            this.promptOriginalTabs = structuredClone(this.promptTabsBackup);
            this.promptTabs.forEach((tab: any) => {
                tab.name = this.translateText(tab.name, this.staticText);
            });
        });
    }
    promptConfig() {
        this.promptLibraryService.getPromptConfig().subscribe(
            (response: any) => {
                this.promptMenuList = response;
                this.promptMenuList.forEach((menu: any) => {
                    if (menu.Properties.IsVisible) {
                        this.promptKeyList.push(menu.Properties.Key.toLowerCase());
                    }
                });
                this.promptOriginalTabs.forEach((element: any) => {
                    if (this.promptKeyList.includes(element.value.toLowerCase())) {
                        this.promptTabs.push(element);
                    }
                })
                this.promptTabs[0].selected = true;
                this.transText();
                if (this.promptTabs[0].value == "publishedprompts") {
                    this.fetchPublishedPromptList();
                }
                else {
                    this.fetchMyPromptList();
                }

            })

    }

    translateText(key: string, data: any): string {
        return this.claraAiTranslatePipe.transform(key, data);
    }

    getTranslateVal(key: string) {
        const container = document.getElementById('hidden-container');
        if (!container) {
            return '';
        }
        const divs = container.getElementsByTagName('div');
        for (let i = 0; i < divs.length; i++) {
            if (divs[i].getAttribute('key') === key) {
                return divs[i].innerHTML;
            }
        }
        return '';
    }


    fetchPublishedPromptList() {
        this.showLoadingSpinner = true;
        this.promptLibraryService.getPublishedPrompts().subscribe(
            (response) => {
                this.isMyPrompt = false;
                this.promptList = [...response];
                this.filteredPromptList = [...this.promptList];
                this.baseFilteredList = [...this.promptList];
                this.addNotApplicable()
                this.showFilters = true;
                this.showLoadingSpinner = false;
                this.initializePromptFilters();
            },
            (error) => {
                this.showLoadingSpinner = false;
                // Handle error scenario here, e.g., display an error message to the user
            }
        );

    }

    fetchMyPromptList() {
        this.showLoadingSpinner = true;
        this.promptList = [];
        this.promptLibraryService.getMyPrompts().subscribe(
            (response) => {
                // console.log(response)
                this.isMyPrompt = true;
                this.promptList = response
                this.filteredPromptList = response
                this.baseFilteredList = response
                this.showFilters = false;
                this.showLoadingSpinner = false;
            },
            (error) => {
                this.showLoadingSpinner = false;
            }
        );

    }


    onClosePromptlibrary() {
        this.show = false;
        this.close.emit();
    }

    onPromptClick(prompt: AuditPrompt) {
        this.selectedPrompt = prompt;
        this.promptClick.emit(prompt);

    }

    onIconClick(promptAndIcon: PromptActionsAndPrompt) {
        this.promptIconClick.emit(promptAndIcon);
        if (promptAndIcon.iconDetails.name === 'copy') {
            // copy the extracted text to the clipboard
            navigator.clipboard.writeText(promptAndIcon.promptDetails.Properties.LongPrompt)
                .then(() => {
                }).catch(err => {
                });
        }
    }

    onRadioFilterChange(radioFilterValue: string) {
        this.promptFiltersList.forEach((filter) => {
            if (filter.filterType === 'radiobutton') {
                filter.filterArray.forEach((item) => {
                    if (item.value === radioFilterValue) {
                        item.selected = true;
                    } else {
                        item.selected = false;
                    }
                });
            }
        })

        // Check if Tier 2 is selected
        if (radioFilterValue === 'T2') {
            this.showMetaFilters = false;
             this.backupSubCategoryList=JSON.parse(JSON.stringify(this.backupT2PrimaryCategry))
            this.addPrimaryCategoryList();
        } else {
            this.showMetaFilters = true;
             this.backupSubCategoryList=JSON.parse(JSON.stringify(this.backupT1PrimaryCategry))
             if(this.promptFiltersList.length>4){
                this.yearSetterChange()}
                else{
                    this.addPrimaryCategoryList();}
        }
        this.filterPromptList();
    }

    onSelectFilterChange(selectedFilterValues: string[], selectedFilterName: string) {
         if(selectedFilterName.toLowerCase()=='year'|| selectedFilterName.toLowerCase()=='standardsetter'){
      this.yearSetterChange();
      }
        if (selectedFilterName == 'primaryCategory') {
            this.addSubcategoryList(selectedFilterValues);
        }
        this.promptFiltersList.forEach((filter) => {
            if (filter.filterName === selectedFilterName) {
                filter.filterArray.forEach((item) => {
                    item.selected = selectedFilterValues.includes(item.value);
                });
            }
        });

        this.filterPromptList();
    }

    onSearchChange(searchValue: string) {

        this.promptSearchInfo.value = searchValue;

        if (searchValue.trim() === '') {
            // Reset to the base filtered list if search value is cleared
            this.filteredPromptList = this.baseFilteredList;
        } else {
            // Always perform search on the baseFilteredList
            this.filteredPromptList = this.baseFilteredList.filter(prompt =>
                prompt.Name.toLowerCase().includes(searchValue.toLowerCase()) ||
                prompt.Description.toLowerCase().includes(searchValue.toLowerCase()) ||
                prompt.Properties.PromptIdentifierId.toLowerCase().includes(searchValue.toLowerCase()) ||
                prompt.Properties.Shortprompt.toLowerCase().includes(searchValue.toLowerCase()) ||
                prompt.Properties.LongPrompt.toLowerCase().includes(searchValue.toLowerCase())
            );
        }
    }

    onClearSearch(): void {
        this.promptSearchInfo.value = '';
        this.filteredPromptList = [...this.baseFilteredList];
    }

    // filterPromptList() {
    //     let selectedFilters: PromptFilters[] = [];
    //     this.promptFiltersList.forEach(filter => {
    //         const selectedItems = filter.filterArray.filter(item => item.selected);
    //         if (selectedItems.length > 0) {
    //             selectedFilters.push({
    //                 ...filter,
    //                 filterArray: selectedItems
    //             });
    //         }
    //     });

    //     // Ensure all required filters are present and have selected items
    //     const requiredFilters = ['Tiers', 'ENGAGEMENT.year', 'ENGAGEMENT.WorkflowVersion'];
    //     const hasAllRequiredFilters = requiredFilters.every(filterName =>
    //         selectedFilters.some(filter => filter.filterName.toLowerCase() === filterName.toLowerCase())
    //     );

    //     if (!hasAllRequiredFilters) {
    //         this.filteredPromptList = [];
    //         this.baseFilteredList = [];
    //         return;
    //     }

    //     // Filter the promptList based on the selected filters
    //     this.filteredPromptList = this.promptList.filter(prompt => {
    //         return selectedFilters.every(filter => {
    //             const filterName = filter.filterName.toLowerCase();
    //             if (filterName === 'tiers') {
    //                 return filter.filterArray.some(item => item.value === prompt.Properties.PromptTier);
    //             }
    //             if (filterName === 'engagement.year') {
    //                 return filter.filterArray.some(item =>
    //                     prompt.Tags.some(tag => tag.Key.toLowerCase() === 'engagement.year' && tag.Value.includes(item.value))
    //                 );
    //             }
    //             if (filterName === 'ENGAGEMENT.WorkflowVersion') {
    //                 return filter.filterArray.some(item =>
    //                     prompt.Tags.some(tag => tag.Key.toLowerCase() === 'ENGAGEMENT.WorkflowVersion' && tag.Value.includes(item.value))
    //                 );
    //             }
    //             return true;
    //         });
    //     });
    //     this.baseFilteredList = this.filteredPromptList; // Update baseFilteredList after filtering
    // }
    onSingleSeletFilter(selectedFilterValues: any, selectedFilterName: any){
    this.onSelectFilterChange(selectedFilterValues.value,selectedFilterName)
  }

    filterPromptList() {
        let selectedFilters: PromptFilters[] = [];
        this.promptFiltersList.forEach(filter => {
            const selectedItems = filter.filterArray.filter(item => item.selected);
            if (selectedItems.length > 0) {
                selectedFilters.push({
                    ...filter,
                    filterArray: selectedItems
                });
            }
        });

        const isTier2Selected = selectedFilters.some(filter =>
            filter.filterName.toLowerCase() === 'tiers' &&
            filter.filterArray.some(item => item.value === 'T2')
        );


        if (isTier2Selected) {
        const requiredFilters = ['Tiers','primaryCategory',"subCategory"];
       const hasAllRequiredFilters = requiredFilters.every(filterName =>
       selectedFilters.some(filter => filter.filterName.toLowerCase() === filterName.toLowerCase())
     );

      // this.filteredPromptList = this.promptList.filter(prompt =>
      //   prompt.Properties.PromptTier === 'T2'
        
      // );
       this.filteredPromptList = this.promptList.filter(prompt => {
      return selectedFilters.every(filter => {
        const filterName = filter.filterName.toLowerCase();
        if (filterName === 'tiers') {
          return filter.filterArray.some(item => item.value === prompt.Properties.PromptTier);
        }
         if (filterName === 'primarycategory') {
           return filter.filterArray.some(item =>
             prompt.Properties.PrimaryCategory==item.value
           );
         }
         if (filterName === 'subcategory') {
           return filter.filterArray.some(item =>
             prompt.Properties.SubCategory==item.value
           );
         }

        return true;
      });
    });
      this.baseFilteredList = this.filteredPromptList; // Update baseFilteredList after filtering
      return;
    }


        // Check if Tier 2 is selected
        // const isTier2Selected = selectedFilters.some(filter =>
        //     filter.filterName.toLowerCase() === 'tiers' &&
        //     filter.filterArray.some(item => item.value === 'T2')
        // );

        // If Tier 2 is selected, only filter by Tier
        // if (isTier2Selected) {
        //     this.filteredPromptList = this.promptList.filter(prompt =>
        //         prompt.Properties.PromptTier === 'T2'
        //     );
        //     this.baseFilteredList = this.filteredPromptList; // Update baseFilteredList after filtering
        //     return;
        // }

        // Ensure all required filters are present and have selected items
        const requiredFilters = ['Tiers', 'year', 'standardSetter','primaryCategory',"subCategory"];
        const hasAllRequiredFilters = requiredFilters.every(filterName =>
            selectedFilters.some(filter => filter.filterName.toLowerCase() === filterName.toLowerCase())
        );

        // if (!hasAllRequiredFilters) {
        //     this.filteredPromptList = [];
        //     this.baseFilteredList = [];
        //     return;
        // }

        // Filter the promptList based on the selected filters
        this.filteredPromptList = this.promptList.filter(prompt => {
      return selectedFilters.every(filter => {
        const filterName = filter.filterName.toLowerCase();
        if (filterName === 'tiers') {
          return filter.filterArray.some(item => item.value === prompt.Properties.PromptTier);
        }
        if (filterName === 'year') {
          return filter.filterArray.some(item =>
          prompt.Tags.some(tag => tag.Key.toLowerCase() === 'year' && tag.Value.includes(item.value))
         );
        }
        if (filterName === 'standardsetter') {
          return filter.filterArray.some(item =>
            prompt.Tags.some(tag => tag.Key.toLowerCase() === 'opinion.gaas' && tag.Value.includes(item.value))
          );
        }
        if (filterName === 'primarycategory') {
          return filter.filterArray.some(item =>
            prompt.Properties.PrimaryCategory==item.value
          );
        }
        if (filterName === 'subcategory') {
          return filter.filterArray.some(item =>
            prompt.Properties.SubCategory==item.value
          );
        }

        return true;
      });
    });
        this.baseFilteredList = this.filteredPromptList; // Update baseFilteredList after filtering
    }

    onPromptTabChange(promptTab: NameValue) {
        //close expanded prompt window
        this.onExpandedPromptClose();

        this.promptTabs.forEach(tab => {
            tab.selected = tab.value === promptTab.value;
        });
        // console.log(this.promptTabs)
        if (promptTab.value === 'myprompts') {
            this.promptIconsList = this.myPromptIconList;
            this.promptSearchInfo.placeholder = 'promptLibrary.searchInMyPrompts';
            this.fetchMyPromptList();
        } else {
            this.promptIconsList = this.publishedPromptIconList;

            this.promptSearchInfo.placeholder = 'promptLibrary.searchInPublishedPrompts';
            this.fetchPublishedPromptList();
        }
    }

    onExpandedPromptClose() {
        this.selectedPrompt = new AuditPrompt();
        this.expandedPromptClose.emit();
    }

    onFullPromptUse(prompt: AuditPrompt) {
        // set the selected prompt in to store
        this.promptUse.emit(prompt);
    }



    initializePromptFilters(): void {
        if (this.promptLibraryUIFilter.length === 0) {
            this.showLoadingSpinner = true;
            this.promptLibraryService.getMetaDataFilters().subscribe(
                (response: any[]) => {
                    this.showLoadingSpinner = false;
                    let primaryCategryFilter = new PromptFilters();
                    this.promptLibraryUIFilter = response.filter((res) => res.EnableFilter);
                    this.promptLibraryUIFilter.forEach((elemnt:any)=>{
            if(elemnt.Key.toLowerCase()=="primarycategory"){
              elemnt.Value.forEach((item:any) => {
                this.backupSubCategoryList[item] = [];
                  });
            }
          })
                        
                        let sublist:any=[]
                        this.promptList.forEach((element:any)=>{
                             if(element.Properties.PromptTier=='T1'){
                  if((this.backupT1PrimaryCategry[element.Properties.PrimaryCategory]==undefined ) ){
                    this.backupT1PrimaryCategry[element.Properties.PrimaryCategory]=[];
                     this.promptLibraryUIFilter.forEach((elemnt:any)=>{
                  if(elemnt.Key.toLowerCase()=="primarycategory"){
                     elemnt.Value.push(element.Properties.PrimaryCategory)
                      }
                    })
              }
              if(!this.backupT1PrimaryCategry[element.Properties.PrimaryCategory].includes(element.Properties.SubCategory)  ){ 
              this.backupT1PrimaryCategry[element.Properties.PrimaryCategory].push(element.Properties.SubCategory)
               sublist.push(element.Properties.SubCategory)
              }
             }else if(element.Properties.PromptTier=='T2'){
                  if((this.backupT2PrimaryCategry[element.Properties.PrimaryCategory]==undefined ) ){
                    this.backupT2PrimaryCategry[element.Properties.PrimaryCategory]=[];
                     this.promptLibraryUIFilter.forEach((elemnt:any)=>{
                  if(elemnt.Key.toLowerCase()=="primarycategory"){
                     elemnt.Value.push(element.Properties.PrimaryCategory)
                      }
                    })
              }
              if(!this.backupT2PrimaryCategry[element.Properties.PrimaryCategory].includes(element.Properties.SubCategory)  ){ 
              this.backupT2PrimaryCategry[element.Properties.PrimaryCategory].push(element.Properties.SubCategory)
              //  sublist.push(element.Properties.SubCategory)
              }
             }
                            


                    })
                    this.backupSubCategoryList=JSON.parse(JSON.stringify(this.backupT1PrimaryCategry));



                    this.promptLibraryUIFilter = response.filter((res) => res.EnableFilter);
                    this.promptFiltersList = [
                        {
                            filterName: 'Tiers',
                            filterType: 'radiobutton',
                            filterArray: [{ name: 'promptLibrary.tierOneAudit', value: 'T1', selected: true }, { name: 'promptLibrary.tierTwoAudit', value: 'T2', selected: false }],
                            defaultValue: 'T1',
                            placeHolder:""
                        },
                    ];
                    this.promptLibraryUIFilter.forEach((filter: any) => {
                        const filterEntry = new PromptFilters();
                        filterEntry.filterName = filter.Key;
                        filterEntry.placeHolder="promptLibrary."+filter.Key;
                        filterEntry.filterType = 'singleselect';
                        filterEntry.defaultValue = filter.DefaultValue;
                         if(filter.Key=="primaryCategory"){
                            filter.Value= Object.keys(this.backupSubCategoryList)
                        }
                        if(filter.Key=="subCategory"){
                            filter.Value=sublist
                        }
                        filterEntry.filterArray = filter.Value.map((value: any) => {
                            const obj = { name: value, value: value, selected: false };
                            obj.selected = (obj.value === filterEntry.defaultValue  || '' === filterEntry.defaultValue )? true : false;
                            return obj;
                        });

                        this.promptFiltersList.push(filterEntry);
                    });
                    if(this.promptFiltersList.length>4){
                    let temp = this.promptFiltersList[1];
                    this.promptFiltersList[1] = this.promptFiltersList[2];
                    this.promptFiltersList[2] = temp;
                    this.yearSetterChange();;     
                    }
                    this.filterPromptList();
                    // console.log(this.promptFiltersList)
                },
                (error) => {
                    this.showLoadingSpinner = false;
                }
            );
        } else {
            this.filterPromptList();
        }

    }
  addSubcategoryList(data:any){
    var sublist:any=[]
    data.forEach((element:any)=>{
      this.backupSubCategoryList[element].forEach((subdat:any) => {
         sublist.push(subdat)
      });
    })
    var tempsublist:any=[]
    this.promptFiltersList.forEach((element:any)=>{
      if(element.filterName=="subCategory"){
       element.filterArray.forEach((filter:any)=>{
        if(sublist.includes(filter.name) ){ 
          tempsublist.push(filter)
        }    
       })
       element.filterArray=tempsublist
      }
    })

     this.promptFiltersList.forEach((element:any)=>{
      if(element.filterName=="subCategory"){
         sublist.forEach((subdata:any)=>{
          if(!element.filterArray.some((item:any) => item.name===subdata)){
           element.filterArray.push( { name: subdata, value: subdata, selected: true })
          }

        })
      }
     })
   
    
  } 
addPrimaryCategoryList(){
    var prilist:any=[]
    this.promptFiltersList.forEach((element:any)=>{
      if(element.filterName=="primaryCategory"){
      element.filterArray=[];
      prilist=Object.keys(this.backupSubCategoryList)
      prilist.forEach((pri:any)=>{
        element.filterArray.push({name:pri,value:pri,selected:true})
      })

       element.filterArray.forEach((filter:any)=>{ 
       })
      //  element.filterArray=tempsublist
      }
    })
    this.addSubcategoryList(prilist)
  }
    displaySubCategory(primaryList: string[]) {
        var temp = JSON.parse(JSON.stringify(this.subCategoryList))
        // console.log(this.backupSubCategoryList)
        // Adding list to sub category
        primaryList.forEach((element) => {
            this.backupSubCategoryList.forEach((sub:any) => {
                if (element == sub.parentId) {
                    if (temp.find((obj: any) => obj.value === sub.value) === undefined) {
                        const list = { name: sub.name, value: sub.value, selected: false, parentId: sub.parentId };
                        temp.push(list)
                    }
                }
            })
        })

        // removing the category
        temp = temp.filter((element: any) => {
            return primaryList.some(data => data === element.parentId);
        });
        this.subCategoryList = [];
        setTimeout(() => {
            this.subCategoryList = temp;
        }, 1);
        // console.log(this.subCategoryList)
    }


    yearSetterChange(){
     let tempYear:any;
      let tempSetter:any;
      let tempYearPrimary:any=[];
      let tempYearelementId:any=[]
      let tempSetterPrimary:any=[];
      let tempSetterelmentId:any=[]
      let tempPrimary:any=[];
      let tempIdprimar:any=[]
    let tempYearSub:any=[];
    let tempSetterSub:any=[];
    let tempSub:any=[];
      this.promptFiltersList.forEach((element:any)=>{
        if(element.filterName=="standardSetter"){
          element.filterArray.forEach((data:any)=>{(data.selected)?tempSetter=data.name:""})
          
        }else if(element.filterName=="year"){
          element.filterArray.forEach((data:any)=>{(data.selected)?tempYear=data.name:""})
        }
      })
      
      this.promptList.forEach((element:any)=>{
       element.Tags.forEach((tag:any)=>{
          if(tag.Key.toLowerCase() === 'opinion.gaas' ){
            if(tag.Value.includes(tempSetter)){
              tempSetterelmentId.push(element)
            }
          }  
          
        })
      })
      this.promptList.forEach((element:any)=>{
       element.Tags.forEach((tag:any)=>{
          if(tag.Key.toLowerCase() === 'year' ){
            if(tag.Value.includes(tempYear)){
              tempYearelementId.push(element)
            }
          }     
        })
      })
       tempYearelementId.filter((valueyear:any) => {
        tempSetterelmentId.some((valuesetter:any)=>{ 
        if(valueyear.Id==valuesetter.Id){tempIdprimar.push(valuesetter)}
        return valueyear.Id==valuesetter.Id
      })
    });

     this.backupSubCategoryList=JSON.parse(JSON.stringify(this.backupT1PrimaryCategry));

     tempIdprimar.forEach((element:any)=>{
       element.Tags.forEach((tag:any)=>{
          if(tag.Key.toLowerCase() === 'opinion.gaas' ){
            if(tag.Value.includes(tempSetter)){
              if (!tempSetterPrimary.includes(element.Properties.PrimaryCategory)) {
                tempSetterPrimary.push(element.Properties.PrimaryCategory);               
              }
              if (!tempSetterSub.includes(element.Properties.SubCategory)) {
                tempSetterSub.push(element.Properties.SubCategory);
              }

            }
          }  
          
        })
      })
      tempIdprimar.forEach((element:any)=>{
       element.Tags.forEach((tag:any)=>{
          if(tag.Key.toLowerCase() === 'year' ){
            if(tag.Value.includes(tempYear)){
              if (!tempYearPrimary.includes(element.Properties.PrimaryCategory)) {
                tempYearPrimary.push(element.Properties.PrimaryCategory);
              }
              if (!tempYearSub.includes(element.Properties.SubCategory)) {
                tempYearSub.push(element.Properties.SubCategory);  
              }
            }
          }  

          
        })
      })
       tempPrimary = tempYearPrimary.filter((value:any) => tempSetterPrimary.includes(value));
      tempSub= tempYearSub.filter((value:any) => tempSetterSub.includes(value));
    this.promptFiltersList.forEach((elemnt:any)=>{
        if(elemnt.filterName.toLowerCase()=="primarycategory"){
                elemnt.filterArray=[]
                tempPrimary.forEach((data:any)=>{
                  elemnt.filterArray.push({name: data, value: data, selected: true});
                  this.backupSubCategoryList[data]=this.backupSubCategoryList[data].filter((item:any)=>tempSub.includes(item))
                  })
                // console.log(elemnt.filterArray)
              }
               if(elemnt.filterName.toLowerCase()=="subcategory"){
                elemnt.filterArray=[]
                tempSub.forEach((data:any)=>{
                  elemnt.filterArray.push({name: data, value: data, selected: true});
                })
               }                    
                    });

      // console.log(this.promptFiltersList)  

  }
    onFullPromptButtonClick() {
        // Emit event to open full prompt
        this.fullPromptButtonClick.emit();
    }
    addNotApplicable() {
    for (const prompt of this.promptList) {
      if (prompt?.Properties?.PromptTier === "T1") {
        const gaasTag = prompt.Tags?.find((tag: any) => tag.Key?.toLowerCase() === "opinion.gaas");
        if (gaasTag && Array.isArray(gaasTag.Value) && gaasTag.Value.length === 0) {
          gaasTag.Value.push("Not applicable");
        }
      }
    }
  }


}
