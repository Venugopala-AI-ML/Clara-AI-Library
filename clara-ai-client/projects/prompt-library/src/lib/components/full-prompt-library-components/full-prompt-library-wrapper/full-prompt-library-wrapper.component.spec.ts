import { ComponentFixture, TestBed } from '@angular/core/testing';

import { FullPromptLibraryWrapperComponent } from './full-prompt-library-wrapper.component';

describe('FullPromptLibraryWrapperComponent', () => {
  let component: FullPromptLibraryWrapperComponent;
  let fixture: ComponentFixture<FullPromptLibraryWrapperComponent>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [FullPromptLibraryWrapperComponent]
    })
    .compileComponents();

    fixture = TestBed.createComponent(FullPromptLibraryWrapperComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
