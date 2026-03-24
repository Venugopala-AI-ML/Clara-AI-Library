import { ComponentFixture, TestBed } from '@angular/core/testing';

import { PromptItemComponent } from './prompt-item.component';

describe('PromptItemComponent', () => {
  let component: PromptItemComponent;
  let fixture: ComponentFixture<PromptItemComponent>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [PromptItemComponent]
    })
    .compileComponents();

    fixture = TestBed.createComponent(PromptItemComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
