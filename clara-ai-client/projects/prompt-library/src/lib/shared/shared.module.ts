import { NgModule } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { InputTextareaModule } from 'primeng/inputtextarea';
// import { TextareaModule } from 'primeng/textarea';

@NgModule({
  declarations: [
  ],
  imports: [
    CommonModule,
    FormsModule,
    InputTextareaModule,
  ],
  exports: [
    InputTextareaModule
  ]
})
export class SharedModule { }
