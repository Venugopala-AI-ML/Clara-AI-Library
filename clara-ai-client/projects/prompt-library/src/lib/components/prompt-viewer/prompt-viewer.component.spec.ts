import { ComponentFixture, TestBed } from '@angular/core/testing';

import { PromptViewerComponent } from './prompt-viewer.component';

describe('PromptViewerComponent', () => {
  let component: PromptViewerComponent;
  let fixture: ComponentFixture<PromptViewerComponent>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [PromptViewerComponent]
    })
    .compileComponents();

    fixture = TestBed.createComponent(PromptViewerComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
