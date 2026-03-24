import { Component, ViewEncapsulation } from '@angular/core';
import { ToasterService, ToasterValue } from '../../services/toaster.service';
import { ToastPositionType } from 'primeng/toast';

@Component({
  selector: 'lib-toaster',
  templateUrl: './toaster.component.html',
  styleUrls: ['./toaster.component.scss']
})
export class ToasterComponent {
  toasterPos: ToastPositionType  = "top-right";
  isFullSize: boolean | undefined = false;
  constructor(private toasterService: ToasterService) { 
    this.toasterService.getToastState().subscribe((toastState: ToasterValue) => {
      this.toasterPos = toastState.position as ToastPositionType;
      this.isFullSize = toastState.fullSize;
    });
  }

}