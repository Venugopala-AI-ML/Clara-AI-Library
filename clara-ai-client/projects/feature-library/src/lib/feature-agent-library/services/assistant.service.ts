import { Injectable } from '@angular/core';
import { Observable, Subject } from 'rxjs';
import { ChatAssistant } from '../model/chat-assistant.model';

@Injectable({
  providedIn: 'root'
})
export class AssistantService {
  private assistants: ChatAssistant[] = [];
  private readonly activeChatAssistant$ = new Subject<ChatAssistant>();


  constructor() { }

  setAssistants(assistants: ChatAssistant[]): void {
    this.assistants = assistants;
  }

  getassistantNameById(id: string): string | undefined {
    const assistant = this.assistants.find((assistant) => assistant.id === id);
    return assistant ? assistant.name : undefined;
  }

  getActiveAssistant(): Observable<ChatAssistant> {
    return this.activeChatAssistant$;
  }

  setActiveAssistant(currentChatAssistant:ChatAssistant): void {
    return this.activeChatAssistant$.next(currentChatAssistant);
  }



}
