import { NameValue } from "../shared/models/name-value.model";

export class PromptFilters {
    filterName: string;
    filterType: 'radiobutton' | 'singleselect' | 'multiselect' | '';
    filterArray: NameValue[];
    defaultValue: string;
    placeHolder:string="";

    constructor() {
        this.filterName = '';
        this.filterType = '';
        this.filterArray = new Array<NameValue>();
        this.defaultValue = '';
        this.placeHolder='';
    }
}



export class PromptSearchModel {
    value: string;
    disabled: boolean;
    maxLength: number | null;
    placeholder: string;
    iconClass: string;
    iconSvgCode?: string;

    constructor() {
        this.value = '';
        this.disabled = false;
        this.maxLength = null;
        this.placeholder = '';
        this.iconClass = '';
        this.iconSvgCode = '';
    }
}
