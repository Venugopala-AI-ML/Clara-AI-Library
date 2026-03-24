import { ComponentFixture, TestBed } from '@angular/core/testing';

import { TierTwoPromptComponent } from './tier-two-prompt.component';

describe('TierTwoPromptComponent', () => {
  let component: TierTwoPromptComponent;
  let fixture: ComponentFixture<TierTwoPromptComponent>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [TierTwoPromptComponent]
    })
    .compileComponents();

    fixture = TestBed.createComponent(TierTwoPromptComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
