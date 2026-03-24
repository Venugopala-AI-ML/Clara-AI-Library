import { Component, OnInit } from '@angular/core';
import { NameValue } from '@kpmgclara-aichat-lib/design-library';

@Component({
  selector: 'lib-add-published-prompt',
  templateUrl: './add-published-prompt.component.html',
  styleUrl: './add-published-prompt.component.scss'
})
export class AddPublishedPromptComponent implements OnInit {
    standardSetters: NameValue[] = [];
    conversationStyles: NameValue[] = [];
    promptModel: NameValue[] = [];
    promptId:string="";
    promptPurpose:string="";
    staticTexts: any = {
      "AICPA": "AICPA",
      "PCAOB": "PCAOB",
      "NONE": "NONE",
      "PrecisionQA": "PrecisionQA",
      "Focused": "Focused",
      "Balanced": "Balanced",
      "Creative": "Creative"
    };
  ngOnInit(): void {
   this.setConversationStyles();
   this.setModels();
  }




  setConversationStyles() {
    this.conversationStyles = [
      { name: this.staticTexts.PrecisionQA, value: this.staticTexts.PrecisionQA, selected: false },
      { name: this.staticTexts.Focused, value: this.staticTexts.Focused, selected: false },
      { name: this.staticTexts.Balanced, value: this.staticTexts.Balanced, selected: false },
      { name: this.staticTexts.Creative, value: this.staticTexts.Creative, selected: false }
    ];
  }
  setModels() {
    this.promptModel = [
      { name: "GPT-4", value: "GPT-4", selected: false },
      { name: "GPT-4o min", value: "GPT-4o min", selected: false },
      { name: "o3-mini", value: "o3-mini", selected: false },
      { name: "o1", value: "o1", selected: false }
    ];
  }
  statusChange(option: NameValue) {

  }
  saveCustomPrompt(){

  }
  CancelPrompt(){
    
  }
}
