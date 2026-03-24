export class Tab {
    name: string;
    value: string;
    isSelected: boolean;
    breadcrumbs?:any;
    constructor(){
        this.name = '';
        this.value = '';
        this.isSelected = false;
    }
}