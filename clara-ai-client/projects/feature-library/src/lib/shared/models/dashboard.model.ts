export class ColumnModel {
    title: string;
    filter: boolean;
    key: string;
  
    constructor() {
      this.title = '';
      this.filter = false;
      this.key = '';
    }
  }