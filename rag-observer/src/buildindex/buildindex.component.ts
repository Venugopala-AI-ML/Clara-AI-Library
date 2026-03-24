import { Component } from '@angular/core';
import { SelectModule } from 'primeng/select';
import { RadioButtonModule } from 'primeng/radiobutton';
import { FormsModule } from '@angular/forms';
import { InputGroupModule } from 'primeng/inputgroup';
import { InputGroupAddonModule } from 'primeng/inputgroupaddon';
import { FieldsetModule } from 'primeng/fieldset';
import { InputNumberModule } from 'primeng/inputnumber';
import { InputTextModule } from 'primeng/inputtext';
import { ButtonModule } from 'primeng/button';
import { TableModule } from 'primeng/table';
import { ProgressBarModule } from 'primeng/progressbar';
import { TagModule } from 'primeng/tag';
import { MessageModule } from 'primeng/message';
import { FloatLabelModule } from 'primeng/floatlabel';

interface City {
  name: string;
  code: string;
}

interface Job {
  id: number;
  dataset: string;
  name: string;
  startDate: string;
  status: number | 'error';
}

interface IndexSet {
  name: string;
  documentCount: number;
  vectorStore: string;
  createdDate: string;
  lastUpdated: string;
  status: number | 'error';
}

@Component({
  selector: 'app-buildindex',
  imports: [
    SelectModule,
    RadioButtonModule,
    FormsModule,
    InputGroupModule,
    InputGroupAddonModule,
    FieldsetModule,
    InputNumberModule,
    InputTextModule,
    ButtonModule,
    TableModule,
    ProgressBarModule,
    TagModule,
    MessageModule,
    FloatLabelModule,
  ],
  templateUrl: './buildindex.component.html',
  styleUrl: './buildindex.component.css',
})
export class BuildindexComponent {
  indexSets: IndexSet[] = [
    {
      name: 'Asset Management',
      documentCount: 1250,
      vectorStore: 'Pinecone',
      createdDate: '2025-05-10T09:00:00Z',
      lastUpdated: '2025-05-22T14:20:00Z',
      status: 100,
    },
    {
      name: 'Procurement Audit',
      documentCount: 875,
      vectorStore: 'Weaviate',
      createdDate: '2025-04-25T11:30:00Z',
      lastUpdated: '2025-05-21T17:45:00Z',
      status: 60,
    },
    {
      name: 'Compliance',
      documentCount: 420,
      vectorStore: 'Qdrant',
      createdDate: '2025-03-15T08:15:00Z',
      lastUpdated: '2025-05-20T12:10:00Z',
      status: 'error',
    },
  ];
  jobs: Job[] = [
    {
      id: 1,
      dataset: 'Asset Management',
      name: 'Asset Management',
      startDate: '2025-05-20T14:30:00Z',
      status: 100,
    },
    {
      id: 2,
      dataset: 'Procurement Audit',
      name: 'Procurement Audit',
      startDate: '2025-05-21T09:15:00Z',
      status: 45,
    },
    {
      id: 3,
      dataset: 'Compliance',
      name: 'Compliance',
      startDate: '2025-05-22T11:00:00Z',
      status: 'error',
    },
  ];
  cities: City[] | undefined;

  selectedCity: City | undefined;
  ingredient!: string;
  text1: string | undefined;

  text2: string | undefined;

  number!: number;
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

  ngOnInit() {
    this.cities = [
      { name: 'New York', code: 'NY' },
      { name: 'Rome', code: 'RM' },
      { name: 'London', code: 'LDN' },
      { name: 'Istanbul', code: 'IST' },
      { name: 'Paris', code: 'PRS' },
    ];
  }
  isNumber(value: any): value is number {
    return typeof value === 'number';
  }
}
