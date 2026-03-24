export class AuditPrompt {
  Doctype: string;
  Id: string;
  IsActive: boolean;
  CreatedOn: string;
  ModifiedOn: string;
  CreatedBy: string;
  ModifiedBy: string;
  Name: string;
  Description: string;
  Properties: {
    PromptIdentifierId: string;
    PromptType:string;
    SortOrder: string;
    CategoryId: string;
    Category: string;
    PrimaryCategory: string;
    SubCategory: string;
    ExamplePrompt: string;
    Shortprompt: string;
    LongPrompt: string;
    UpdatedPrompt: string;
    PersonaId: string;
    DatasourceId: string;
    Ranking: string;
    PostiveCount: string;
    NegativeCount: string;
    StatusId: string;
    PublishTypeId: string;
    ConversationStyleId: string;
    ConversationTemperature: string;
    ConversationStyle: string;
    largeInputs: string;
    model: string;
    maxResponse: string;
    PromptTier: string;
    promptpurpose: string;
    persona: string;
    customPersonaDescription: string;
    tier: string;
  };
  Tags: AuditTag[];
  IsValid: boolean | null;
  ValidatedBy: string;
  ValidatedOn: string;
  ValidationMessage: string | null;

  constructor() {
    this.Doctype = "";
    this.Id = "";
    this.IsActive = true;
    this.CreatedOn = "";
    this.ModifiedOn = "";
    this.CreatedBy = "";
    this.ModifiedBy = "";
    this.Name = "";
    this.Description = "";
    this.Properties = {
      PromptIdentifierId: "",
      PromptType: "",
      SortOrder: "",
      CategoryId: "",
      Category: "",
      PrimaryCategory: "",
      SubCategory: "",
      ExamplePrompt: "",
      Shortprompt: "",
      LongPrompt: "",
      UpdatedPrompt: "",
      PersonaId: "",
      DatasourceId: "",
      Ranking: "",
      PostiveCount: "",
      NegativeCount: "",
      StatusId: "",
      PublishTypeId: "",
      ConversationStyleId: "",
      ConversationTemperature: "",
      ConversationStyle: "",
      largeInputs: "",
      model: "",
      maxResponse: "",
      PromptTier: "",
      promptpurpose: "",
      persona: "",
      customPersonaDescription: "",
      tier: ""
    };
    this.Tags = [];
    this.IsValid = true;
    this.ValidatedBy = "";
    this.ValidatedOn = "";
    this.ValidationMessage = "";

  }
}

export class AuditTag {
  Key: string;
  Value: Array<string>;

  constructor() {
    this.Key = "";
    this.Value = [];
  }
}