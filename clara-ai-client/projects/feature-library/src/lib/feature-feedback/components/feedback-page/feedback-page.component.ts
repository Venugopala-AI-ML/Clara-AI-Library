import { Component, EventEmitter, Input, OnChanges, Output, SimpleChanges } from '@angular/core';
import { ToolsSelectors } from '../../models/feedback-request.model';
import { FeedbackPageService } from '../../services/feedback-page.service';
import { Store } from '@ngrx/store';
import { selectTranslation } from '@kpmgclara-aichat-lib/aichatstore';
import { ClaraAiTranslatePipe } from '@kpmgclara-aichat-lib/aichatservices';
import { Observable } from 'rxjs';

@Component({
  selector: 'lib-feedback-page',
  templateUrl: './feedback-page.component.html',
  styleUrl: './feedback-page.component.scss'
})

export class FeedbackPageComponent implements OnChanges {
  @Input() show: boolean = false;
  @Output() close: EventEmitter<void> = new EventEmitter<void>();
  showFeedbackPage: boolean = true;
  showLoadingSpinner: boolean = false;
  selectedRating: string = '0';
  ratingsList: any = [{ name: '1', value: '1', selected: false }, { name: '2', value: '2', selected: false }, { name: '3', value: '3', selected: false }, { name: '4', value: '4', selected: false }, { name: '5', value: '5', selected: false }];
  feedbackText: string = '';
  ERROR: string = 'error';
  isTextareaMandatory: boolean = false;
  isTextareaHighlighted: boolean = false;
  tools: ToolsSelectors[] = [];
  intialSelection = {}
  selectedTool: string = '';
  appNames: any;
  settingsData: any = null;
  categoriesList: any = [];
  maxCharCount: number = 750;
  feedbackLangData: any = {};


  CUSTOM_FEEDBACK_PLACEHOLDER: string = 'Type custom feedback category';
  remainingCharCount: number = this.maxCharCount;
  translateData$: Observable<any> | undefined;

  constructor(private feedbackPageService: FeedbackPageService, private store: Store, private claraAiTranslatePipe: ClaraAiTranslatePipe) { }

  ngOnInit(): void {
    this.translateData$ = this.store.select(selectTranslation);
    this.translateData$.subscribe((data) => {
      this.feedbackLangData = data;
      this.categoriesList = this.claraAiTranslatePipe.transform('applicationFeedBack.category', data);
      this.fetchappnames();

    });
  }

  ngOnChanges(changes: SimpleChanges): void {
    if (!!changes && !!changes["show"]) {
      this.show = changes["show"]?.currentValue;
      if (this.show) {
      }
    }
  }

  closeFeedbackModal(): void {
    this.showFeedbackPage = false;
    this.close.emit();
  }


  fetchappnames(): void {
    this.tools = this.categoriesList.map((category: any) => {
      return { name: category, value: category, selected: false };
    });
    this.intialSelection = this.tools[0];
    this.selectedTool = this.tools[0]?.value;
  }

  onToolSelectorClick(selectedTool: any): void {
    if (selectedTool?.name) {
      this.selectedTool = selectedTool.value;
    }
  }

  onRatingChange(rating: string): void {
    this.selectedRating = rating;
    this.ratingsList.forEach((ratingObj: any) => {
      ratingObj.selected = ratingObj.value === rating ? true : false;
    });
    this.updateTextareaValidators();
  };

  onSubmitFeedback(): void {
    this.showLoadingSpinner = true;
    const feedBackObj = {
      "Id": this.feedbackPageService.getUUID(),
      "Rating": '' + this.selectedRating,
      "Description": this.feedbackText,
      "Category": this.selectedTool,
    };
    console.log(feedBackObj)

    this.feedbackPageService.addNewFeedack(feedBackObj).subscribe(
      (response) => {
        this.showLoadingSpinner = false;
        console.log(response);
        this.closeFeedbackModal();
      },
      (error) => {
        this.showLoadingSpinner = false;
        console.error('Error ', error);
      }
    );
  }

  isSubmitDisabled(): boolean {
    this.updateTextareaValidators();
    return this.selectedRating === '0' || this.isTextareaHighlighted || this.selectedTool.trim() === '';
  }

  onTextAreaInput(): void {
    this.updateCharCount();
    this.updateTextareaValidators();
  }

  updateCharCount(): void {
    const charCount = this.feedbackText.length;
    this.remainingCharCount = this.maxCharCount - charCount;
  }

  updateTextareaValidators(): void {
    this.isTextareaMandatory = this.selectedRating === '1' || this.selectedRating === '2';
    this.isTextareaHighlighted = (this.isTextareaMandatory && this.feedbackText.trim().length === 0);
  }
}
