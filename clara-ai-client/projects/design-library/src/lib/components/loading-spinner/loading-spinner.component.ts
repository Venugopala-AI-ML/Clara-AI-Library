import { Component, Input } from '@angular/core';

@Component({
  selector: 'lib-loading-spinner',
  templateUrl: './loading-spinner.component.html',
  styleUrls: ['./loading-spinner.component.scss']
})
export class LoadingSpinnerComponent {
  @Input() show: boolean = false;
  @Input() fullLoading: boolean = false;
  @Input() enableBackdrop: boolean = true;
}