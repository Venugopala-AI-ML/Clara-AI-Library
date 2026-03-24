import { Component, OnInit, Input, Output, EventEmitter } from '@angular/core';

export interface BreadCrumb{
  label:string;
  value?:string;
  url?:string;
  isAction?:boolean;
}

@Component({
  selector: 'lib-breadcrumbs',
  templateUrl: './breadcrumbs.component.html',
  styleUrl: './breadcrumbs.component.scss'
})
export class BreadcrumbsComponent {


  @Input() breadcrumbs:BreadCrumb [] = [];
  @Input() background: String = "#FFFFFF"
  @Output() action = new EventEmitter<any>();

  // constructor(private router: Router, public iconRenderService: IconRenderService,) { }

  navigate(breadcrumb :BreadCrumb) {
    if(breadcrumb.isAction)
     this.action.emit(breadcrumb)


  }
  renderIcon(icon: string) {
    // return this.iconRenderService.renderLocalIcon(icon);
  }
}
