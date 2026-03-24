import { Component, Input } from '@angular/core';

@Component({
  selector: 'lib-progressive-state-component',
  templateUrl: './progressive-state-component.component.html',
  styleUrls: ['./progressive-state-component.component.scss']
})
export class ProgressiveStateComponent {
  @Input() state: number = 1;
}