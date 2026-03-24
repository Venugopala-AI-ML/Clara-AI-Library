// This file can be replaced during build by using the `fileReplacements` array.
// `ng build --prod` replaces `environment.ts` with `environment.prod.ts`.
// The list of file replacements can be found in `angular.json`.

export const environment = {
  production: false,
  FooterLinkText: 'home.kpmg/governance.',
  FooterLink_URL: 'https://home.kpmg/xx/en/home/misc/governance.html',
  DisplayYear: '2023',
  clientID: "1aff9dab-7dac-4ea5-8d54-8d404062a345",
  authority: "https://login.microsoftonline.com/deff24bb-2089-4400-8c8e-f71e680378b2",
  redirectUri: "https://kpmgclara.aichat3.stg.amr.kpmg.com",
  APIServiceUrl: "https://kpmgclara.aichatapi3.stg.amr.kpmg.com/api/v2/",
  protectedResourceMap: [
    ["https://graph.microsoft.com/v1.0/me", ["user.read"]],
    ["https://kpmgclara.aichatapi3.stg.amr.kpmg.com/", ["api://go-kpmgclaraaichat-amrstg3/api-scope"]]
  ],
  apiScope:"api://go-kpmgclaraaichat-amrstg3/api-scope",
  SignalRHubEndpoint:"https://kpmgclara.aichatapi3.stg.amr.kpmg.com/chathub/",
  BuildNumber:"$buildreleasenumber$",
  interactionType: "redirect"
};

