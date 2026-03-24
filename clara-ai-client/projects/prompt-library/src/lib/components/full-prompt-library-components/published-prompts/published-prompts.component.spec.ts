import { ComponentFixture, TestBed } from '@angular/core/testing';

import { PublishedPromptsComponent } from './published-prompts.component';

describe('PublishedPromptsComponent', () => {
  let component: PublishedPromptsComponent;
  let fixture: ComponentFixture<PublishedPromptsComponent>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [PublishedPromptsComponent]
    })
    .compileComponents();

    fixture = TestBed.createComponent(PublishedPromptsComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
