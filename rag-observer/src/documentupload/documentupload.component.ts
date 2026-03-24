import { Component } from '@angular/core';
import { ButtonModule } from 'primeng/button';
import { InputTextModule } from 'primeng/inputtext';
import { FileUploadModule, UploadEvent } from 'primeng/fileupload';
import { TableModule } from 'primeng/table';
import { ProgressBarModule } from 'primeng/progressbar';
import { TagModule } from 'primeng/tag';
import { MessageModule } from 'primeng/message';
import { MessageService } from 'primeng/api';
import { ToastModule } from 'primeng/toast';
import { FloatLabelModule } from 'primeng/floatlabel';

@Component({
  selector: 'app-documentupload',
  imports: [
    ButtonModule,
    InputTextModule,
    FileUploadModule,
    TableModule,
    ProgressBarModule,
    TagModule,
    MessageModule,
    ToastModule,
    FloatLabelModule,
  ],
  providers: [MessageService],
  templateUrl: './documentupload.component.html',
  styleUrl: './documentupload.component.css',
})
export class DocumentuploadComponent {
  value: string = 'poop';
  file: any[] = [
    {
      name: 'project_overview.pdf',
      type: 'PDF',
      size: '2.4 MB',
      status: 75,
      actions: 'delete',
    },
    {
      name: 'technical_specification.docx',
      type: 'DOCX',
      size: '1.8 MB',
      status: 100,
      actions: 'delete',
    },
    {
      name: 'data_analysis.txt',
      type: 'TXT',
      size: '512 KB',
      status: 'error',
      actions: 'delete',
    },
  ];
  constructor(private messageService: MessageService) {}
  onBasicUploadAuto(event: UploadEvent) {
    this.messageService.add({
      severity: 'info',
      summary: 'Success',
      detail: 'File Uploaded with Auto Mode',
    });
  }
  isNumber(value: any): value is number {
    return typeof value === 'number';
  }
  openFileDialog(chooseCallback: Function) {
    chooseCallback();
  }
}
