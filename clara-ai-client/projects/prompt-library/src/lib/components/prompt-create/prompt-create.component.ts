import { Component, OnInit, EventEmitter, Output, ViewChild, ElementRef, ViewEncapsulation, Input } from '@angular/core';
import { NameValue } from '@kpmgclara-aichat-lib/design-library';
import { PromptCreateService } from '../../services/prompt-create.service';
import { Store } from '@ngrx/store';
import { Observable } from 'rxjs';
import { selectTranslation } from '@kpmgclara-aichat-lib/aichatstore';
import { ClaraAiTranslatePipe } from '@kpmgclara-aichat-lib/aichatservices';
import { PromptUIFilter } from '../../models/prompt-filter.model';
import { PromptLibraryService } from '../../services/prompt-library.service';
import { AuditPrompt } from '../../models/audit-prompt.model';
import { ToasterService } from '@kpmgclara-aichat-lib/design-library';

export class createPrompt {
  name: string = '';
  persona: string = '';
  goal: string = '';
  instructions: string = '';
  example: string = '';
  constructor() {
    this.name = '';
    this.persona = '';
    this.goal = '';
    this.instructions = '';
    this.example = '';
  }
}
export class Tab {
  name: string;
  value: string;
  isSelected: boolean;
  breadcrumbs?: any;
  constructor() {
    this.name = '';
    this.value = '';
    this.isSelected = false;
  }
}
@Component({
  selector: 'lib-prompt-create',
  encapsulation: ViewEncapsulation.None,
  templateUrl: './prompt-create.component.html',
  styleUrl: './prompt-create.component.scss'
})
export class PromptCreateComponent implements OnInit {
  promptLibrary = {
    promptTemplate: 'Prompt Template',
    savePrompt: 'Save Prompt',
  };
  prompt: createPrompt = new createPrompt();
  generatedprompt: string = '';
  showgeneratePrompt: boolean = false;
  promptdefaultLength: number = 50000;
  savePromptData: { name: string; prompt: string } = { name: '', prompt: '' };
  translateData$: Observable<any> | undefined;
  showLoadingSpinner: boolean = false;
  promptList: AuditPrompt[] = [];
  staticText:any;
  checkDuplicate: boolean = false;
  promptCreateExampleLimit: number = 10000;
  promptCreateGoalLimit: number = 10000;
  promptCreateInstructionLimit: number = 10000;
  promptCreatePersonaLimit: number = 100;
  promptCreatePromptNameLimit: number = 100;
  promptCreatePromptLimit: number = 50000

  @Output() closeCustomPrompt: EventEmitter<boolean> = new EventEmitter<boolean>();
  @Output() close: EventEmitter<any> = new EventEmitter<any>();
  @Output() toMyPrompt = new EventEmitter<any[]>();
  @ViewChild('exampleHeight') exampleHeight: ElementRef | undefined;
  @Input() promptSettings: any = {};

  activePromptTab: NameValue = { name: this.promptLibrary.promptTemplate, value: this.promptLibrary.promptTemplate, selected: true };
  tabs: NameValue[] = [
    { name: 'promptTemplate', value: this.promptLibrary.promptTemplate, selected: true },
    { name: 'savePrompt', value: this.promptLibrary.savePrompt, selected: false },
  ];
  sessionId: string = '';


  constructor(private promptCreateService: PromptCreateService,
    private promptLibraryService: PromptLibraryService,
    private toasterService: ToasterService,
    private store: Store, private claraAiTranslatePipe: ClaraAiTranslatePipe
  ) {

  }
  ngOnInit(): void {
    this.fetchMyPromptList();
    this.translateData$ = this.store.select(selectTranslation);
    this.translateData$.subscribe((data) => {
      this.staticText= this.claraAiTranslatePipe.transform('promptLibrary', data);
      // console.log('header.headerAppText: ', translatedText, data);
      this.tabs.forEach((tab) => {
        tab.name = this.claraAiTranslatePipe.transform(tab.name, this.staticText);
      });
    });
    this.promptCreateExampleLimit = this.promptSettings.promptCreateExampleLimit
    this.promptCreateGoalLimit = this.promptSettings.promptCreateGoalLimit
    this.promptCreateInstructionLimit = this.promptSettings.promptCreateInstructionLimit
    this.promptCreatePersonaLimit = this.promptSettings.promptCreatePersonaLimit
    this.promptCreatePromptNameLimit = this.promptSettings.promptCreatePromptNameLimit
    this.promptCreatePromptLimit = this.promptSettings.promptCreatePromptLimit
  }
  autoResize(event: Event): void {
    const textarea = event.target as HTMLTextAreaElement;

    // Reset the height to auto to get the correct scrollHeight
    textarea.style.height = 'auto';

    // Calculate the new height based on the scrollHeight
    const newHeight = Math.min(textarea.scrollHeight, 7 * 16); // 7rem in pixels (assuming 1rem = 16px)

    // Set the new height
    textarea.style.height = `${newHeight}px`;
    if (newHeight >= 7 * 16) {
      textarea.style['overflowY'] = 'auto';
    } else {
      textarea.style['overflowY'] = 'hidden';
    }
  }
  trimSpaces(data: string): string {
    // Ensure the input is treated as a string and trim trailing spaces
    return data.trim();
  }

