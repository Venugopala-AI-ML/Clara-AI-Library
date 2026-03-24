import { ChatFilters } from "./chat-details.model";

export class TierOnePrompt {
    id: string = '';
    auditPhase: string = '';
    kcwScreen: string = '';
    tags: string = '';
    purpose: string = '';
    prompt: string = '';
    longPrompt: string = '';
    convoStyle: string = '';
    model: string = '';
    maxResponse: string = '';
    largeInputs: string = '';
    persona: string = '';
    customPersonaDescription: string = '';
    personaId: number | null = null;
    dbPersonaName: string = '';
    filters?: ChatFilters;
    primaryCategory: string = '';
    subCategory: string = '';
    year: string = '';
    guid: string = '';
}
export class TierCategoryInfo {
    children: CategoryChild[] = [];
    created_at: string = '';
    id: string = '';
    text: string = '';
    selected: boolean = false;
}

export class CategoryChild {
    created_at: string = '';
    id: string = '';
    text: string = '';
    selected: boolean = false;
}
export class PromptCategoryInfo {
    tier: string='';
    guid: string = '';
    enableToAddSubCategory: boolean=false;
  }
export class SearchText {
    searchProp: string = '';
    searchVal: string = '';
}
export class NameValuePair {
    name:string = '';
    value:string = '';
    selected?:boolean;
  }
  export class TableSelectors {
    name: string;
    selected: boolean;
    value?: string;
    constructor() {
        this.name = '';
        this.selected = true;
    }
}
export class AddPromptLibraryTierOneState {
    isTier1Clicked: boolean;
    tier1PromptInfo:any;
    promptID:string = '';
    constructor() {
        this.isTier1Clicked = false;
        this.tier1PromptInfo=null;
    }
}