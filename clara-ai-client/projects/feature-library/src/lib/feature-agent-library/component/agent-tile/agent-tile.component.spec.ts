import { ComponentFixture, TestBed } from '@angular/core/testing';

import { AgentTileComponent } from './agent-tile.component';

describe('AgentTileComponent', () => {
  let component: AgentTileComponent;
  let fixture: ComponentFixture<AgentTileComponent>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [AgentTileComponent]
    })
    .compileComponents();
    
    fixture = TestBed.createComponent(AgentTileComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
