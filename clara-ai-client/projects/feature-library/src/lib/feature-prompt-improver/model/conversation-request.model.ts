export class ConversationRequest {
    history: History[] | undefined;
      approach: string | undefined;
      overrides: {
        promptTemplate: ""
      } | undefined;
      promptPersonaId: string | undefined; // From the UtilityAgent of Settings.
      dataSourceId: string | undefined; // Pretrained Datasource ID
      datasourceProvider: string | undefined; 
      DatasourceFilters: [] | undefined;
      chatSessionId: string | undefined; // New Session ID created for this API from previous call
      Context: [
        {
          key: "Country",
          value: "US"
        },
        {
          key: "SCREEN.TYPE",
          value: "Standalone"
        }
      ] | undefined;
      EnableStreaming: boolean | undefined; // From the Settings
      connectionId: string | null;
      agentId: string | undefined;
      ChatId: string | undefined; // new <guid> id
      PromptLibraryIdentifierId: "" | undefined;
      PromptLibraryId: ""|undefined;
      LanguageUsed: "en-US" | undefined;
      ChatSessionContext: [] | undefined;
      ChatHistoryId: string | undefined; // new <guid> id (same as ChatId field)
      EnableAddChatHistoryOnServer: true | undefined;
      IsFileUploaded: string | undefined;
      ConversationStyle: "balanced" | undefined;
      ModelSelector: null |undefined;
      constructor() {
        this.history = []; 
        this.approach = "rrr";
        this.overrides = {
          promptTemplate: ""
        };
        this.promptPersonaId = "";
        this.dataSourceId = "";
        this.datasourceProvider = "";
        this.DatasourceFilters = [];
        this.chatSessionId = ""; // Replace with actual session ID
        this.Context = [
          {
            key: "Country",
            value: "US"
          },
          {
            key: "SCREEN.TYPE",
            value: "Standalone"
          }
        ];
        this.connectionId = "";
        this.agentId = "";
        this.ChatId = ""; // Replace with actual GUID
        this.PromptLibraryIdentifierId = "";
        this.PromptLibraryId = "";
        this.LanguageUsed = "en-US";
        this.ChatSessionContext = [];
        this.ChatHistoryId = ""; // Replace with actual GUID
        this.EnableAddChatHistoryOnServer = true;
        this.IsFileUploaded = "NO";
        this.ConversationStyle = "balanced";
        this.ModelSelector = null;
      }
    };

  export  interface History {

        user: string | ''; // From Paren conversation screen
        bot: string | undefined;
      
    }
  export class PromptChatInfo {
    errorCode?: string | number;
    id: string | undefined;
    msg: string;
    role: string;
    showAcceptBtn: boolean;
    constructor() {
        this.errorCode = "";
        this.id = "";
        this.msg = "";
        this.role = "";
        this.showAcceptBtn = false;
    }
}
 export interface UploadFileResponse {
    file_id: number;
    file_name: string;
  }
  