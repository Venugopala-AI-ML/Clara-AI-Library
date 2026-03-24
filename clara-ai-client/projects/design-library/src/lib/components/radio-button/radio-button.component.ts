import { Component, Input, Output, EventEmitter } from '@angular/core';

@Component({
  selector: 'lib-radio-button',
  templateUrl: './radio-button.component.html',
  styleUrl: './radio-button.component.scss'
})
export class RadioButtonComponent {
  @Input() label: string="";
  @Input() labelWidth: string="";
  @Input() value: any="";
  @Input() name: string="";
  @Input() checked: boolean=false;
  @Input() testLabel:string="";
  @Output() onChange = new EventEmitter<string>();

  handleChange(event: any) {
    this.onChange.emit(event.target.value);
  }
 
}
