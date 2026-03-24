import { Component, EventEmitter, Input, Output, SimpleChanges, forwardRef } from '@angular/core';
import { ControlContainer, FormGroupDirective, NG_VALUE_ACCESSOR } from '@angular/forms';

@Component({
  selector: 'audit-chat-text-area-reactive',
  templateUrl: './audit-chat-text-area-reactive.component.html',
  styleUrl: './audit-chat-text-area-reactive.component.scss',
  viewProviders: [{ provide: ControlContainer, useExisting: FormGroupDirective }],
  providers: [
    {
      provide: NG_VALUE_ACCESSOR,
      useExisting: forwardRef(() => AuditChatTextAreaReactiveComponent),
      multi: true
    }
  ]
})
export class AuditChatTextAreaReactiveComponent {
  @Input() value: string = '';
  @Input() disabled: boolean = false;
  @Input() maxLength: number  = 1000;
  @Input() placeholder: string = '';
  @Input() autoResize: boolean = false;
  @Input() rows: number =0;
  @Input() cols: number =0;
  @Input() showCountdown: boolean =false;
  @Input() formControlName: string = '';
  @Input() testLabel: string = "";
  onChange: (value: any) => void = () => {};
  onTouched: () => void = () => {};
  @Output() valueChange: EventEmitter<string> = new EventEmitter<string>();

  ngOnInit(): void {}

  onValueChange(value: any): void {
    this.valueChange.emit(value);
  }

  writeValue(value: any): void {
    this.value = value;
  }

  registerOnChange(fn: any): void {
    this.onChange = fn;
  }
  registerOnTouched(fn: any): void {
    this.onTouched = fn;
  }
}
