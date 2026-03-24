import { ComponentFixture, TestBed } from '@angular/core/testing';

import { AuditChatTextAreaReactiveComponent } from './audit-chat-text-area-reactive.component';

describe('AuditChatTextAreaReactiveComponent', () => {
  let component: AuditChatTextAreaReactiveComponent;
  let fixture: ComponentFixture<AuditChatTextAreaReactiveComponent>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [AuditChatTextAreaReactiveComponent]
    })
    .compileComponents();
    
    fixture = TestBed.createComponent(AuditChatTextAreaReactiveComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
