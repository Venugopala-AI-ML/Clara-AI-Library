import { Component, EventEmitter, Output } from '@angular/core';
import { PromptLibraryService } from '../../../services/prompt-library.service';

@Component({
  selector: 'lib-published-prompts',
  templateUrl: './published-prompts.component.html',
  styleUrl: './published-prompts.component.css'
})
export class PublishedPromptsComponent {
  @Output() close: EventEmitter<boolean> = new EventEmitter<boolean>();
  selectedTier: string = 'tier1';
  publishedPromptSearchText: string = ''
  constructor(private promptLibraryService: PromptLibraryService) {}
  tierList: any = [{ name: 'Tier 1 - Audit Quality', value: 'tier1', selected: true },
     { name: 'Tier 2 - Audit Efficiency', value: 'tier2', selected: false }]

  ngOnInit(){
    this.fetchPublishedPromptList();
  }
    fetchPublishedPromptList() {
    //  this.showLoadingSpinner = true;
    this.promptLibraryService.getPublishedPrompts().subscribe(
        (response) => {
            // 
            console.log(response);
        },
        // (error) => {
        //     this.showLoadingSpinner = false;
        //     // Handle error scenario here, e.g., display an error message to the user
        // }
    );

}
  onTierClick(tierType: string) {
    this.selectedTier = tierType;
  }
  onTierOneTableClose(closeEvent: boolean): void {
    this.goBackToChat();
  }

  onTierTwoTableClose(closeEvent: boolean): void {
    this.goBackToChat();
  }

  goBackToChat(): void {
    this.close.emit(true);
  }
  onTierChange(rating: string): void {
    console.log(rating)
    this.selectedTier = rating;
     this.tierList.forEach((tier: any) => {
      tier.selected = tier.value === rating ? true : false;
     });
    // this.updateTextareaValidators();
  };
}
