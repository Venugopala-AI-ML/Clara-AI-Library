import { Component, Output, EventEmitter} from '@angular/core';

@Component({
  selector: 'app-authentication',
  templateUrl: './authentication.component.html',
  styleUrl: './authentication.component.css'
})
export class AuthenticationComponent {
  
  @Output() ActionSubmit: EventEmitter<string> = new EventEmitter<string>();


  submit(){
    let userid = document.getElementById('aichat-auth-userId') as HTMLInputElement;
    this.ActionSubmit.emit(userid?.value?.toString());
  }

}
