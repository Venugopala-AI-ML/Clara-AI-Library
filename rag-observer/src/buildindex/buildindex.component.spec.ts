import { ComponentFixture, TestBed } from '@angular/core/testing';

import { BuildindexComponent } from './buildindex.component';

describe('BuildindexComponent', () => {
  let component: BuildindexComponent;
  let fixture: ComponentFixture<BuildindexComponent>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [BuildindexComponent]
    })
    .compileComponents();

    fixture = TestBed.createComponent(BuildindexComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
