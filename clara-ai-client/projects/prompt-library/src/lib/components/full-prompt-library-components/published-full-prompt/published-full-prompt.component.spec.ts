import { ComponentFixture, TestBed } from '@angular/core/testing';

import { PublishedFullPromptComponent } from './published-full-prompt.component';

describe('PublishedFullPromptComponent', () => {
  let component: PublishedFullPromptComponent;
  let fixture: ComponentFixture<PublishedFullPromptComponent>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [PublishedFullPromptComponent]
    })
    .compileComponents();

    fixture = TestBed.createComponent(PublishedFullPromptComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
