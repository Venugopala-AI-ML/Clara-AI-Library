import {
  Component,
  OnDestroy,
  OnInit
} from '@angular/core';
import { Router, RouterStateSnapshot } from '@angular/router';
import { MsalService } from '@azure/msal-angular';
import { AichatAuthService, ApplicationSettingsService, AuthConfigurationModel, ConfigService, Globals, LocalStorageKey, MessageService,ThemesService, SessionStorageKey, ErrorlogService, HelperService, PostMessageAction, aiChatTarget ,ConfigSettingsModel} from '@kpmgclara-aichat-lib/aichatservices';
import { forEach } from 'lodash';
import { Subject, Subscription,Observable } from 'rxjs';
import {Store} from "@ngrx/store";
import {loadSettings, loadSettingsSuccess, loadSettingsFailure,selectAllSettings} from '@kpmgclara-aichat-lib/aichatstore';
import { CommunicationHubService } from '@kpmgclara-aichat-lib/aichat-communication-hub';

@Component({
  selector: 'app-chat',
  templateUrl: './chat.component.html',
  styleUrls: ['./chat.component.css'],
})
export class ChatComponent implements OnInit, OnDestroy {
  IsSDKAuthorized:boolean =false;
  IsStanalone: any;
  aiintegrationid:any;  
  context: any[] = []; 
  HideHeaderFooter: boolean=false;
  public auth:AuthConfigurationModel = new AuthConfigurationModel(); 
  messagefromAC: string = '';
  messagetoAC: string = '';
  loadingThemesCompleted: boolean = false;  
  public themes: any;
  isThemeApplied: boolean = false;
  isContextApplied: boolean = false;
  isIframe: boolean = false;
  private subscriptions: Subscription = new Subscription();
  Translate:any;
  settingsData!:ConfigSettingsModel;
  constructor( private router: Router,private global: Globals, private configService:ConfigService,
     private messageService: MessageService,   private applicationSettingsService: ApplicationSettingsService, private authService: AichatAuthService,
      private msalService: MsalService, private themesService: ThemesService, private errorlogService: ErrorlogService, private helperService: HelperService,
      private communicationHub: CommunicationHubService ,  private store: Store<{ settings: { entities: ConfigSettingsModel, loading: boolean, error: any } }>) {
    const snapshot: RouterStateSnapshot = router.routerState.snapshot;
   
    
    if(snapshot.root.queryParams['aiintegrationid'] != 'undefined'
    && snapshot.root.queryParams['aiintegrationid'] !=null 
    && snapshot.root.queryParams['aiintegrationid'] !='')
    {
      this.global.aiintegrationid = snapshot.root.queryParams['aiintegrationid'];
      sessionStorage.setItem('aiintegrationid',  this.global.aiintegrationid); 
      //this.aiintegrationid =sessionStorage.getItem('aiintegrationid');

     // this.GetApplicationSettings();
     
    }
    this.HideHeaderFooter = snapshot.root.queryParams['headless'] == undefined?'false':snapshot.root.queryParams['headless'].toLocaleLowerCase();
    this.global.HeaderFooter.next(this.HideHeaderFooter);
     
    this.IsStanalone =
      snapshot.root.queryParams['standalone'] == undefined
        ? ''
        : snapshot.root.queryParams['standalone'].toLocaleLowerCase();
   
  }
  
  ngOnInit(): void {
    this.isIframe = window !== window.parent && !window.opener;

    this.subscriptions.add(this.helperService.translateSubject.subscribe(
      (data) => {
        this.Translate = data;
      }
    ));
    
    if(!this.isIframe){
      this.setDefaultContext();
      this.setContext();

      this.subscriptions.add(
        this.messageService.LanguageContext.subscribe((response: any) => {
          this.setDefaultContext();
          this.setContext();
        })
      );     
    }
    this.subscriptions.add(
      this.messageService.ConsumerMessageContext.subscribe((response: any) => {
        if(response == "CONTEXT_UPDATED") this.setContext();
      })
    );
    this.GetApplicationAuthorization();
    // this.getApplicationThemes();
    this.global.Theme.subscribe((theme: any) => {
      this.isThemeApplied = true; 
      this.global.updateCSSVariables(theme.Properties?.Variables);
    });
    this.processHubMessage();
  }

