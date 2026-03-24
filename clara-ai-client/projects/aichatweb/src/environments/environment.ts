// This file can be replaced during build by using the `fileReplacements` array.
// `ng build --prod` replaces `environment.ts` with `environment.prod.ts`.
// The list of file replacements can be found in `angular.json`.

export const environment = {
  production: false,
  FooterLinkText: 'home.kpmg/governance.',
  FooterLink_URL: 'https://home.kpmg/xx/en/home/misc/governance.html',
  DisplayYear: '2023',
  clientID: "d9983767-8ed1-4741-bd48-af9d7f0b8c6c",
  authority: "https://login.microsoftonline.com/cf59843c-25a6-4e9e-a632-73d41e867a1f",
  redirectUri: "http://localhost:4200/",
  APIServiceUrl:"https://kpmgclara.aichatapidev.dev.kpmg.com/api/v2/",
  protectedResourceMap: [
      ["https://graph.microsoft.com/v1.0/me", ["user.read"]],
      ["https://kpmgclara.aichatapidev.dev.kpmg.com/", ["https://kcw5.dev.kpmgdev.com/.default"]]
  ],
  apiScope:"https://kcw5.dev.kpmgdev.com/.default",
  SignalRHubEndpoint:"https://kpmgclara.aichatapidev.dev.kpmg.com/chathub/",
  interactionType: "redirect"
};

