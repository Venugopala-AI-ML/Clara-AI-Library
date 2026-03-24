export class UploadedFileDetails {
    UserId: string;
    FileId: string;
    DocumentLockerId: string;
    FileName: string;
    CreatedOn: string;
    ModifiedOn: string;
    FileSize: number;
    PageCount: number;
    ProcessCount: number;
    StatusId: number;
    ProcessStartDate: string;
    ProcessEndDate: string;
    ErrorLog: string;
    StatusName: string;
    BlobFilePath: string;
    IsNew: boolean;
    IsUploadSuccessful: boolean;

    constructor() {
        this.UserId = '';
        this.FileId = '';
        this.DocumentLockerId = '';
        this.FileName = '';
        this.CreatedOn = '';
        this.ModifiedOn = '';
        this.FileSize = 0;
        this.PageCount = 0;
        this.ProcessCount = 0;
        this.StatusId = 0;
        this.ProcessStartDate = '';
        this.ProcessEndDate = '';
        this.ErrorLog = '';
        this.StatusName = '';
        this.BlobFilePath = '';
        this.IsNew = false;
        this.IsUploadSuccessful = false;
    }
}
export class CreateAgentLibraryDetails {
    Id: string;
    Name: string;
    Type: string;
    Description: string;
    Instructions: string;
    ConversationStarter: string;
    GptResourceId: string;
    Knowledge: Knowledge[];
    Temperature: string;
    ToolCalls: string[];
    constructor() {
        this.Id = '';
        this.Name = '';
        this.Type = '';
        this.Description = '';
        this.Instructions = '';
        this.ConversationStarter = '';
        this.GptResourceId = '';
        this.Knowledge = [];
        this.Temperature = '';
        this.ToolCalls = [];
    }
}

export class Knowledge {
    Key: string;
    Value: [];
    constructor() {
        this.Key = '';
        this.Value = [];
    }
}

export class ListFiles {
    Id: string;
    FileName: string;
    constructor() {
        this.Id = '';
        this.FileName = '';
    }
}


export class URLValidation {
    Id: string;
    isValid: boolean;
    Url: string;
    constructor() {
        this.Id = '';
        this.isValid = false;
        this.Url = '';
    }
}
export class SharePointURLValidation {
    Id: string;
    isValid: boolean;
    Url: string;
    ValidUrl: boolean;
    constructor() {
        this.Id = '';
        this.isValid = false;
        this.Url = '';
        this.ValidUrl = false;
    }
}
export class AgentModels {
    ResourceId: string;
    Name: string;
    Description: string;
    IsDefault: boolean;
    IsReasoningModel: boolean;
    constructor() {
        this.ResourceId = '';
        this.Name = '';
        this.Description = '';
        this.IsDefault = false;
        this.IsReasoningModel = false;
    }

}
export class ToolCalls {
    Id: string;
    Name: string;
    Description: string;
    PluginName: string;
    constructor() {
        this.Id = '';
        this.Name = '';
        this.Description = '';
        this.PluginName = '';
    }
}
export enum AgentStatus {
    Queued = 1,
    ReadyToPublish = 2,
    ReadyToUse = 3,
    Failed = 4
}



