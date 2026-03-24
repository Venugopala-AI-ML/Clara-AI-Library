import { Component, OnInit, Input, OnDestroy } from '@angular/core';
import {ErrorlogService, Globals, LocalStorageKey, TranslatorService, MessageService, ThemesService, SessionStorageKey, HelperService, PostMessageVersions,
  PostMessageAction, aiChatTarget,ConfigSettingsModel
 } from '@kpmgclara-aichat-lib/aichatservices';
import { ActivatedRoute } from '@angular/router';
import { Subscription } from 'rxjs';
import {Store} from "@ngrx/store";
import {selectAllSettings} from '@kpmgclara-aichat-lib/aichatstore';
import { CommunicationHubService } from '@kpmgclara-aichat-lib/aichat-communication-hub';

@Component({
  selector: 'app-layout',
  templateUrl: './layout.component.html',
  styleUrls: ['./layout.component.css']
})
export class LayoutComponent implements OnInit {

  public themes: any;
  public supportedLanguage:any;
  loadingThemesCompleted: boolean = false;
  hideHeaderFooter: boolean = true;
  isThemeApplied: boolean = false;
  Applicationsettings: any = [];
  domainNotAllowed: boolean = false;
  contextFromConsumer: any[] = [];
  domainNotAllowedMsg: string = "";
  translateForMsg: any;
  settingsData!: ConfigSettingsModel;
  isIframe: boolean = false;
  aiintegrationidParam: string | null = null;
  emptyAiintegrationidParam: boolean = false;
  checkSettingsforHeaderFooter: boolean = true;
  checkSessionforHeaderFooter: boolean = true;
  constructor(  private translatorService:TranslatorService, private global:Globals,
     private messageService:MessageService,private route: ActivatedRoute
    ,private errorlogService:ErrorlogService, private themesService: ThemesService, private helperService: HelperService,
    private communicationHub: CommunicationHubService,
    private store: Store<{ settings: { entities: ConfigSettingsModel, loading: boolean, error: any } }>
  ) {

    }
   
  ngOnInit(): void {  
    this.hideHeaderFooter = true;
    this.isIframe = window !== window.parent && !window.opener;
    this.readQueryParams();
    this.store.select(selectAllSettings).subscribe((data) => {
      if(data && Object.keys(data).length > 0)
      {
        this.settingsData=data;
      }
     
    });
    if (this.isIframe) {
      if(this.checkSessionforHeaderFooter){
        if(sessionStorage.getItem("hideHeaderFooterFromConsumer")?.toLocaleLowerCase() != undefined){
          this.hideHeaderFooter = sessionStorage.getItem("hideHeaderFooterFromConsumer")?.toLocaleLowerCase() == 'true'? true: false;
          this.checkSettingsforHeaderFooter = false;
        }
      }
      if(this.checkSettingsforHeaderFooter){
        this.checktoHideHeaderandFooter();
      }
      window.addEventListener('message', (event) => {
        let version: string = event.data?.version;
        if(version?.toLocaleLowerCase() == PostMessageVersions.version2){
          console.log('returning v2');
          return;
        }
          console.log('2. Message From Consumer (Layout)): ', event.data);
          if (this.aiintegrationidParam != undefined && this.aiintegrationidParam != null && this.aiintegrationidParam != '') {
            if (this.settingsData?.mappingDomains == undefined) {
              this.messageService.ApplicationSettingContext.subscribe((response: any) => {
                this.acceptMessageOnValidation(event);
              });
            }
            else {
              this.acceptMessageOnValidation(event);
            }        
          }
          else {
            this.emptyAiintegrationidParam = true;
          }
      });
    }

     this.messageService.ApplicationSettingContext.subscribe((response: any) => {
      this.supportedLanguage=  this.settingsData.supportedLanguage;
      this.helperService.GetApplicationTranslatedLanguage();
      this.getApplicationThemes();
     });

     this.global.Theme.subscribe((theme: any) => {
      this.isThemeApplied = true;
      this.global.SetSettings(theme.id, LocalStorageKey.CurrentThemeId);
      this.global.updateCSSVariables(theme.Properties?.Variables);
     });
          
     this.processHubMessage();   
  }
  readQueryParams(){
    this.route.queryParamMap.subscribe(params => {
      if(params.get('aiintegrationid') != undefined && params.get('aiintegrationid') != null && params.get('aiintegrationid')?.trim() != ''){
        this.aiintegrationidParam = params.get('aiintegrationid');
        console.log('aiintegrationid from URL: ', this.aiintegrationidParam);
      }
      if(params.get('headless') != undefined && params.get('headless') != null && params.get('headless')?.trim() != ''){
        this.hideHeaderFooter = params.get('headless')?.toLocaleLowerCase() == 'true'? true: false;
        this.checkSettingsforHeaderFooter = false;
        this.checkSessionforHeaderFooter = false;
      }
      else if(!this.isIframe){
        this.hideHeaderFooter = false;
      }
    });
  }

