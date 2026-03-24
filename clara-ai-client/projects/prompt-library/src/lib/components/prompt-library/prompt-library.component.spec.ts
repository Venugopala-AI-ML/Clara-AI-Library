import { ComponentFixture, TestBed } from '@angular/core/testing';

import { PromptLibraryComponent } from './prompt-library.component';

describe('PromptLibraryComponent', () => {
  let component: PromptLibraryComponent;
  let fixture: ComponentFixture<PromptLibraryComponent>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [PromptLibraryComponent]
    })
    .compileComponents();

    fixture = TestBed.createComponent(PromptLibraryComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
