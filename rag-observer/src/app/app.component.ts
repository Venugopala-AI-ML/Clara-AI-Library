import { Component } from '@angular/core';
import { RouterOutlet, RouterLink } from '@angular/router';
import { DividerModule } from 'primeng/divider';
@Component({
  selector: 'app-root',
  imports: [RouterOutlet, RouterLink, DividerModule],
  templateUrl: './app.component.html',
  styleUrl: './app.component.css',
})
export class AppComponent {
  title = 'rag-observer';
}
