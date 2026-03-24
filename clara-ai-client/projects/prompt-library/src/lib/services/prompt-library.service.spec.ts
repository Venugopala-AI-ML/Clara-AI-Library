import { TestBed } from '@angular/core/testing';

import { PromptLibraryService } from './prompt-library.service';

describe('PromptLibraryService', () => {
  let service: PromptLibraryService;

  beforeEach(() => {
    TestBed.configureTestingModule({});
    service = TestBed.inject(PromptLibraryService);
  });

  it('should be created', () => {
    expect(service).toBeTruthy();
  });
});
