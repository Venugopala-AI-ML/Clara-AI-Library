import { ComponentFixture, TestBed } from '@angular/core/testing';

import { TierOnePromptComponent } from './tier-one-prompt.component';

describe('TierOnePromptComponent', () => {
  let component: TierOnePromptComponent;
  let fixture: ComponentFixture<TierOnePromptComponent>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [TierOnePromptComponent]
    })
    .compileComponents();

    fixture = TestBed.createComponent(TierOnePromptComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
