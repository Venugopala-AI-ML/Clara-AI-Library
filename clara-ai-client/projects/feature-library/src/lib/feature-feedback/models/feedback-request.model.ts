export class FeedbackRequest {
    id: string;
    rating: number;
  
    constructor(id: string, rating: number) {
      this.id = id;
      this.rating = rating;
    }
  }
  
  export class ToolsSelectors {
    name: string;
    selected: boolean;
    value: string;
    constructor() {
      this.name = '';
      this.selected = true;
      this.value = '';
    }
  }
  
  export class FeedbackCategory {
    name: string;
    guid: string;
    selected: boolean;
    constructor() {
      this.name = '';
      this.guid = '';
      this.selected = false;
    }
  }

   export class ReasoningToolsSelectors {
    name: string;
    selected: boolean;
    value: string;
    tooltipKey: string;
    constructor() {
      this.name = '';
      this.selected = true;
      this.value = '';
      this.tooltipKey = '';
    }
  }
  