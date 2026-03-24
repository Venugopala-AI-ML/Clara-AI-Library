import { Component,ViewChild,ElementRef ,OnInit, Input, Output,EventEmitter} from '@angular/core';
import { AuditPrompt } from '../../models/audit-prompt.model';
@Component({
  selector: 'lib-prompt-view',
  templateUrl: './prompt-view.component.html',
  styleUrl: './prompt-view.component.scss'
})
export class PromptViewComponent implements OnInit{

  // promptDetails= { guid: "dfdffh",
  // name: "test",
  // prompt: "Test",
  // id: "4545465",
  // purpose: 'gghhjbhjbhjbjh',
  // showPrompt:false}
  @Input() promptDetails:any=new AuditPrompt();
  @Input() isCustomPrompt=false;
  @Output() promptClick = new EventEmitter<AuditPrompt>();
  @Output() editSavePrompt = new EventEmitter<AuditPrompt>();
  @Output() deletePrompt = new EventEmitter<AuditPrompt>();
  isEditable:boolean=false
  isPromptOpen:boolean=false;
  promptdefaultLength:number=50000;
  oldPrompt:string=""
  @Input() promptSettings:any = {};

  @ViewChild('editTextArea') editTextArea: ElementRef | undefined;


  ngOnInit(): void {
    // console.log(this.promptDetails)
    this.oldPrompt=this.promptDetails.Properties.LongPrompt
    this.promptdefaultLength = this.promptSettings.promptCreatePromptLimit;
  }
  expandPrompt(event: Event, prompt:any): void {
    event.stopPropagation(); // Stop the event from propagating to the parent div
    this.isPromptOpen = !this.isPromptOpen; // Toggle the prompt open state
    this.isEditable = false; // Ensure the editable state is reset
  }

  onPromptPurposeClick(promptDetail:any){

  }
  adjustTextareaHeight() {
    const textareaElement: HTMLTextAreaElement = this.editTextArea?.nativeElement;
    if (this.editTextArea) {
      textareaElement.style.height = 'auto';
      textareaElement.style.height = textareaElement.scrollHeight + 'px';
    }
  }
  onEditPrompt(promptDetails: any): void {
    this.isEditable = true;
    
  }
  onCloseEdit() {
    this.isEditable = false;
    this.promptDetails.Properties.LongPrompt=this.oldPrompt
  }
  onPromptClick(data:AuditPrompt){
    this.promptClick.emit(data);
  }
  onSaveEdit(){
    this.isEditable = false;
    console.log(this.promptDetails)
    this.editSavePrompt.emit(this.promptDetails);

  }
  onDeletePrompt(){
    this.deletePrompt.emit(this.promptDetails);
  }
}
