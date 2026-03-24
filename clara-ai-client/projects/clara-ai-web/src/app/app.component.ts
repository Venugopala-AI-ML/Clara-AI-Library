import { Component } from '@angular/core';
import { MsalService } from '@azure/msal-angular';
import { AichatAuthService, AuthConfigurationModel, Globals } from '@kpmgclara-aichat-lib/aichatservices';
import { environment } from '../environments/environment';
// import { VoiceRecognitionService } from '../../../feature-library/src/public-api';

@Component({
  selector: 'app-root',
  standalone: false,
  templateUrl: './app.component.html',
  styleUrl: './app.component.css'
})
export class AppComponent {
  title = 'clara-ai-web';

  isLoggedIn: boolean = false;
  isAuthorized:boolean = false;
  aiintegrationid:any = environment.clientID;
  context:any = {};

  transcribedText = '';
  language = '';

  public auth:AuthConfigurationModel = new AuthConfigurationModel();
  isContextApplied: boolean = false;
  constructor(
    private msalService: MsalService,
    private authService: AichatAuthService, private global:Globals,
  ) {}

 async ngOnInit(): Promise<void> {
    this.setDefaultContext();
    await this.msalService.instance.initialize();
    await this.handleRedirectCallback();
    this.checkAccount();
    setTimeout(() => {
      this.GetApplicationAuthorization()
    }, 5000);

    // this.voiceRecognitionService.speechInput().subscribe((text) => {
    //   this.transcribedText = text;
    // })
  
    // this.voiceRecognitionService.languageIdentifier().subscribe((lang) => {
    //   this.language = lang;
    // })
    // // Initialize the service with the default language
    // this.voiceRecognitionService.init();


  }

  // startListening(): void {
  //   this.voiceRecognitionService.start();
  // }

  // stopListening(): void {
  //   this.voiceRecognitionService.stop();
  // }

  // pauseListening(): void {
  //   this.voiceRecognitionService.pause();
  // }

  setDefaultContext(){
    this.context = [];
        // const languageTag = navigator.language;
        // this.global.Country = languageTag.split('-')[1];
        // this.context.push({ Language : this.global.Language});
        this.context.push({ "key": "Country", "value" : "US"});
        this.context.push({ "key": "SCREEN.TYPE", "value" : 'Standalone'});
        this.isContextApplied = true;
  }

  public GetApplicationAuthorization()
  {
    this.global.hostApi = environment.APIServiceUrl;
    this.auth.clientId= environment.clientID;
    this.auth.authority = environment.authority;
    this.auth.RedirectUri = environment.redirectUri;
    this.auth.ApiScope = environment.apiScope;
    sessionStorage.setItem('aiintegrationid', environment.clientID);
   
    this.authService.SetConfiguration(this.auth);
    this.authService.Authenticatelogin().subscribe(() => {
      this.isAuthorized =true;
    }, error => {
      console.error('Error signing in:', error);
    });
  }

  // Handle the redirect callback after login
  handleRedirectCallback() {
    this.msalService.instance.handleRedirectPromise().then((response) => {
      if (response) {
        // If successful, you can set the account and navigate
        this.msalService.instance.setActiveAccount(response.account);
        this.isLoggedIn = true;
      }
    }).catch((error) => {
      console.error("Redirect Error: ", error);
    });
  }

  // Check if the user is authenticated
  checkAccount() {
    const account = this.msalService.instance.getAllAccounts()[0];
    if (!account) {
      this.login();
    } else {
      this.msalService.instance.setActiveAccount(account);
      this.isLoggedIn = true;
    }
  }

  // Trigger login redirect if user is not authenticated
  async login() {
   await this.msalService.loginRedirect({
      scopes: ['user.read'],
    }).subscribe(error => {
      console.error("Login error: ", error);
    });
  }

}