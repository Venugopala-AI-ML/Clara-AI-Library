
export class AgentLibraryDetails {
    Availability:number;
    ToolCatalogConsumption: ToolCatalogConsumption[];
    Id: string;
    Name: string;
    ConversationalStyleId: number;
    Description: string;
    Instructions: string;
    ConversationStarter: string;
    Knowledge: Knowledge[];
    KnowledgeSource?: string[];
    GptResourceId: string;
    Temperature: number;
    ToolCalls: string[];
    ToolDetails?: ToolDetailsModel[];
    IsEditableAgent: boolean;
    AgentState?: number;
    FunctionalArea?: string;
    IsDeletableAgent?: boolean;

    constructor() {
        this.Availability = -1;
        this.ToolCatalogConsumption = [];
        this.Id = '';
        this.Name = '';
        this.ConversationalStyleId = 0;
        this.Description = '';
        this.Instructions = '';
        this.ConversationStarter = '';
        this.Knowledge = [];
        this.KnowledgeSource = [];
        this.GptResourceId = '';
        this.Temperature = 0;
        this.ToolCalls = [];
        this.ToolDetails = [];
        this.IsEditableAgent = false;
        this.AgentState = 0;
        this.FunctionalArea = '';
        this.IsDeletableAgent = false;
    }
}

export class ToolDetailsModel {
    Description: string;
    Name: string;
    Id: string;
    PluginName: string;
    DisplayName: string

    constructor() {
        this.Description = '';
        this.Name = '';
        this.Id = '';
        this.PluginName = '';
        this.DisplayName = ''
    }
}

export class ToolCatalogConsumption {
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

export class Knowledge {
    key: string;
    value: any[];

    constructor() {
        this.key = '';
        this.value = [];
    }
}


export class Skills {
    skillName: string;
    skillShortDescription: string;
    constructor(){
        this.skillName = '';
        this.skillShortDescription = '';
    }
}

export class Instruction {
    Title: string;
    Description: string;
    constructor(){
        this.Title = '';
        this.Description = '';
    }
}
export class AgentTest {
    Name: string;
    AgentID: string;
    ConversationStarter: string;
    constructor(){
        this.Name = '';
        this.AgentID = '';
        this.ConversationStarter = '';
    }
}

export class CYOATools{
    Description:string;
    DisplayName:string;
    Id:string;
    Name:string;
    PluginName:string;
    Type:String;
     constructor(){
        this.Description="";
        this.DisplayName="";
        this.Id="";
        this.Name="";
        this.PluginName="";
        this.Type="";   
     }
}