  checktoHideHeaderandFooter(){
    if(this.settingsData?.HideHeaderAndFooter == undefined) {
      this.messageService.ApplicationSettingContext.subscribe((response: any) => {
        if(this.checkSettingsforHeaderFooter){
          this.hideHeaderFooter = response.HideHeaderAndFooter;
        }
      });
    }
    else{
      this.hideHeaderFooter = this.settingsData.HideHeaderAndFooter;
    }
  }
  acceptMessageOnValidation(event: any) {
    if(event.source == window.parent){
      this.domainNotAllowed = true;
      let allowedDomains = this.settingsData.mappingDomains;
      if (allowedDomains !== undefined && allowedDomains !== null && allowedDomains.length > 0) {
        if (allowedDomains?.includes(event?.origin)) {
          this.domainNotAllowed = false;
          if (event?.data.type === 'SSO_HINT') {
            if (event?.data?.message?.aiintegrationid)
              sessionStorage.setItem('aiintegrationid', event?.data?.message?.aiintegrationid);
            if (event?.data?.message?.themeId != null && event?.data?.message?.themeId != "")
              this.global.SetSettings(event?.data?.message?.themeId, LocalStorageKey.CurrentThemeId);

            if(event?.data?.message?.context != undefined && event?.data?.message?.context?.length > 0){
              this.contextFromConsumer = event?.data?.message?.context;
              sessionStorage.setItem("contextFromConsumer", JSON.stringify(this.contextFromConsumer));
              this.messageService.ConsumerBroadCast("CONTEXT_UPDATED");
            }
            sessionStorage.setItem("contextFromConsumer", JSON.stringify(this.contextFromConsumer));
            this.messageService.ConsumerBroadCast(true);
            if (event?.data?.message?.themeId != undefined && event?.data?.message?.themeId != null && event?.data?.message?.themeId != ""){
              this.global.SetSettings(event?.data?.message?.themeId, LocalStorageKey.CurrentThemeId);
              this.updateNewThemeVariables();
            } 
          }
          if (event?.data?.type === 'THEME_SANDBOX') {
            this.global.Theme.next(event?.data?.message?.theme);
          }
          if (this.checkSessionforHeaderFooter) {
            if (event?.data?.message?.hideHeaderFooter != undefined && event?.data?.message?.hideHeaderFooter != null) {
              this.hideHeaderFooter = event?.data?.message?.hideHeaderFooter;
            }
          }
          if(event?.data?.type === 'DYNAMIC_CONTEXT') {
            this.contextFromConsumer = event?.data?.data;
            sessionStorage.setItem("contextFromConsumer", JSON.stringify(this.contextFromConsumer));
            this.messageService.ConsumerBroadCast("CONTEXT_UPDATED");
          }
          if(event?.data?.type === 'CHAT') {
            if(event?.data?.action === 'SUMMARIZE') {
              this.messageService.ConsumerBroadCast(event?.data);
            }
          }
        }
        else {
          this.showWarning();
        }
      }
      else {
        this.showWarning();
      }
    }
  }

