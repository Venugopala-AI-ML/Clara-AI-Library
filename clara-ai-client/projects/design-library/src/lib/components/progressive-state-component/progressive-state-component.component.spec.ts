import { ComponentFixture, TestBed } from '@angular/core/testing';

import { ProgressiveStateComponentComponent } from './progressive-state-component.component';

describe('ProgressiveStateComponentComponent', () => {
  let component: ProgressiveStateComponentComponent;
  let fixture: ComponentFixture<ProgressiveStateComponentComponent>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [ProgressiveStateComponentComponent]
    })
    .compileComponents();

    fixture = TestBed.createComponent(ProgressiveStateComponentComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
