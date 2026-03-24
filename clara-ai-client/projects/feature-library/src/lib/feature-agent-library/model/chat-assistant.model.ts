export class ChatAssistant {
    id: string = '';
    name: string = '';
    tools: any;
    model: string = '';
    status: string = '';
    conversationStarters: string = '';
    description: string = '';
    supportedFileTypes: string[] = [];
    showKnowledgeIcon: boolean = false;
    functionalArea: string = '';
    availability: string = '';
}

export interface PageEvents {
    first: number;
    rows: number;
    page: number;
    pageCount: number;
}
