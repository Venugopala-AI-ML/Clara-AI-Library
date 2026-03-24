import { TestBed } from '@angular/core/testing';

import { PromptCreateService } from './prompt-create.service';

describe('PromptCreateService', () => {
  let service: PromptCreateService;

  beforeEach(() => {
    TestBed.configureTestingModule({});
    service = TestBed.inject(PromptCreateService);
  });

  it('should be created', () => {
    expect(service).toBeTruthy();
  });
});
