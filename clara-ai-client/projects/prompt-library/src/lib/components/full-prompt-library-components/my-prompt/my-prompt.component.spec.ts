import { ComponentFixture, TestBed } from '@angular/core/testing';

import { MyPromptComponent } from './my-prompt.component';

describe('MyPromptComponent', () => {
  let component: MyPromptComponent;
  let fixture: ComponentFixture<MyPromptComponent>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [MyPromptComponent]
    })
    .compileComponents();

    fixture = TestBed.createComponent(MyPromptComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
