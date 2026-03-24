import { Component, Inject, OnInit, Renderer2 } from '@angular/core';
import { MsalService, MsalBroadcastService, MSAL_GUARD_CONFIG, MsalGuardConfiguration } from '@azure/msal-angular';
import {  BrowserAuthError, EventType, InteractionRequiredAuthError, InteractionStatus} from '@azure/msal-browser';
import { of, Subject } from 'rxjs';
import { catchError, filter, takeUntil } from 'rxjs/operators';
import { ActivatedRoute, Router } from '@angular/router';
import { ConfigService, ApplicationSettingsService, Globals, LocalStorageKey, SessionStorageKey, PostMessageVersions, MessageService, aiChatTarget, PostMessageAction } from '@kpmgclara-aichat-lib/aichatservices';
import { CommunicationHubService } from '@kpmgclara-aichat-lib/aichat-communication-hub';

@Component({
  selector: 'app-root',
  templateUrl: './app.component.html',
  styleUrls: ['./app.component.css']

})
export class AppComponent {
  authenticationMode: any = 'redirection';
  title = 'Audit Insights';
  exampleTextField: any;
  isIframe = false;
  loggedIn = false;
  isApllicationSettingsLoaded = false;
  private readonly _destroying$ = new Subject<void>();
  themeIds: any = [];
  hideHeaderFooter: boolean = false;
  showAuthInput: boolean = false;
  isAuthLoading: boolean = false;
  isError: boolean = false;
  constructor(
    private authService: MsalService,
    private msalBroadcastService: MsalBroadcastService, private render2: Renderer2,
    private global: Globals, private activatedRoute: ActivatedRoute,
    private configService: ConfigService,
    private messageService:MessageService,
    private communicationHub: CommunicationHubService
  ) {


  }

  async ngOnInit() {
    //window.addEventListener('message',(event)=>{ this.communicationHub.postMessageListener(event)}); // Under development: Uncomment and enable communication hub.

    await this.authService.instance.initialize();
    this.processHubMessage();
    this.readQueryParams();
    this.isIframe = window !== window.parent && !window.opener;
    
    this.global.SetSettings(false, LocalStorageKey.maintenance);

    console.log(`This Data ${this.activatedRoute.snapshot.params['aiintegrationid']}`);

    this.setLoginDisplay();
  

    await this.authService.instance.handleRedirectPromise()
      .then(res => {
        if(res){
          this.setTokenExpiry(res);
        }
        this.checkTokenExpiry();
      })
      .catch(err => {
        console.error(err);
      });

    this.setLoginDisplay();
    if (!this.loggedIn) {
      //Query string is needed retain after authentication completed, User Story 2048595: [Technical]Support Query String URL after re-direct from AAD
      this.activatedRoute.queryParams.subscribe(params => {
        const loginURLQueryParams = new URLSearchParams(params);
        let queryParamsFromSession = sessionStorage.getItem("ConsumerQueryParams");
        if (queryParamsFromSession == '' || queryParamsFromSession == 'undefined' || queryParamsFromSession == null) {
          sessionStorage.setItem("ConsumerQueryParams", loginURLQueryParams.toString());
        }
      });

      this.processAuthenticationMode();
    }

    await this.authService.instance.addEventCallback((event: any) => {
      if (event.eventType === EventType.LOGIN_SUCCESS && event.payload.account) {
        const account = event.payload.account;
        this.authService.instance.setActiveAccount(account);
        if (this.loggedIn) {
          const userinfo = this.authService.instance.getAllAccounts();
          if (userinfo !== null) {
            console.log("addEventCallback");
          }
        }
      }
    });

    this.msalBroadcastService.inProgress$
      .pipe(
        filter((status: InteractionStatus) => status === InteractionStatus.None),
        takeUntil(this._destroying$)
      )
      .subscribe(async () => {
        this.setLoginDisplay();
        if (this.loggedIn) {
          const userinfo = this.authService.instance.getAllAccounts();
          if (userinfo !== null) {
          }
        }
        this.setLoginDisplay();
        this.checkAndSetActiveAccount();
      })

    this.render2.listen('window', 'click', (e: any) => {
      if (e.target.id !== "notifyPopup") {
      }
    })

  }
  
  async checkTokenExpiry() {
    let expiresOn =  this.global.GetSettings('TokenExpiry');
    if (expiresOn && typeof expiresOn === 'string') {
      expiresOn = new Date(expiresOn);
  }
    if (expiresOn instanceof Date && !isNaN(expiresOn.getTime())) {
        const currentTime = new Date();
        const timeToExpire = expiresOn.getTime() - currentTime.getTime();
        const timeBeforeExpiry = 5 * 60 * 1000; // 5 minutes in milliseconds
        if (timeToExpire > timeBeforeExpiry) {
            setTimeout(() => {
                this.refreshToken(); 
            }, timeToExpire - timeBeforeExpiry); 
        } else {
            this.refreshToken(); 
        }
    }
}

  async refreshToken() {
    try {
      const activeAccount = this.authService.instance.getActiveAccount();
      if (!activeAccount) {
        console.error('No active account found.');
        return;
      }
      
      let ApiScope =this.configService.GetConfigurationSettings('apiScope'); 
      let tokenConfig = { account: activeAccount, scopes: [`${ApiScope}`] }
      this.authService.instance.acquireTokenSilent(tokenConfig).then(tokenResponse=>{
        this.setTokenExpiry(tokenResponse);
        this.checkTokenExpiry();
      });
      console.log('Token successfully refreshed.');

    } catch (error) {
      if (error instanceof InteractionRequiredAuthError) {
        console.error('Interaction required:', error);
      } else {
        console.error('Error acquiring token silently:', error);
      }
    }
  }
  
