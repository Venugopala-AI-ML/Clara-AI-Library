import { TestBed } from '@angular/core/testing';

import { AgentLibraryService } from './agent-library.service';

describe('AgentLibraryService', () => {
  let service: AgentLibraryService;

  beforeEach(() => {
    TestBed.configureTestingModule({});
    service = TestBed.inject(AgentLibraryService);
  });

  it('should be created', () => {
    expect(service).toBeTruthy();
  });
});
