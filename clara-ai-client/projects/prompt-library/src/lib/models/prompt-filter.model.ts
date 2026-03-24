
export class PromptUIFilter {
    Key: string;
    Value: string[];
    DefaultValue: string;
    EnableFilter: boolean;

    constructor() {
        this.Key = '';
        this.Value = [];
        this.DefaultValue = '';
        this.EnableFilter = false;
    }
}