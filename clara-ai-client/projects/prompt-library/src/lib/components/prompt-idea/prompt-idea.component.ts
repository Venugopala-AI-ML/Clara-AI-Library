import { Component, Input, OnInit } from '@angular/core';
// import { NameValue } from '@kpmgclara-aichat-lib/design-library';
import { NameValue } from '../../shared/models/name-value.model';
import { PromptLibraryService } from '../../services/prompt-library.service';
import { PromptCreateService } from '../../services/prompt-create.service';
import { Store } from '@ngrx/store';
import { ClaraAiTranslatePipe } from '@kpmgclara-aichat-lib/aichatservices';
import { Observable } from 'rxjs';
import { selectTranslation } from '@kpmgclara-aichat-lib/aichatstore';

@Component({
  selector: 'lib-prompt-idea',
  templateUrl: './prompt-idea.component.html',
  styleUrl: './prompt-idea.component.scss'
})
export class PromptIdeaComponent implements OnInit {
  standardSetters: NameValue[] = [];
  conversationStyles: NameValue[] = [];
  promptModel: NameValue[] = [];
  personaList: NameValue[] = [];
  backupPersonaList: NameValue[] = [];
  promptText: string = "";
  sessionId: string = '';
  comments: string = "";
  // promptLibrary: any = {
  //   "PrecisionQA": "PrecisionQA",
  //   "Focused": "Focused",
  //   "Balanced": "Balanced",
  //   "Creative": "Creative",
  //   "kcwScreen": "KCW Screen",
  //   "standardSetter": "Standard Setter",
  //   "kcwPlaceholder": "What KCW screen is related to?",
  //   "primaryCaetgoryPlaceholder": "Does your prompt align to a categoru of prompts?",
  //   "promptPurposePlaceholder": "What is the purpose of your prompt?",
  //   "promptPurpose": "Prompt Purpose",
  //   "primaryCategory": "Primary Category",
  //   "prompt": "Prompt",
  //   "settings": "Settings",
  //   "conversationStyle": "Conversation Style :",
  //   "model": "Model :",
  //   "persona": "Persona",
  // };
  personaValues: any[] = [];
  personaDescriptionText: string = "";
  kcwScreenText: string = "";
  promptPurpose: string = "";
  primaryCategory: string = "";
  showLoadingSpinner: boolean = false;
  translateData$: Observable<any> | undefined;
  language: string = '';
  standardSetterKey: string = "";
  promptIdeaKCWLimit: number = 50;
  promptIdeaPromptPurposeLimit: number = 150;
  promptIdeaPrimaryCategoryLimit: number = 50;
  promptIdeaPromptLimit: number = 100000;
  promptCommentsLimit: number = 500;
  conversationStyleOption:NameValue[]=[];
  reasoningEfforOption:NameValue[]=[];
  promptModelResponse:any;
  reasonModel:boolean=false;
  maxWidth:string='100%';
  @Input() promptSettings: any = {};
  @Input() applicationSettings:any;
  constructor(private promptLibraryService: PromptLibraryService,
    private promptCreateService: PromptCreateService,
    private store: Store, private claraAiTranslatePipe: ClaraAiTranslatePipe) { }

  ngOnInit(): void {
    this.setSupportLLModels();
    this.setStandardSetters();
    this.getConversationStyles();
    // this.setPersona();
    this.translateData$ = this.store.select(selectTranslation);
    this.translateData$.subscribe((data: any) => {
      let translatedText = this.claraAiTranslatePipe.transform('header.headerAppText', data);
      //  console.log('header.headerAppText: ', translatedText, data);

    });
    this.promptIdeaKCWLimit = this.promptSettings.promptIdeaKCWLimit;
    this.promptIdeaPromptPurposeLimit = this.promptSettings.promptIdeaPromptPurposeLimit;
    this.promptIdeaPrimaryCategoryLimit = this.promptSettings.promptIdeaPrimaryCategoryLimit;
    this.promptIdeaPromptLimit = this.promptSettings.promptIdeaPromptLimit;
  }

