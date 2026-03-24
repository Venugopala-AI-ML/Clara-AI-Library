export class ChatResponse {
    citationResults: null | undefined;
    data_points: null | undefined;
    answer: string ;
    chatId: string | undefined ;
    corelationSessionId: string | undefined ;
    Citations: [] | undefined ;
    Suggestions: []  | undefined;
    thoughts: string | undefined ;
    chat_data_points: {
        GptModel: string | undefined;
        GptDeploymentName: string | undefined;
        RetrievalTime: string | undefined;
        PromptToken: string | undefined;
        ResponseToken: string | undefined;
        TotalTokens: string | undefined;
        PromptLibraryId: string | undefined;
        PromptLibraryIdentifierId: string | undefined;
        LanguageUsed: string | undefined;
        ApplicationHostName: string | undefined;
        Role: string | undefined;
        SummarizationIndex: string | undefined;
        MaxTokens: string | undefined;
        Temperature: null | undefined;
        Top_p: null | undefined;
        Frequency_penalty: null | undefined;
        Presence_penalty: null | undefined;
        ConversationStyle: string | undefined;
        IsFileUploaded: boolean | undefined;
    } | undefined ;
    adaptiveCard: null | undefined
    constructor() {
        this.answer = '';
    }
}