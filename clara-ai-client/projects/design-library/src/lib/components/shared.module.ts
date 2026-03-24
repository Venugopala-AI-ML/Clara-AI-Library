import { CommonModule } from '@angular/common';
import { NgModule,CUSTOM_ELEMENTS_SCHEMA  } from '@angular/core';
import { FormsModule, ReactiveFormsModule } from '@angular/forms';



import { SidebarModule } from 'primeng/sidebar';
import { InputTextModule } from 'primeng/inputtext';
import { ButtonModule } from 'primeng/button';
import { FileUploadModule } from 'primeng/fileupload';
import { ToastModule } from 'primeng/toast';
import { MessageService } from 'primeng/api';
import { RadioButtonModule } from 'primeng/radiobutton';
import { InputTextareaModule } from 'primeng/inputtextarea';
import { CalendarModule } from 'primeng/calendar';
import { TooltipModule } from 'primeng/tooltip';
import { RippleModule } from 'primeng/ripple';
import { PaginatorModule } from 'primeng/paginator';
import { BreadcrumbsComponent } from './breadcrumbs/breadcrumbs.component';
import { ModalComponent } from './modal/modal.component';
import { AccordionComponent } from './accordion/accordion.component';
import { ToasterComponent } from './toaster/toaster.component';
import { MultiSelectDropdownComponent } from './multi-select-dropdown/multi-select-dropdown.component';
import { CheckboxComponent } from './checkbox/checkbox.component';
import { InputTextboxComponent } from './input-textbox/input-textbox.component';
import { LoadingSpinnerComponent } from './loading-spinner/loading-spinner.component';
import { RadioButtonComponent } from './radio-button/radio-button.component';
import { TabsComponent } from './tabs/tabs.component';
import { TextAreaComponent } from './text-area/text-area.component';
import { AuditButtonComponent } from './audit-button/audit-button.component';
import { SingleSelectDropdownComponent } from './single-select-dropdown/single-select-dropdown.component';
import { TableComponent } from './table/table.component';
import { TableModule } from 'primeng/table';
import { ProgressiveStateComponent } from './progressive-state-component/progressive-state-component.component';
import { ToasterService } from '../services/toaster.service';


@NgModule({
  imports: [
    CalendarModule,
    CommonModule,
    ReactiveFormsModule,
    FormsModule,
    ToastModule,
    RippleModule,
    SidebarModule,
    InputTextModule,
    ButtonModule,
    FileUploadModule,
    ToastModule,
    RadioButtonModule,
    InputTextareaModule,
    TooltipModule,
    TableModule,
    PaginatorModule
  ],
  declarations: [
    BreadcrumbsComponent,
    ModalComponent,
    AccordionComponent,
    ToasterComponent,
    MultiSelectDropdownComponent,
    CheckboxComponent,
    InputTextboxComponent,
    LoadingSpinnerComponent,
    RadioButtonComponent,
    SingleSelectDropdownComponent,
    TabsComponent,
    TextAreaComponent,
    AuditButtonComponent,
    TableComponent,
    ProgressiveStateComponent

  ],
  exports: [
    
    BreadcrumbsComponent,
    ModalComponent,
    AccordionComponent,
    ToasterComponent,
    MultiSelectDropdownComponent,
    CheckboxComponent,
    InputTextboxComponent,
    LoadingSpinnerComponent,
    RadioButtonComponent,
    SingleSelectDropdownComponent,
    TabsComponent,
    TextAreaComponent,
    AuditButtonComponent,
    TableComponent,
    ProgressiveStateComponent

  ],
  providers:[],
  schemas: [ CUSTOM_ELEMENTS_SCHEMA ]
})
export class SharedModule { }