  setStandardSetters() {
    this.showLoadingSpinner = true;

    this.applicationSettings.promptLibrary.promptIdeaStandardSetterOptions.forEach((option:any)=>{
       this.standardSetters.push({ name: option, value: option, selected: false });
    });
     this.standardSetters.push({ name: "NONE", value: "NONE", selected: false });



    // { name: this.promptLibrary.PCAOB, value: this.promptLibrary.PCAOB, selected: false },
    // { name: this.promptLibrary.NONE, value: this.promptLibrary.NONE, selected: false }

    // this.promptLibraryService.standardSetter.forEach((element: any) => {
    //   this.standardSetters.push({ name: element, value: element, selected: false })
    // });
  }
  getConversationStyles() {
   this.applicationSettings.conversationStyleOptions.forEach((element: any) => {
          this.conversationStyleOption.push({ name: element.DisplayValue, value: element.key, selected: element.isChecked })
        });
    this.applicationSettings.reasoingEffortOptions.forEach((element: any) => {
          this.reasoningEfforOption.push({ name: element.DisplayValue, value: element.key, selected: element.isChecked })
        });
        // console.log(this.reasoningEfforOption)
  }
  setConversationStyles() {
    // console.log(this.promptModelResponse);
    this.reasonModel=false;
    this.promptModelResponse.forEach((element:any) => {
      if(element.ResourceId==this.promptModel.find(item => item.selected)?.value){
        this.reasonModel=element.IsReasoningModel;
      }
    });
    // console.log(reasonModel)
    this.reasonModel?this.conversationStyles=JSON.parse(JSON.stringify(this.reasoningEfforOption)):this.conversationStyles=JSON.parse(JSON.stringify(this.conversationStyleOption));


  }
  statusConversationChange(option: any) {
    this.conversationStyles.forEach((element: any) => {
      element.value == option ? element.selected = element.selected = true : element.selected = false
    });
  }
  statusModelChange(option: any) {
    this.promptModel.forEach((element: any) => {
      element.value == option ? element.selected = element.selected = true : element.selected = false
    }

    );
    this.setConversationStyles();
  }
  statusSetterChange(option: any) {
    this.standardSetters.forEach((element: any) => {
      element.value == option.value ? element.selected = true : element.selected = false;
    }
    );
  }

  personaChange(option: any) {
    // console.log(option)
    this.personaList.forEach((element: any) => {
      element.value == option.value ? element.selected = true : element.selected = false;
    });
    // console.log(this.personaList)
  }
  setPersona() {
    this.showLoadingSpinner = true;
    this.promptCreateService.getPersona().subscribe(
      (response: any) => {
        this.showLoadingSpinner = false;
        response.forEach((element: any) => {
          this.personaList.push({ name: element.Name, value: element.ID, selected: false })
        });
        this.backupPersonaList = JSON.parse(JSON.stringify(this.personaList))
      },
      (error: any) => {
        this.showLoadingSpinner = false;
      }
    );
    this.personaValues = [];
    this.personaDescriptionText = "";

  }

