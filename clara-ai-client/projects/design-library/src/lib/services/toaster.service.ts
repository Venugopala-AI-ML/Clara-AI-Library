import { Injectable } from '@angular/core';
import { MessageService } from 'primeng/api';
import { ToastPositionType } from 'primeng/toast';
import { BehaviorSubject, Observable } from 'rxjs';

export class ToasterValue {
  title?: string;
  message?: string;
  severity?: string;
  life?: number;
  sticky?: boolean;
  position?: string;
  iconAvailability?: boolean;
  fullSize?: boolean;
  constructor() {
    this.title = "";
    this.message = "";
    this.severity = "info";
    this.life = 3000;
    this.sticky = false;
    this.position = "top-right";
    this.iconAvailability = true;
    this.fullSize = true;
  }
}

@Injectable({
  providedIn: 'root'
})

export class ToasterService {
  private defaultToast: ToasterValue = {
    title: "",
    message: "",
    severity: "",
    life: 3000,
    sticky: false,
    position: "top-left",
    iconAvailability: true,
    fullSize: true
  };
  private positionSubject = new BehaviorSubject<ToasterValue>(new ToasterValue());

  constructor(private messageService: MessageService) { }

  showToast(toast: ToasterValue) {
    this.defaultToast = { ...this.defaultToast, ...toast };
    this.setToastState(this.defaultToast);
    this.messageService.add({
      severity: this.defaultToast.severity,
      summary: this.defaultToast.title,
      detail: this.defaultToast.message,
      key: 'tl',
      life: this.defaultToast.life,
    });
  }
  setToastState(state: ToasterValue) {
    this.positionSubject.next(state);
  }
  getToastState(): Observable<ToasterValue> {
    return this.positionSubject;
  }
}