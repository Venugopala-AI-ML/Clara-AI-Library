import { Component, Input, Output, EventEmitter, OnInit, TemplateRef, OnChanges, SimpleChanges } from '@angular/core';

@Component({
  selector: 'lib-modal',
  templateUrl: './modal.component.html',
  styleUrl: './modal.component.scss'
})
export class ModalComponent implements OnChanges {

  @Input() title: string = 'title';
  @Input() visible: boolean = false;
  @Input() size: string="";
  @Input() dialogTitle: string = 'dialogTitle';
  @Input() isCloseable: boolean = true;
  @Input() body: TemplateRef<any>|null=null;
  @Input() footer: TemplateRef<any>|null=null;
  @Output() close: EventEmitter<void> = new EventEmitter<void>();
  modalSize = '40vh'

  ngOnChanges(changes: SimpleChanges): void {
    this.setSize(this.size);
  }

  setSize(value:any) {
    if (value == "small") {
      this.modalSize = '40vh'
    } else if (value == "medium") {
      this.modalSize = '80vh'
    } else if (value == "large") {
      this.modalSize = '120vh'
    }
    else if (value == "mediumlarge") {
      this.modalSize = '100vh'
    }
  }
  closeDialogBox(){
    this.visible=false;
    this.close.emit();
  }
}
