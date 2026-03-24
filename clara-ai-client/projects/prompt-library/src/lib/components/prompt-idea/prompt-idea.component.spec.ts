import { ComponentFixture, TestBed } from '@angular/core/testing';

import { PromptIdeaComponent } from './prompt-idea.component';

describe('PromptIdeaComponent', () => {
  let component: PromptIdeaComponent;
  let fixture: ComponentFixture<PromptIdeaComponent>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [PromptIdeaComponent]
    })
    .compileComponents();

    fixture = TestBed.createComponent(PromptIdeaComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
