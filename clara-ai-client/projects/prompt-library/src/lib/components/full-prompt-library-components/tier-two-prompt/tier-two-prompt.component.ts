import { Component, OnInit } from '@angular/core';
import { NameValue } from '@kpmgclara-aichat-lib/design-library';

@Component({
  selector: 'lib-tier-two-prompt',
  templateUrl: './tier-two-prompt.component.html',
  styleUrl: './tier-two-prompt.component.css'
})
export class TierTwoPromptComponent implements OnInit {
  primaryCategory: NameValue[] = [];
  subCategory: NameValue[] = [];
  primarySubList: any;
  staticTexts: any = {
    "PRIMARY_CATEGORY": "PRIMARY_CATEGORY",
    "SUB_CATEGORY": "SUB_CATEGORY",


  }


  ngOnInit(): void {
    this.getprisubCategoryList()
    // this.getPrimaryCategoryList();
    // this.getSubCategoryList();

  }

  getprisubCategoryList() {
    const result: any = {};
    // Iterate over the array of objects
    this.data.forEach((obj: any) => {
      // Get the category and sub-category
      const category = obj.primaryCategory;
      const subCategory = obj.subCategory;
      if (result[category]) {
        result[category].push(subCategory);
      } else {
        result[category] = [subCategory];
      }
    });
    for (const category in result) {
      result[category] = [...new Set(result[category])];
    }
    this.primarySubList = result
    this.primaryCategory = Object.keys(result).map(category => ({
      name: category, value: category, selected: true
    }));
    const seenItems = new Set();
    Object.values(result).forEach((items: any) => {
      items.forEach((item: any) => {
        if (!seenItems.has(item)) {
          seenItems.add(item);
          this.subCategory.push({ name: item, value: item, selected: true });
        }
      });
    })
    // console.log(this.primaryCategory, this.subCategory)
  }
  getPrimaryCategoryList() {
    const uniqueCategories = new Set<string>();
    this.data.forEach((element: any) => {
      uniqueCategories.add(element.primaryCategory);
    });
    this.primaryCategory = Array.from(uniqueCategories).map(category => ({ name: category, value: category, selected: true }));
  }
  getSubCategoryList() {

    const uniqueCategories = new Set<string>();
    this.data.forEach((element: any) => {
      if (this.primaryCategory.some(obj => (obj.name === element.primaryCategory) && obj.selected)) {
        uniqueCategories.add(element.subCategory);

      }
    });
    this.subCategory = Array.from(uniqueCategories).map(category => ({ name: category, value: category, selected: true }));
    console.log(this.primaryCategory, this.subCategory)
  }
  onSelectFilterChange(data: any) {
    var tempPrim = JSON.parse(JSON.stringify(this.primaryCategory))
    var tempSec = JSON.parse(JSON.stringify(this.subCategory))
    this.subCategory = []
    const seenItems = new Set();
    Object.keys(this.primarySubList).map(category => {
      this.primaryCategory.forEach((element: any) => {
        if (category == element.value && element.selected) {
          this.primarySubList[category].forEach((item: any) => {
            if (!seenItems.has(item)) {
              seenItems.add(item);
              this.subCategory.push({ name: item, value: item, selected: true });
            }
          })
        }

      })

    });

  }



  showPrompt(data: any): boolean {
    for (const element of this.primaryCategory) {
      if (element.selected && (data.primaryCategory === element.name)) {
        for (const item of this.primarySubList[element.name]) {
          if (this.subCategory.some(obj => obj.name === item)) {
            for (const sub of this.subCategory) {
              if (sub.selected && (data.subCategory === sub.name)) {
                return true;
              }
            }
          }
        }
      }
    }
    return false;
  }


  onSelectFilterSubChange(data: any, data1: any) {
    console.log(this.subCategory)
  }











  data: any = [{
    "guid": "FF2E7C98-66FB-4BFA-883A-78845A039B8A",
    "id": "T2-05",
    "convoStyle": "Creative",
    "largeInputs": "No",
    "model": "o3-mini",
    "maxResponse": null,
    "primaryCategory": "Compares",
    "subCategory": "Document",
    "prompt": "I am an audit senior on a power utility client and had an associate draft a revenue risk assessment based upon an example sanitized risk assessment template I made for another client (which was also a power utility). Please compare the example sanitized risk assessment template I gave to the associate, to their draft, and provide feedback to them addressed from myself.\r\n\r\nExample Memo:\r\n[memo]\r\n\r\nAssociates Draft Memo:\r\n[memo]",
    "promptTier": "Tier 2",
    "purpose": "Compare a drafted risk assessment to a risk assessment template.",
    "personaId": 2,
    "persona": "US Audit Persona",
    "dbPersonaName": "US Audit Persona",
    "customPersonaDescription": "This persona is used to assist on queries that relate to the performance of an audit. The persona includes the following:\r\nAid in drafting memos, audit programs, and audit plans in a professional tone.\r\nDraft relevant audit procedures or standards ensuring a meticulous approach.\r\nFollow a methodical step-by-step approach.\r\nGenerate clear and concise responses.\r\nGenerate accurate responses.\r\nGenerate your responses in a polite and professional tone.",
    "tags": null,
    "year": null
  },
  {
    "guid": "54A35CA3-BB81-4ECE-A9D1-78B8D12D73B6",
    "id": "T2-06",
    "convoStyle": "Creative",
    "largeInputs": "No",
    "model": "GPT-4o",
    "maxResponse": null,
    "primaryCategory": "Technology Tools",
    "subCategory": "SQL",
    "prompt": "Inspect the following SQL query and convey any exclusionary parameters or filters applied.\nd\n[Insert SQL query]",
    "promptTier": "Tier 2",
    "purpose": "Identify parameters and filters within an SQL query.",
    "personaId": 1,
    "persona": "Default",
    "dbPersonaName": "Default",
    "customPersonaDescription": "You are an AI assistant that helps people find information.",
    "tags": null,
    "year": null
  },
  {
    "guid": "54A35CA3-BB81-4ECE-A9D1-78B8D12D73B6",
    "id": "T2-06",
    "convoStyle": "Creative",
    "largeInputs": "No",
    "model": "GPT-4o",
    "maxResponse": null,
    "primaryCategory": "Technology Tools",
    "subCategory": "SQL",
    "prompt": "Inspect the following SQL query and convey any exclusionary parameters or filters applied.\nd\n[Insert SQL query]",
    "promptTier": "Tier 2",
    "purpose": "Identify parameters and filters within an SQL query.",
    "personaId": 1,
    "persona": "Default",
    "dbPersonaName": "Default",
    "customPersonaDescription": "You are an AI assistant that helps people find information.",
    "tags": null,
    "year": null
  },
  {
    "guid": "54A35CA3-BB81-4ECE-A9D1-78B8D12D73B6",
    "id": "T2-06",
    "convoStyle": "Creative",
    "largeInputs": "No",
    "model": "GPT-4o",
    "maxResponse": null,
    "primaryCategory": "Technology Tools",
    "subCategory": "Document",
    "prompt": "Inspect the following SQL query and convey any exclusionary parameters or filters applied.\nd\n[Insert SQL query]",
    "promptTier": "Tier 2",
    "purpose": "Identify parameters and filters within an SQL query.",
    "personaId": 1,
    "persona": "Default",
    "dbPersonaName": "Default",
    "customPersonaDescription": "You are an AI assistant that helps people find information.",
    "tags": null,
    "year": null
  }]
}
