import { Component, EventEmitter, Input, Output  } from '@angular/core';

@Component({
  selector: 'lib-input-textbox',
  templateUrl: './input-textbox.component.html',
  styleUrl: './input-textbox.component.scss'
})
export class InputTextboxComponent {
  @Input() value: string = '';
  @Input() disabled: boolean = false;
  @Input() maxLength: number | null = null;
  @Input() placeholder: string = '';
  @Input() testLabel = '';
  @Input() outline:  '' | 'none' = '';
  
  @Output() valueChange: EventEmitter<string> = new EventEmitter<string>();

  onValueChange(value: any): void {
    // console.log(value)
    this.valueChange.emit(value);
  }
}