  setSupportLLModels() {
    this.showLoadingSpinner = true;
    this.promptModel=[]
    this.promptCreateService.getSupportLLM().subscribe(
      (response: any) => {

        this.showLoadingSpinner = false;
        this.promptModelResponse=response;
        response.forEach((element: any) => {
          this.promptModel.push({ name: element.Name, value: element.ResourceId, selected: element.IsDefault })
        });
         this.setConversationStyles();
        // console.log(response)
      },
      (error: any) => {
        this.showLoadingSpinner = false;
      }
    );



  }
  reset() {
    this.personaList = [];
    this.kcwScreenText = "";
    this.promptPurpose = "";
    this.primaryCategory = "";
    this.promptText = "";
    this.comments ="";
    // this.promptModel.forEach((element: any) => element.selected = false);
    // setTimeout(
    //   ()=>{this.personaList=JSON.parse(JSON.stringify(this.backupPersonaList))},1)
    // this.personaList=JSON.parse(JSON.stringify(this.backupPersonaList));

    this.standardSetters.forEach((element: any) => element.selected = false);
    this.setSupportLLModels();

    // this.conversationStyles.forEach((element: any) => element.selected = false);


  }
  enableSubmit() {
    /*  if(this.kcwScreenText!="" && this.promptPurpose != ""&&
        this.primaryCategory != "" && this.promptText != "" &&  !(this.standardSetters.every(item => item.selected === false))
        &&  !(this.conversationStyles.every(item => item.selected === false))
        //  &&  !(this.personaList.every(item => item.selected === false))
        &&  !(this.promptModel.every(item => item.selected === false)) )
      {
      return false;
        }else{
          return true;
        }*/
    if (this.promptPurpose.trim() != "" && this.promptText.trim() != "" && !(this.standardSetters.every(item => item.selected === false))
      //&& !(this.conversationStyles.every(item => item.selected === false))
      //  &&  !(this.personaList.every(item => item.selected === false))
      // && !(this.promptModel.every(item => item.selected === false))
    ) {
      return false;
    } else {
      return true;
    }

  }
  submitPromptIdea() {
    this.showLoadingSpinner = true;
    var temp: any = {};
    temp.PromptPurpose = this.promptPurpose;
    temp.PrimaryCategory = this.primaryCategory;
    temp.KCWScreen = this.kcwScreenText;
    temp.Shortprompt = this.promptText;
    temp.ConversationStyleId = this.conversationStyles.find(item => item.selected)?.value;
    temp.Model = this.promptModel.find(item => item.selected)?.value;
    temp.PersonaId = this.personaList.find(item => item.selected)?.value;
    temp.StandardSetter = this.standardSetters.filter(item => item.selected).map(item => item.value);
    temp.ReasoningEffort = this.conversationStyles.filter(item => item.selected).map(item => item.value);


    var payload: any = {

      "Id": "",
      "IsActive": true,
      "CreatedOn": "0001-01-01T00:00:00",
      "ModifiedOn": "0001-01-01T00:00:00",
      "CreatedBy": "",
      "ModifiedBy": "",
      "Name": "Prompt Ideas",
      "Description": "This is the json data for prompt creation",
      "Properties": {
        "PromptIdentifierId": "T2-102",
        "PromptType": "PromptIdea",
        "PromptTier": "",
        "SortOrder": "79",
        "CategoryId": "",
        "Category": "Prompt Improver",
        "SubCategory": "0",
        "ExamplePrompt": "",
        // "Shortprompt": <Prompt>,
        "LongPrompt": "This is the json data for prompt creation.",
        "UpdatedPrompt": "",
        "DatasourceId": "",
        "Ranking": "0",
        "PostiveCount": "",
        "NegativeCount": "",
        "StatusId": "1",
        "PublishTypeId": "",
        "ConversationTemperature": "0.3",
        "PromptPurpose": this.promptPurpose,
        "PrimaryCategory": this.primaryCategory,
        "KCWScreen": this.kcwScreenText,
        "Shortprompt": this.promptText,
        "ConversationStyleId":  this.reasonModel?"":this.conversationStyles.find(item => item.selected)?.value,
        "Model": this.promptModel.find(item => item.selected)?.value,
        "PersonaId": "",
        "StandardSetter": this.standardSetters.filter(item => item.selected).map(item => item.value),
        "ReasoningEffort": this.reasonModel?this.conversationStyles.find(item => item.selected)?.value:"",
        "Comments":this.comments,
      },
      "Tags": [
        {
          "Key": "",
          "Value": [""]
        }],
      "ValidationMessage": "",

    }


    this.promptCreateService.getSendPrompts(payload).subscribe({
      next: (sessionId) => {
        this.sessionId = sessionId;
        payload.Id = sessionId
        this.promptCreateService.savePromptIdea(payload).subscribe({
          next: (response) => {
            this.reset();
            this.showLoadingSpinner = false;
            // console.log(response)

          },
          error: (error) => {
            this.showLoadingSpinner = false;
          }
        })
      }
    })
    // this.promptCreateService.savePromptIdea(payload).subscribe(
    //   (response: any) => {

    //     this.showLoadingSpinner = false;
    //     console.log(response)
    //   },
    //   (error: any) => {
    //     this.showLoadingSpinner = false;
    //   }
    // );    
  }

}
