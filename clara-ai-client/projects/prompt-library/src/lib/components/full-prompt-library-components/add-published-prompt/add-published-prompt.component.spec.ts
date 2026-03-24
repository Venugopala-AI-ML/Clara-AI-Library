import { ComponentFixture, TestBed } from '@angular/core/testing';

import { AddPublishedPromptComponent } from './add-published-prompt.component';

describe('AddPublishedPromptComponent', () => {
  let component: AddPublishedPromptComponent;
  let fixture: ComponentFixture<AddPublishedPromptComponent>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [AddPublishedPromptComponent]
    })
    .compileComponents();

    fixture = TestBed.createComponent(AddPublishedPromptComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
