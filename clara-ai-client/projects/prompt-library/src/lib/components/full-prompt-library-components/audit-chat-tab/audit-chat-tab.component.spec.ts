import { ComponentFixture, TestBed } from '@angular/core/testing';

import { AuditChatTabComponent } from './audit-chat-tab.component';

describe('AuditChatTabComponent', () => {
  let component: AuditChatTabComponent;
  let fixture: ComponentFixture<AuditChatTabComponent>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [AuditChatTabComponent]
    })
    .compileComponents();

    fixture = TestBed.createComponent(AuditChatTabComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