  setTokenExpiry(res: any){
    this.global.SetSettings(res.expiresOn,'TokenExpiry');
  }

  processHubMessage(){
    this.communicationHub.communicationSubject$.subscribe({
      next: (msg: any) => {        
        if(msg?.target == aiChatTarget.ssoHint){
          console.log('ssoHint msg reveived', msg);
          if(msg?.data?.action === PostMessageAction.activeAccount) {
            const userId = msg?.data?.data?.find((x: any) => x.key === "userAccountName").value;
            this.authenticateWithUserId(userId);
          }
        }
      }
    });
  }

  readQueryParams(){
    this.activatedRoute.queryParamMap.subscribe(params => {
      if(this.isIframe) {
        if(params.get('aiintegrationid') == undefined || params.get('aiintegrationid') == null || params.get('aiintegrationid')?.trim() == ''){
          this.isError = true;
        }
        console.log('aiintegrationid ', params.get('aiintegrationid'));
      }
      
      if(params.get('authmode') != undefined && params.get('authmode') != null && params.get('authmode')?.trim() != ''){
        this.authenticationMode = params.get('authmode');
      }
      console.log('authmode ', this.authenticationMode);
    });
  }

  processAuthenticationMode(){
    switch(this.authenticationMode){
      case 'silent': this.silentLogin();
      break;
      case 'popup': this.showLoginPopup();
      break;
      default: this.showLoginRedirection();
      break;
    }
  }

  async showLoginRedirection(){
    
    await this.authService.loginRedirect();
  }

  silentLogin(){
    if(this.authService.instance.getActiveAccount() == null) this.showAuthInput = true;
    this.postMessageListener();
    this.ssoSilent('');
  }

  showLoginPopup(){
    try{
      this.authService.loginPopup().subscribe({
        next: res => {
          this.authService.instance.setActiveAccount(res.account);
        },
        error(err) {
          console.log('loginPopup error', err);

        }
      });
    }
    catch(ex){
      console.log('loginPopup exception: ', ex);
    }
  }

  showLoginPopup2(){
    let _this = this;
    if(this.isIframe) 
    {
      _this.showAuthInput = true;
      this.postMessageListener();
    }
    else {
      try{
        this.authService.loginPopup().subscribe({
          next: res => {
            console.log('loginPopup success');
            this.authService.instance.setActiveAccount(res.account);
          },
          error(err) {
            console.log('loginPopup error');
            _this.showAuthInput = true;

          }
      });
      }
      catch(ex){
        console.log('loginPopup exception');
        _this.showAuthInput = true;

      }
    }
  }

  postMessageListener() {
    window.addEventListener('message', (event) => {
      let version: string = event.data?.version;
      if(version?.toLocaleLowerCase() == PostMessageVersions.version2){
        console.log('returning v2');
        return;
      }
      console.log('1. Message From Consumer (App): ', event.data);
      if (this.authService.instance.getAllAccounts().length < 1) {
        if (event?.data.type === 'SSO_HINT' && event?.data?.message?.userAccountName != undefined) {
          this.authenticateWithUserId(event?.data?.message?.userAccountName);
        }
      }
      this.readpostmessageData(event);
    });
  }

  readpostmessageData(event: any){
    //sessionStorage.setItem("hideHeaderFooterFromConsumer", JSON.stringify((!event?.data?.message?.hideHeaderFooter)?'':event?.data?.message?.hideHeaderFooter));
    if(event?.data?.message?.hideHeaderFooter != null && event?.data?.message?.hideHeaderFooter != "" && event?.data?.message?.hideHeaderFooter != undefined) 
      sessionStorage.setItem("hideHeaderFooterFromConsumer", JSON.stringify(event?.data?.message?.hideHeaderFooter)); 
    if(event?.data?.message?.context != undefined && event?.data?.message?.context?.length > 0){
      sessionStorage.setItem("contextFromConsumer", JSON.stringify(event?.data?.message?.context));
      this.messageService.ConsumerBroadCast("CONTEXT_UPDATED");
    }    
    if (event?.data?.message?.themeId != null && event?.data?.message?.themeId != "") this.global.SetSettings(event?.data?.message?.themeId, LocalStorageKey.CurrentThemeId);
  }

  authenticateWithUserId(userid: any){
    this.showAuthInput = false;
    this.ssoSilent(userid);
  }

  ssoSilent(uid: string) {
    this.showAuthInput = false;
    this.isAuthLoading = true;
    this.authService.ssoSilent({ loginHint: uid }).subscribe({
      next: (result) => {
        if(result){
          this.setTokenExpiry(result);
        }
        this.checkTokenExpiry();
        this.isAuthLoading = false;
        this.authService.instance.setActiveAccount(result.account);
      },
      error: (error) => {
        this.isAuthLoading = false;
        if(this.authService.instance.getActiveAccount() == null){
          this.showAuthInput = true;
          console.error(error);
        }
      }
    });
  }

  setLoginDisplay() {
    this.loggedIn = this.authService.instance.getAllAccounts().length > 0;

  }


  checkAndSetActiveAccount() {
    let activeAccount = this.authService.instance.getActiveAccount();
    if (!activeAccount && this.authService.instance.getAllAccounts().length > 0) {
      let accounts = this.authService.instance.getAllAccounts();
      this.authService.instance.setActiveAccount(accounts[0]);
    }
  }

  ngOnDestroy(): void {
    this._destroying$.next(undefined);
    this._destroying$.complete();
    //window.removeEventListener('message', this.communicationHub.postMessageListener.bind(this));
  }
}




