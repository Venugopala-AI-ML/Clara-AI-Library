import { Component, EventEmitter, Input, Output, TemplateRef } from '@angular/core';

@Component({
  selector: 'lib-accordion',
  templateUrl: './accordion.component.html',
  styleUrl: './accordion.component.scss'
})
export class AccordionComponent {
  @Input() title: string="";
  @Input() titleColor: string = '#00338D';
  @Input() headerIcon: string = '';
  @Output() isOpenChange = new EventEmitter<boolean>();
  @Input() accordionBody: TemplateRef<any>|null=null;
  @Input() accordionTitle: TemplateRef<any>|null=null;
  @Input() isOpen:boolean = false;

  toggleAccordion() {
    this.isOpen = !this.isOpen;
    this.isOpenChange.emit(this.isOpen);
  }
}
