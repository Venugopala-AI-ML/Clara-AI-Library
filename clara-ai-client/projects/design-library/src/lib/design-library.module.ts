import { CUSTOM_ELEMENTS_SCHEMA, NgModule } from '@angular/core';
import { CommonModule } from '@angular/common';
import { SharedModule } from './components/shared.module';





@NgModule({
  declarations: [
  ],
  imports: [
    CommonModule,
    SharedModule,

  ],
  exports: [
    SharedModule,
  ],
  schemas: [CUSTOM_ELEMENTS_SCHEMA]


})
export class DesignLibraryModule { }
