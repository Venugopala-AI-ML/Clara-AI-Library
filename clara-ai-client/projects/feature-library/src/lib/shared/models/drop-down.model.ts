

export class DropdownActionItems {
    value: string;
    iconSrc: string;
    constructor() {
        this.value = '';
        this.iconSrc = '';
    }
}

export class DropdownActionItemOptions {
    option: any;
    action: DropdownActionItems;
    constructor() {
      this.option = null;
      this.action = new DropdownActionItems();
    }
  }
  export class DropdownSelectors {
    name: string;
    selected: boolean;
    value?: string;
    constructor() {
      this.name = '';
      this.selected = true;
    }
  }