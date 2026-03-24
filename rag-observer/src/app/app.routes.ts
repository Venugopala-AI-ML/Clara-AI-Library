import { Routes } from '@angular/router';
import { DocumentuploadComponent } from '../documentupload/documentupload.component';
import { BuildindexComponent } from '../buildindex/buildindex.component';

export const routes: Routes = [
  { path: '', component: DocumentuploadComponent },
  { path: 'document-upload', component: DocumentuploadComponent },
  { path: 'build-index', component: BuildindexComponent },
];
