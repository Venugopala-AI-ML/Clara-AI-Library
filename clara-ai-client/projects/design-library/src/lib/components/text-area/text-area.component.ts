import { Component, Input , Output , EventEmitter, forwardRef, SimpleChanges} from '@angular/core';

@Component({
  selector: 'lib-text-area',
  templateUrl: './text-area.component.html',
  styleUrl: './text-area.component.scss'
})
export class TextAreaComponent {

  @Input() value: string = "";
  @Input() disabled: boolean = false;
  @Input() maxLength: number =10000;
  @Input() testLabel: string = "";
  @Input() placeholder: string = '';
  @Input() autoResize: boolean = false;
  @Input() rows: number=1;
  @Input() maxrows:number=3;
  @Input() cols: number=1;
  @Input() showCountdown: boolean=false;

  onChange: (value: any) => void = () => {};
  onTouched: () => void = () => {};
  @Output() valueChange: EventEmitter<string> = new EventEmitter<string>();

  ngOnInit(): void {}

  getMaxheight(){
    if (this.rows>this.maxrows){
      this.maxrows=this.rows;
    }
    var height=42+((this.maxrows-1)*18)
    return height+"px"
  }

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
