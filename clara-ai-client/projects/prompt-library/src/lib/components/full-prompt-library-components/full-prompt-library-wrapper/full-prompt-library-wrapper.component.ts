import { Component, EventEmitter, Output } from '@angular/core';
import { Tab } from '../../../models/tab.model'
import { AuditPrompt } from '../../../models/audit-prompt.model';
import { Store } from '@ngrx/store';
import { Observable } from 'rxjs';
import { selectTranslation } from '@kpmgclara-aichat-lib/aichatstore';
import { ClaraAiTranslatePipe, ThemesService } from '@kpmgclara-aichat-lib/aichatservices';
import { BreadcrumbService } from '@kpmgclara-aichat-lib/aichatservices';
import { PromptLibraryService } from '../../../services/prompt-library.service';
import { PromptCreateService } from '../../../services/prompt-create.service';

@Component({
  selector: 'lib-full-prompt-library-wrapper',
  templateUrl: './full-prompt-library-wrapper.component.html',
  styleUrl: './full-prompt-library-wrapper.component.scss'
})
export class FullPromptLibraryWrapperComponent {
  @Output() close: EventEmitter<boolean> = new EventEmitter<boolean>();
  @Output() promptClick = new EventEmitter<AuditPrompt>();
  promptLibrary: any = {
    "publishedPrompts": "Published Prompts",
    "myPrompts": "My Prompts",
    "createYourOwnPrompt": "Create your own prompt",
    "promptIdeas": "Prompt Ideas"


  }
  orginalTabs: Tab[] = [
    { name: 'promptLibrary.publishedPrompts', value: 'publishedPrompts', isSelected: false },
    { name: 'promptLibrary.myPrompts', value: 'myPrompts', isSelected: false },
    { name: 'promptLibrary.createYourOwnPrompt', value: 'createYourOwnPrompt', isSelected: false },
    { name: 'promptLibrary.promptIdeas', value: 'promptIdeas', isSelected: false },
  ];
  tabs:Tab[]=[]


  activePromptTab: Tab = { name: 'promptLibrary.publishedPrompts', value: 'publishedPrompts', isSelected: false };
  defaultPromptTab: Tab = { name: 'promptLibrary.publishedPrompts', value: 'publishedPrompts', isSelected: false };
  promptIdeasClicked: boolean = false;
  translateData$: Observable<any> | undefined;
  staticText:any;
  promptMenuList:any=[]
  promptKeyList:any=[];
  promptLibrarySettingsData:any = {};
  applicationSetting:any;
  constructor( private store: Store, private claraAiTranslatePipe: ClaraAiTranslatePipe,
    private breadcrumbService: BreadcrumbService, private promptLibraryService:PromptLibraryService, private promptCreateService: PromptCreateService
  ) {
    
  }
  ngOnInit(): void {

    this.promptConfig();
    this.fetchApplicationSettings();
  }

  fetchApplicationSettings() {
    this.promptCreateService.getApplicationSettings().subscribe(
      (response: any) => {
        this.promptLibrarySettingsData = response.promptLibrary;
        this.applicationSetting=response;
      },
      (error: any) => {
        // this.showLoadingSpinner = false;
      }
    );
  }

  transText(){
    this.translateData$ = this.store.select(selectTranslation);
    this.translateData$.subscribe((data) => {
      // this.staticText=data;
      this.staticText = this.claraAiTranslatePipe.transform('promptLibrary', data);
      this.tabs.forEach((tab:any) => {
        tab.name = this.translateText(tab.value, this.staticText);
      });
      this.activePromptTab.name=this.claraAiTranslatePipe.transform(this.activePromptTab.value, this.staticText);
      this.defaultPromptTab.name=this.claraAiTranslatePipe.transform(this.defaultPromptTab.value, this.staticText);
      this.breadcrumbService.getCurrent().forEach((breadcrumb:any) => {
        breadcrumb.label = this.claraAiTranslatePipe.transform(breadcrumb.label, this.staticText);
      });
    });
  }
  promptConfig(){
    this.promptLibraryService.getPromptConfig().subscribe(
      (response :any) => {
        // console.log(response)
        this.promptMenuList=response;
        this.promptMenuList.forEach((menu:any) => {
          if (menu.Properties.IsVisible) {
            this.promptKeyList.push(menu.Properties.Key);
          }
        });
        // console.log(this.promptKeyList);
        this.orginalTabs.forEach((element:any)=>{
          if(this.promptKeyList.includes(element.value)){
            this.tabs.push(element);
          }
        })
        this.tabs[0].isSelected=true;
        this.activePromptTab=this.tabs[0];
        this.transText();
        this.choosingBreadcrumbs(this.tabs[0].value)
      })
     
  }
  onPromptIdeasClick(): void {
    this.promptIdeasClicked = true;
    this.activePromptTab = new Tab();
    this.tabs.forEach(t => t.isSelected = false);
  }
  onTabSelected(tabChoosen: Tab): void {
    this.promptIdeasClicked = false;
    this.activePromptTab = tabChoosen;
    this.tabs.forEach(t => {
      if (t.value === tabChoosen.value) {
        t.isSelected = true;
        this.choosingBreadcrumbs(t.value)
      }
    });
  }
  onPublishPromptClose(event: boolean): void {
    this.close.emit(true);
  }

  closePrompt(event: boolean) {
    this.close.emit(true);
  }
  closeCustom() {
    this.tabs.forEach(t => { t.isSelected = false; });
    this.activePromptTab = { name: this.promptLibrary.myPrompts, value: 'myPrompts', isSelected: false };
    this.tabs.forEach(t => {
      if (t.value === 'myPrompts') {
        t.isSelected = true;
      }
    });
    this.choosingBreadcrumbs('myPrompts')
  }

  gotoDefault() {
    this.tabs.forEach(t => { t.isSelected = false; });
    this.activePromptTab = this.defaultPromptTab;
    this.tabs.forEach(t => {
      if (t.value === 'publishedPrompts') {
        t.isSelected = true;
      }
    });
  }

  promptreturn(data: AuditPrompt) {
    // console.log(data)
    this.promptClick.emit(data)
  }

  choosingBreadcrumbs(data:any){
    if(data == "publishedPrompts" ){
      this.breadcrumbService.append({label: this.translateText('publishedPrompts',this.staticText), value: 'publishedPrompts', isAction: false, level:2});
    }else if(data == "myPrompts" ){
      this.breadcrumbService.append({label:this.translateText('myPrompts',this.staticText), value: 'myPrompt', isAction: false, level:2});
    }else if(data == "createYourOwnPrompt" ){
      this.breadcrumbService.append({label: this.translateText('createYourOwnPrompt',this.staticText), value: 'createYourOwnPrompt', isAction: false, level:2});
    }else if(data == "promptIdeas" ){
      this.breadcrumbService.append({label: this.translateText('promptIdeas',this.staticText), value: 'promptIdeas', isAction: false, level:2});
    }
  }
  translateText(key: string, data: any): string {
    return this.claraAiTranslatePipe.transform(key, data);
  }

}
  function promptConfig() {
    throw new Error('Function not implemented.');
  }

