

export class PromptChatInfo {
    errorCode: string | number;
    id: string;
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
export class Example {
    question: string = '';
    response: string = '';
}
export class Persona {
    examples: Example[];
    persona_header: string;
    persona_message: string;
    constructor() {
        this.examples = [];
        this.persona_header = "";
        this.persona_message = "";
    }
}

export class FileUpload {
    listOfFiles: any[];
    isFileUploaded: boolean;

    constructor() {
        this.listOfFiles = [];
        this.isFileUploaded = false;
    }
}


export class UserSettingInfo {
    conversationStyle: string;
    deploymentType: string;
    maxResponse?: number | string;
    responseSemantics: string;
    bingSearch: boolean;
    kAEGsSearch: boolean;
    isFileUploaded?: boolean;

    constructor() {
        this.conversationStyle = "";
        this.deploymentType = "GPT-4o";
        this.maxResponse = undefined;
        this.responseSemantics = "";
        this.bingSearch = false;
        this.kAEGsSearch = false;
        this.isFileUploaded = undefined;
    }
}


export class ChatFilters {
    persona: Persona;
    userSettings: UserSettingInfo;
    fileUpload: FileUpload;

    constructor() {
        this.persona = new Persona();
        this.userSettings = new UserSettingInfo();
        this.fileUpload = new FileUpload();
    }
}


export class chatInitiaterInfo {
    retainFilters: boolean;
    initiatedByManualClick?: boolean;

    constructor() {
        this.retainFilters = true;
        this.initiatedByManualClick = false;
    }
}