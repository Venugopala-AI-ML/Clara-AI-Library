import { AuditPrompt } from "./audit-prompt.model";

export class PromptActions {
    name: string;
    iconClass: string;
    iconSvgCode?: string;
    disabled?: boolean;

    constructor() {
        this.name = '';
        this.iconClass = '';
        this.iconSvgCode = '';
        this.disabled = false;
    }
}

export class PromptActionsAndPrompt {
    promptDetails: AuditPrompt;
    iconDetails: PromptActions;

    constructor() {
        this.promptDetails = new AuditPrompt();
        this.iconDetails = new PromptActions();
    }
}