  enableSubmit() {
    if (this.trimSpaces(this.prompt.name) != '' && this.trimSpaces(this.prompt.goal) != '' && this.trimSpaces(this.prompt.instructions) != '' && !this.checkDuplicate) {
      return false;
    } else {
      return true;
    }
  }

  enableSave() {
    if (this.trimSpaces(this.generatedprompt)) {
      return false;
    }
    else {
      return true;
    }
  }

  reset() {
    this.prompt = new createPrompt();
  }

  submitPrompt() {
    const { ...payload } = this.prompt;
    this.showgeneratePrompt = true
    this.showLoadingSpinner = true;
    this.promptCreateService.generatePrompt(payload).subscribe({
      next: (response) => {
        this.generatedprompt = response.answer;
        this.showLoadingSpinner = false;
      },
      error: (error) => {
        let temp = {
          title: "Some Error Occured",
          message: "Some Error Occured",
          severity: 'error',
          life: 3000,
          sticky: false,
        }
        this.showgeneratePrompt = false;
        this.toasterService.showToast(temp)
        // console.log(error)
        this.showLoadingSpinner = false;
      }
    })

    // this.loaderService.show();
    // this.sharedService.post('api/custom-prompts/generate',payload).subscribe({
    //   next: (response) => {
    //     this.loaderService.hide();
    //     this.generatedprompt=response.data;
    //     this.showgeneratePrompt=true
    //   },
    //   error: (error)=>{
    //     this.loaderService.hide();
    //   }
    // });
  }
  savePrompt(data: any) {
    let payload: any = {};
    payload.name = this.prompt.name;
    // console.log(data)
    // this.generatedprompt="welcome"
    // payload.prompt=btoa(unescape(encodeURIComponent(this.generatedprompt)));
    // this.loaderService.show();
    // this.sharedService.post('api/custom-prompts',payload).subscribe({
    //   next: (response) => {
    //     this.loaderService.hide();
    //     data=='chat'?this.moveToMyChat() :this.moveToMyPrompt()
    //   },
    //   error: (error)=>{
    //     this.loaderService.hide();
    //   }
    // });
  }

  moveToMyPrompt() {
    this.closeCustomPrompt.emit();
  }

  moveToMyChat() {
    // this.chatSessionService.setPromptText(this.generatedprompt);
    this.close.emit(this.generatedprompt);
  }

  onTabSelected(tabChoosen: NameValue) {
    this.activePromptTab = tabChoosen;
    this.tabs.forEach((t) => {
      t.selected = t.value === tabChoosen.value;
    });
    (this.activePromptTab.value == this.promptLibrary.promptTemplate) ? this.checkDuplicateFileName(this.prompt.name) : this.checkDuplicateFileName(this.savePromptData.name);
  }

  resetSavePrompt() {
    this.generatedprompt = "";
    this.savePromptData = { name: '', prompt: '' };
    this.checkDuplicate = false;
  }

  saveGeneratePrompt() {
    const payload = {
      name: this.prompt.name,
      prompt: this.generatedprompt,
    };
    this.showLoadingSpinner = true;
    this.promptCreateService.savePrompt(payload).subscribe({
      next: (response) => {
        // console.log(response)
        this.showLoadingSpinner = false;
        this.goTOMyPrompt();
      }
    })
    // this.loaderService.show();
    // this.sharedService.post('api/custom-prompts', payload).subscribe({
    //   next: (response) => {
    //     this.loaderService.hide();
    //     this.moveToMyPrompt();
    //   },
    //   error: (error) => {
    //     this.loaderService.hide();
    //   }
    // });
  }

  goTOMyPrompt() {
    this.toMyPrompt.emit();
  }
  saveCustomPrompt() {
    const payload = {
      name: this.savePromptData.name,
      prompt: this.savePromptData.prompt,
    };
    this.promptCreateService.savePrompt(payload).subscribe({
      next: (response) => {
        // console.log(response)
        this.toMyPrompt.emit();
      }
    })
    // this.loaderService.show();
    // this.sharedService.post('api/custom-prompts', payload).subscribe({
    //   next: (response) => {
    //     this.loaderService.hide();
    //     this.moveToMyPrompt();
    //   },
    //   error: (error) => {
    //     this.loaderService.hide();
    //   }
    // });
  }
  checkDuplicateFileName(data: string) {

    this.promptList.some((element) => {
      if (this.trimSpaces(element.Name) === this.trimSpaces(data)) {
        this.checkDuplicate = true;
        return true; // Exit the loop
      }
      this.checkDuplicate = false;
      return false;
    });
  }
  fetchMyPromptList() {
    this.showLoadingSpinner = true;
    this.promptLibraryService.getMyPrompts().subscribe(
      (response) => {
        this.promptList = [...response];

        this.showLoadingSpinner = false;
      },
      (error) => {
        this.showLoadingSpinner = false;
      }
    );
    // console.log(this.promptList)
  }

  
}


