export const environment = {
  production: false,
  FooterLinkText: 'home.kpmg/governance.ASV3',
  FooterLink_URL: 'https://home.kpmg/xx/en/home/misc/governance.html',
  DisplayYear: '2024',
  clientID: "d9983767-8ed1-4741-bd48-af9d7f0b8c6c",
    authority: "https://login.microsoftonline.com/cf59843c-25a6-4e9e-a632-73d41e867a1f",
    redirectUri: "https://kpmgclara.aichat1.dev.kpmg.com",
    //APIServiceUrl: "https://kpmgclara.aichatapi1.dev.kpmg.com/IB1/api/v2/",
    APIServiceUrl: "https://kpmgclara.aichatapi1.dev.kpmg.com$APIURL$/api/v2/",
    protectedResourceMap: [
        [
            "https://graph.microsoft.com/v1.0/me",
            [
                "user.read"
            ]
        ],
        [
            "https://kpmgclara.aichat1.dev.kpmg.com/",
            [
                "https://kcw5.dev.kpmgdev.com/.default"
            ]
        ]
    ],
    apiScope: "https://kcw5.dev.kpmgdev.com/.default",
    SignalRHubEndpoint: "https://kpmgclara.aichatapi1.dev.kpmg.com/chathub/",
    BuildNumber:"$buildreleasenumber$",
    interactionType: "redirect"
};