  processHubMessage(){
    this.communicationHub.communicationSubject$.subscribe({
      next: (msg: any) => {        
        if(msg?.target == aiChatTarget.themeSandbox){
          console.log('theme msg reveived', msg);
          if(msg?.data?.action === PostMessageAction.update) {            
            const themeId = msg?.data?.data?.find((x: any) => x.key === "theme").value;
            this.global.SetSettings(themeId, LocalStorageKey.CurrentThemeId);
            this.updateNewThemeVariables();            
          }
        }
      }
    });
  }

  updateNewThemeVariables(){
    let currentThemeId = this.global.GetSettings(LocalStorageKey.CurrentThemeId);
    let applicationThemes = this.global.GetSessionStorage(SessionStorageKey.Themes);
    if(applicationThemes !== undefined && currentThemeId){
      let selectedTheme = JSON.parse(applicationThemes).filter((x:any) => x.Id === currentThemeId);
      if(selectedTheme.length > 0)this.global.updateCSSVariables(selectedTheme[0].Properties?.Variables);
    }
  }

  showWarning() {
    let lan = 'en-US';
    this.translateForMsg = JSON.parse(this.global.GetSettings(LocalStorageKey.Translate));
    if(this.translateForMsg == undefined)
    {
      this.translatorService.GetTranslatedLanguage(lan).subscribe((response: any) => {
        this.translateForMsg = response;
        this.domainNotAllowedMsg = this.translateForMsg.exceptionMessages.OriginNotAllowed;
        this.domainNotAllowed = true;
      });
    }
    else {
      this.domainNotAllowedMsg = this.translateForMsg.exceptionMessages.OriginNotAllowed;
      this.domainNotAllowed = true;
    }
  }

  getApplicationThemes(){
    this.loadingThemesCompleted = false;
    this.themesService.GetApplicationThemes().subscribe((response: any) => {
      
      if(!this.isThemeApplied){
        this.themes = response;
        this.global.SetSessionStorage(JSON.stringify(this.themes), SessionStorageKey.Themes);
        this.loadingThemesCompleted = true;       
        let selectedThemeId = this.global.GetSettings(LocalStorageKey.CurrentThemeId)??'';
        if(selectedThemeId == "") {
          selectedThemeId = response?.filter((x:any) => x.IsDefault == true)[0]?.Id;
          if(selectedThemeId == ""  || selectedThemeId == undefined)
            selectedThemeId = response[0]?.Id;
          this.global.SetSettings(selectedThemeId, LocalStorageKey.CurrentThemeId);
        }
        let selectedTheme = response?.filter((x:any) => x.Id === selectedThemeId);
        if(selectedTheme.length > 0) this.global.updateCSSVariables(selectedTheme[0].Properties?.Variables);
        else this.global.updateCSSVariables(response[0].Properties?.Variables);
      }
      else {
        this.loadingThemesCompleted = true;
      }
      
    },error=> {    
      this.loadingThemesCompleted = true;   
      this.errorlogService.LogServerError(error);
    });
  }

  public GetThemeDetailsById() {
    let ids: any = '';
    if(this.global.themeIds!=null) ids = this.global.themeIds
    
    this.themesService.GetThemeDetailsById(ids).subscribe({
      next: (response: any) => {
        this.themes = response;
        //this.global.SetSettings(JSON.stringify(this.themes), LocalStorageKey.Themes);    
      },
      error: (error) => {       
        this.errorlogService.LogServerError(error);
      }
    });
  }

//   public GetTranslatedLanguage() {
//     let lan:any ='';
//   if(this.global.Language!=null)
//    {
//       lan = this.global.Language
//    }
//     else {
//       let defaultLanguage = this.env.GetConfigurationSettings("defaultLanguage") != null?this.env.GetConfigurationSettings("defaultLanguage"):'en-US';
//       lan = this.supportedLanguage.indexOf(navigator.language) == -1 ? defaultLanguage : navigator.language;
//     }
//     if(lan != null && lan != ''){
//       this.translatorService.GetTranslatedLanguage(lan).subscribe((response: any) => {
//         this.Translate = response;
//         this.global.SetSettings(JSON.stringify(this.Translate), LocalStorageKey.Translate);    
//       },error=> {       
//         this.errorlogService.LogServerError(error);
//       });
//     }
// }

}
