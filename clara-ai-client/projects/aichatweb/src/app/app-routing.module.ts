import { NgModule } from '@angular/core';
import { RouterModule, Routes } from '@angular/router';
import { ChatComponent } from './modules/chatai/components/chat/chat.component';
import { CallbackComponent } from './modules/chatai/components/callback/callback.component';

 
const routes: Routes = [
  { path: 'chat', component: ChatComponent }, 
  { path: '', component: CallbackComponent },
  { path: '**', redirectTo: ''}
];

@NgModule({
  imports: [RouterModule.forRoot(routes)],
  exports: [RouterModule]
 
})
export class AppRoutingModule { }
