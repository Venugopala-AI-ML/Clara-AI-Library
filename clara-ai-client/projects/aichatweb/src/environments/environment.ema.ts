// This file can be replaced during build by using the `fileReplacements` array.
// `ng build --prod` replaces `environment.ts` with `environment.prod.ts`.
// The list of file replacements can be found in `angular.json`.

export const environment = {
  production: true,
  FooterLinkText: 'home.kpmg/governance.',
  FooterLink_URL: 'https://home.kpmg/xx/en/home/misc/governance.html',
  DisplayYear: '2023',
  clientID: "a7a1480e-2769-4d87-868c-859884bfeab9",
  authority: "https://login.microsoftonline.com/deff24bb-2089-4400-8c8e-f71e680378b2",
  redirectUri: "https://kpmgclara.aichat.ema.kpmg.com",
  APIServiceUrl: "https://kpmgclara.aichatapi.ema.kpmg.com/api/v2/",
  protectedResourceMap: [
    ["https://graph.microsoft.com/v1.0/me", ["user.read"]],
    ["https://kpmgclara.aichatapi.ema.kpmg.com/", ["api://go-kpmgclaraaichat-amrprd/api-scope"]]
  ],
  apiScope:"api://go-kpmgclaraaichat-amrprd/api-scope",
  SignalRHubEndpoint:"https://kpmgclara.aichatapi.ema.kpmg.com/chathub/",
  BuildNumber:"$buildreleasenumber$",
  interactionType: "redirect"
};