  processHubMessage() {
    this.communicationHub.communicationSubject$.subscribe({
      next: (msg: any) => {        
        if(msg?.target == aiChatTarget.dynamicContext){
          console.log('context msg reveived', msg);
          if(msg?.data?.action === PostMessageAction.update) {
            sessionStorage.setItem("contextFromConsumer", JSON.stringify(msg?.data?.data));
            this.setContext();
          }
        }
      }
    });
  }

  setContext() {
    let previouseContext = JSON.stringify(this.context);
    let contextFromConsumer = sessionStorage.getItem("contextFromConsumer");
    if (contextFromConsumer) {
      let contextArray = JSON.parse(contextFromConsumer);
      contextArray.forEach((item: any) => {
        const existingItem = this.context.find(ctx => ctx.key === item.key);
        if (existingItem) {
          existingItem.value = item.value;
        } else {
          this.context.push({ key: item.key, value: item.value });
        }
      });
      sessionStorage.setItem('Context', JSON.stringify(this.context));
      if(!this.deepCompare(JSON.parse(previouseContext), this.context))
      {
        this.messageService.ApplyContextUpdated(true);
      }
    }
    this.isContextApplied = true;
  }  
setDefaultContext(){
  this.context = [];
      const languageTag = navigator.language;
      this.global.Country = languageTag.split('-')[1];
      this.context.push({ Language : this.global.Language});
      this.context.push({ "key": "Country", "value" : this.global.Country});
      this.context.push({ "key": "SCREEN.TYPE", "value" : 'Standalone'});
}

deepCompare(obj1: any, obj2: any): boolean {
  if (obj1 === obj2) return true;
  if (typeof obj1 !== 'object' || typeof obj2 !== 'object' || obj1 == null || obj2 == null) {
    return false;
  }

  const keys1 = Object.keys(obj1);
  const keys2 = Object.keys(obj2);

  if (keys1.length !== keys2.length) return false;

  for (const key of keys1) {
    if (!keys2.includes(key)) return false;

    if (!this.deepCompare(obj1[key], obj2[key])) return false;
  }

  return true;
}

  GetApplicationSettings(){
    this.store.dispatch(loadSettings());
    this.store.select(selectAllSettings).subscribe((data) => {
      if(data && Object.keys(data).length > 0)
      {
        this.settingsData=data;
        this.configService.SetApplicationSettings(this.settingsData);
           let Applicationsettings = this.configService.GetConfigurationSettings();
           var contextKeys=this.settingsData.ContextKeys;
           this.messageService.ApplicationSettingContext.next(Applicationsettings);  

           if(this.isIframe && !this.isContextApplied && this.settingsData.DisableMandatoryContext != undefined){
              if(this.settingsData.DisableMandatoryContext == true) this.setDefaultContext();
              this.isContextApplied = this.settingsData.DisableMandatoryContext;
           }  

      }
      
    });
    

  }
  public GetApplicationAuthorization()
  {
    // Assign the Auth Configuration. 
    this.global.hostApi =  this.configService.GetConfigurationSettings("APIServiceUrl") //  "http://localhost:50225/api/";
    this.auth.clientId= this.configService.GetConfigurationSettings('clientID'); //  "d9983767-8ed1-4741-bd48-af9d7f0b8c6c";
    this.auth.authority =this.configService.GetConfigurationSettings('authority');//   "https://login.microsoftonline.com/cf59843c-25a6-4e9e-a632-73d41e867a1f";
    this.auth.RedirectUri =this.configService.GetConfigurationSettings('redirectUri');//  "http://localhost:4200";
    this.auth.ApiScope =this.configService.GetConfigurationSettings('apiScope'); //  "https://kcw5.dev.kpmgdev.com/.default";   
   
    this.authService.SetConfiguration(this.auth);
    this.authService.Authenticatelogin().subscribe(() => {
      console.log("Auth Success full ?");
      this.IsSDKAuthorized =true;
      this.GetApplicationSettings();
    }, error => {
      console.error('Error signing in:', error);
    });

  }

 
  ngOnDestroy(): void {
    this.subscriptions.unsubscribe();
  }

}
