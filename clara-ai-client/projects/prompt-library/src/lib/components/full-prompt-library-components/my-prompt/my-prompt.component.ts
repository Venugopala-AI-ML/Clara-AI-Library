import { Component, EventEmitter, Input, Output, ViewEncapsulation } from '@angular/core';
import { PromptLibraryService } from '../../../services/prompt-library.service';
import { AuditPrompt } from '../../../models/audit-prompt.model';
import { PromptFilters, PromptSearchModel } from '../../../models/prompt-filters.model';
import { Store } from '@ngrx/store';
import { Observable } from 'rxjs';
import { selectTranslation } from '@kpmgclara-aichat-lib/aichatstore';
import { ClaraAiTranslatePipe } from '@kpmgclara-aichat-lib/aichatservices';
import { PromptCreateService } from '../../../services/prompt-create.service';

@Component({
  selector: 'lib-my-prompt',
  templateUrl: './my-prompt.component.html',
  styleUrl: './my-prompt.component.scss'
})
export class MyPromptComponent {

  showLoadingSpinner: boolean = false;
  promptList: AuditPrompt[] = [];
  filteredPromptList: AuditPrompt[] = [];
  baseFilteredList: AuditPrompt[] = [];
  deleteDialog:boolean=false;
  deleteId:string=""
  promptSearchInfo: PromptSearchModel = {
      value: '',
      disabled: false,
      maxLength: null,
      placeholder: 'promptLibrary.searchInMyPrompts',
      iconClass: '',
      iconSvgCode: `<svg width="24" height="24" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M18.9 20.3L13.3 14.7C12.8 15.1 12.225 15.4167 11.575 15.65C10.925 15.8833 10.2333 16 9.5 16C7.68333 16 6.146 15.371 4.888 14.113C3.62933 12.8543 3 11.3167 3 9.5C3 7.68333 3.62933 6.14567 4.888 4.887C6.146 3.629 7.68333 3 9.5 3C11.3167 3 12.8543 3.629 14.113 4.887C15.371 6.14567 16 7.68333 16 9.5C16 10.2333 15.8833 10.925 15.65 11.575C15.4167 12.225 15.1 12.8 14.7 13.3L20.325 18.925C20.5083 19.1083 20.6 19.3333 20.6 19.6C20.6 19.8667 20.5 20.1 20.3 20.3C20.1167 20.4833 19.8833 20.575 19.6 20.575C19.3167 20.575 19.0833 20.4833 18.9 20.3ZM9.5 14C10.75 14 11.8127 13.5627 12.688 12.688C13.5627 11.8127 14 10.75 14 9.5C14 8.25 13.5627 7.18733 12.688 6.312C11.8127 5.43733 10.75 5 9.5 5C8.25 5 7.18733 5.43733 6.312 6.312C5.43733 7.18733 5 8.25 5 9.5C5 10.75 5.43733 11.8127 6.312 12.688C7.18733 13.5627 8.25 14 9.5 14Z" fill="#1E49E2"/></svg>`
    };
  translateData$: Observable<any> | undefined;
  @Output() promptClick = new EventEmitter<any>();
  @Input() promptSettings: any = {};
  constructor(private promptLibraryService: PromptLibraryService, 
    private store: Store, private claraAiTranslatePipe: ClaraAiTranslatePipe,
  private promptCreateService: PromptCreateService,) {
  } ngOnInit(): void {
    this.translateData$ = this.store.select(selectTranslation);
            this.translateData$.subscribe((data) => {
                let translatedText = this.claraAiTranslatePipe.transform('header.headerAppText', data);
                // console.log('header.headerAppText: ', translatedText, data);
                
            });
    this.fetchMyPromptList();
    // this.fetchPublishedPromptList();
  }

  fetchMyPromptList() {
    this.showLoadingSpinner = true;
    this.promptLibraryService.getMyPrompts().subscribe(
      (response) => {
        this.promptList = [...response];
        this.filteredPromptList = [...this.promptList];
        this.baseFilteredList = [...this.promptList];
        this.showLoadingSpinner = false;
      },
      (error) => {
        this.showLoadingSpinner = false;
      }
    );
    // console.log(this.promptList)
  }
  fetchPublishedPromptList() {
    this.showLoadingSpinner = true;
    this.promptLibraryService.getPublishedPrompts().subscribe(
      (response) => {
        this.promptList = [...response];
        this.filteredPromptList = [...this.promptList];
        this.baseFilteredList = [...this.promptList];
        this.showLoadingSpinner = false;
      //  console.log(this.promptList)
      },
      (error) => {
        this.showLoadingSpinner = false;
      }
    );
    // console.log(this.promptList)
  }

  onSearchChange(searchValue:any){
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

  promptreturn(data:AuditPrompt){
    this.promptClick.emit(data);
  }
  promptDelete(data:AuditPrompt){
    this.deleteDialog=true;
    this.deleteId=data.Id
  }
  deleteActivity(){
    this.showLoadingSpinner=true;

    this.promptCreateService.deleteRuns(this.deleteId).subscribe(
      (response:any) => {
        // console.log(response)
        this.showLoadingSpinner=false;
        this.fetchMyPromptList();
      },
      (error) => {
        this.showLoadingSpinner = false;
      }
     )
    
    this.deleteDialog=false;
  }
  promptEditSave(data:AuditPrompt){
    // console.log(data)
    var temp = {
      "Id": data.Id,
      "IsActive": true,
      // "CreatedOn": "0001-01-01T00:00:00",
      // "ModifiedOn": "0001-01-01T00:00:00",
      // "CreatedBy": "",
      // "ModifiedBy": "",
      "Name": data.Name,
      "Description": "",
      "Properties": {
      "PromptIdentifierId": "",
      "PromptType": "User",
      "PromptTier": "",
      "SortOrder": "",
      "CategoryId": "",
      "Category": "",
      "PrimaryCategory": "",
      "SubCategory": "0",
      "ExamplePrompt": "",
      "Shortprompt": data.Properties.Shortprompt,
      "LongPrompt": data.Properties.LongPrompt,
      "UpdatedPrompt": "",
      "PersonaId": "",
      "DatasourceId": "",
      "Ranking": "0",
      "PostiveCount": "",
      "NegativeCount": "",
      "StatusId": "1",
      "PublishTypeId": "",
      "ConversationStyleId": "",
      "ConversationTemperature": ""
      
      },
      "Tags": [
        {
        "Key": "",
        "Value":[""]
        }
       ],
      "ValidationMessage": ""
     }

    
    this.promptCreateService.editSavePrompt(data).subscribe(
      (response:any) => {
        // console.log(response)
      } )
    }
  
}
