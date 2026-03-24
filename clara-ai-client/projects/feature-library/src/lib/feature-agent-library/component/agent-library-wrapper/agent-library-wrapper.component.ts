import { Component, ElementRef, EventEmitter, output, Output, Renderer2, ViewChild } from '@angular/core';
import { DomSanitizer, SafeHtml } from '@angular/platform-browser';
import { AgentLibraryDetails, AgentTest, Knowledge } from '../../model/agent-library.model';
import { AgentLibraryService } from '../../services/agent-library.service';
import { NameValue, ToasterService } from '@kpmgclara-aichat-lib/design-library';
import { Store } from '@ngrx/store';
import { loadSettings, loadtranslator, selectAllSettings, selectTranslation } from '@kpmgclara-aichat-lib/aichatstore';
import { ClaraAiTranslatePipe } from '@kpmgclara-aichat-lib/aichatservices';

@Component({
  selector: 'lib-agent-library-wrapper',
  templateUrl: './agent-library-wrapper.component.html',
  styleUrl: './agent-library-wrapper.component.scss'
})
export class AgentLibraryWrapperComponent {
  @Output('agentUse') agentUse = new EventEmitter<AgentLibraryDetails>();
  @Output('viewSkills') viewSkills = new EventEmitter<void>();
  @Output('learnMore') learnMore = new EventEmitter<void>();
  @Output('editAgent') editAgent = new EventEmitter<AgentLibraryDetails>();
  @Output('shareAgent') shareAgent = new EventEmitter<AgentLibraryDetails>();
  @Output('flipAgent') flipAgent = new EventEmitter<AgentLibraryDetails>();
  @Output('testAgent') testAgent = new EventEmitter<AgentTest>();
  @Output('closeTestPreview') closeTestPreview = new EventEmitter<Boolean>();
  @Output('publishAgent') publishAgent = new EventEmitter<AgentTest>();
  @ViewChild('filterBoxRef') filterBoxRef: ElementRef | undefined;
  @ViewChild('filterIconRef') filterIconRef: ElementRef | undefined;

  showFilterBox: boolean = false;
  showCreateAgent: boolean = false;
  filterBoxPosition = { top: '0px', left: '0px' };
  searchText: string = '';
  agentList: AgentLibraryDetails[] = [];
  activeAgentList: AgentLibraryDetails[] = [];
  backupAgentList: AgentLibraryDetails[] = [];

  first: number = 0;
  rows: number = 10;
  SEARCH_AGENT: string = 'Searching for Agents';
  NO_AGENTS_FOUND: string = 'No agents found';
  agent: any;
  agentInfoId: any;
  functionalAreaList: any;
  lenseIcon: string = `<svg width="13" height="13" viewBox="0 0 13 13" fill="none" xmlns="http://www.w3.org/2000/svg">
<path d="M10.2375 10.9958L7.20417 7.9625C6.93333 8.17917 6.62188 8.35069 6.26979 8.47708C5.91771 8.60347 5.54306 8.66667 5.14583 8.66667C4.16181 8.66667 3.32908 8.32596 2.64767 7.64454C1.96589 6.96276 1.625 6.12986 1.625 5.14583C1.625 4.16181 1.96589 3.3289 2.64767 2.64713C3.32908 1.96571 4.16181 1.625 5.14583 1.625C6.12986 1.625 6.96276 1.96571 7.64454 2.64713C8.32596 3.3289 8.66667 4.16181 8.66667 5.14583C8.66667 5.54306 8.60347 5.91771 8.47708 6.26979C8.35069 6.62188 8.17917 6.93333 7.9625 7.20417L11.0094 10.251C11.1087 10.3503 11.1583 10.4722 11.1583 10.6167C11.1583 10.7611 11.1042 10.8875 10.9958 10.9958C10.8965 11.0951 10.7701 11.1448 10.6167 11.1448C10.4632 11.1448 10.3368 11.0951 10.2375 10.9958ZM5.14583 7.58333C5.82292 7.58333 6.39853 7.34644 6.87267 6.87267C7.34644 6.39853 7.58333 5.82292 7.58333 5.14583C7.58333 4.46875 7.34644 3.89314 6.87267 3.419C6.39853 2.94522 5.82292 2.70833 5.14583 2.70833C4.46875 2.70833 3.89314 2.94522 3.419 3.419C2.94522 3.89314 2.70833 4.46875 2.70833 5.14583C2.70833 5.82292 2.94522 6.39853 3.419 6.87267C3.89314 7.34644 4.46875 7.58333 5.14583 7.58333Z" fill="var(--history-tab-icon-color-active)"/>
</svg>`;

  filterIcon: string = `<svg width="24" height="24" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
<path d="M10 18H14V16H10V18ZM3 6V8H21V6H3ZM6 13H18V11H6V13Z" fill="#B2B2B2"/></svg>`;
  agentInfo: AgentLibraryDetails = new AgentLibraryDetails();
  showLoadingSpinner: boolean = false;
  agentAvailabilityList: NameValue[] = [{ name: 'Global', value: 1, selected: false }, { name: 'Individual', value: 2, selected: false }, { name: 'Member Firm', value: 3, selected: false }, { name: 'Engagement Team', value: 4, selected: false }];
  translateData$: any;
  applicationSettings: any = {};
  isSettingsLoaded: boolean = false;
  showCreateAgentButton: boolean = false;
  translateDataTypeScript: any = {};
  customAgentLimit: number = 5;
  isAllSelected: boolean = true;
  availabilityFilter: NameValue[] = [];
  searchFilter: string = '';
  AgentLibraryVisibilityStates:Array<number>=[1,3];
  constructor(private agentLibraryService: AgentLibraryService,
    private sanitizer: DomSanitizer, private renderer: Renderer2, private store: Store, private claraAiTranslatePipe: ClaraAiTranslatePipe, private toasterService: ToasterService) {
    this.hideFilterBoxOnClickOutside();
  }
  limitedACreateAgent: string = '';
  ERROR: string = 'error';
  ngOnInit(): void {
    this.translateData$ = this.store.select(selectTranslation);
    this.translateData$.subscribe((data: any) => {
      this.translateDataTypeScript = this.claraAiTranslatePipe.transform('agentLibrary', data);
      this.limitedACreateAgent = this.translateDataTypeScript.limitedACreateAgent;;
    });
    this.getFunctionalArea();
    //this.store.dispatch(loadSettings());
    //     this.store.dispatch(loadtranslator({ languageName: 'en-US' }));
    //this.store.dispatch(loadTheme());
    // this.translateData$ = this.store.select(selectTranslation);
    //     this.translateData$.subscribe((data:any) => {
    //       console.log('data', data);
    //       //this.categoriesList = this.claraAiTranslatePipe.transform('applicationFeedBack.category', data);
    //     });
    this.store.select(selectAllSettings).subscribe(settingsData => {
      if (settingsData && Object.keys(settingsData).length > 0) {
        this.applicationSettings = settingsData;
        this.showCreateAgentButton = this.applicationSettings?.Agents.allowCreateYourOwnAgent;
        this.customAgentLimit = this.applicationSettings?.Agents.customAgentLimit;
      }
    });
    this.fetchAgents();
    window.addEventListener('resize', this.updateFilterBoxPosition.bind(this));
  }

  hideFilterBoxOnClickOutside(): void {
    this.renderer.listen('window', 'click', (event: Event) => {
      if (this.showFilterBox && this.filterBoxRef && !this.filterBoxRef.nativeElement.contains(event.target)) {
        this.closeFilterBox();
      }
    });
  }
  getFunctionalArea(): any {
    this.agentLibraryService.getFunctionalArea().subscribe(
      (response: any) => {
        this.functionalAreaList = response?.FunctionalArea;
      });
  }

  fetchAgents(): void {
    this.showLoadingSpinner = true;
     

    this.agentLibraryService.getAllAgents(this.AgentLibraryVisibilityStates).subscribe(
      (response) => {
        this.agentList = response.map((agent: any) => {
          return { ...agent, KnowledgeSource: this.extractKnowledgeValues(agent.Knowledge), FunctionalArea: this.extractFunctionalName(agent.FunctionalArea) };
        });
        this.activeAgentList = JSON.parse(JSON.stringify(this.agentList));
        this.showLoadingSpinner = false;
      },
      (error) => {
        this.showLoadingSpinner = false;
        console.log(error);
      }
    );

    // this.agentList = [{
    //   id: "A5361D0D-FDAD-443F-BFA0-6C808CC78FAE",
    //   name: "Financial Statement Analyzer",
    //   tools: "proofread_document, extract_comments",
    //   model: "GPT-4o",
    //   status: "Active",
    //   conversationStarters: "Hi, I can help you check financial statements for grammar, spelling and consistency issues. You can provide the terms you want to be ignored. I can also help extract comments from documents including financial statements. Please let me know how I can help you.",
    //   description: "Checks Financial Statements for spelling, grammar and tabular errors. Extracts human/AI comments into a structured output.",
    //   supportedFileTypes: [
    //     "pdf",
    //     "docx"
    //   ],
    //   showKnowledgeIcon: false,
    //   functionalArea: 'xxx',
    //   availability: 'Individual',

    // },
    // {
    //   id: "08903502-9325-4D7D-A4DA-FDEC08A018AC",
    //   name: "SAP Extraction Assistant",
    //   tools: "search_SAP_knowledge, search_files",
    //   model: "GPT-4o",
    //   status: "Active",
    //   conversationStarters: "Hello! How can I assist you today?",
    //   description: 'Assists members of the SAP COE team by providing self-help on SAP data extraction questions, troubleshooting data extraction issues and known errors, functionality inquires and other support-related topics.',
    //   supportedFileTypes: [
    //     "pdf",
    //     "jpeg",
    //     "png"

    //   ],

    //   showKnowledgeIcon: false,
    //   functionalArea: "xxx",
    //   availability: "Global"
    // }];
  }

  extractKnowledgeValues(inputArray: Knowledge[]): string[] {
    let result: string[] = [];
    inputArray?.forEach(item => {
      item.value?.forEach(value => {
        if (item.key === 'FileUpload') {
          result = [...result, value.FileName];
        } else {
          result = [...result, value.Url];
        }
      });
    });

    return result;
  }
  extractFunctionalName(functionalID: number) {
    var result: string = '';
    if (!this.functionalAreaList || this.functionalAreaList.length === 0 || functionalID === 0 || functionalID === null) {
      return result;
    }
    this.functionalAreaList?.forEach((item: any) => {
      if (item.Id === functionalID) {
        result = item.Name;
      }
    });

    return result;
  }

  updateFilterBoxPosition(): void {
    if (this.showFilterBox) {
      const target = document.querySelector('.agent-filter') as HTMLElement;
      if (target) {
        const rect = target.getBoundingClientRect();
        this.filterBoxPosition = {
          top: `${rect.bottom}px`,
          left: `${rect.left}px`
        };
      }
    }
  }

  onAgentUseClick(agent: AgentLibraryDetails) {
    this.closeFilterBox();
    this.agentUse.emit(agent);
  }
  getSanitizedSvg(svgCode: string): SafeHtml {
    return this.sanitizer.bypassSecurityTrustHtml(svgCode);
  }



  toggleFilterBox(event: MouseEvent): void {
    event.stopPropagation(); // Prevent the click event from propagating to the document
    this.showFilterBox = !this.showFilterBox;
    if (this.showFilterBox) {
      const target = event.target as HTMLElement;
      const rect = target.getBoundingClientRect();
      this.filterBoxPosition = {
        top: `${rect.bottom}px`,
        left: `${rect.left}px`
      };
    }
  }
  
  filterAgents(text: string): void {
    this.searchText = text;
    this.searchFilter = text;
    this.activeAgentList = this.agentList.filter(agent => {
      const matchesSearchText = text ? agent.Name.toLowerCase().includes(text.toLowerCase()) : true;
      let matchesAvailability = !this.availabilityFilter?.length ? true : this.availabilityFilter.some(filter => filter.selected && filter.value === agent.Availability);
      if(this.availabilityFilter.every(element=>element.selected==false)){
        matchesAvailability=true;
      }
      return matchesSearchText && matchesAvailability;
    });
  }

  onAgentFilterChange(items: NameValue[]): void {
    this.availabilityFilter = items;
    this.isAllSelected = items.every(item => item.selected);
    this.filterAgents(this.searchFilter);
  }

  closeFilterBox(): void {
    this.showFilterBox = false;
  }

  onAgentLearnMore(): void {
    this.closeFilterBox();
  }

  onAgentViewSkills(): void {
    this.closeFilterBox();
  }

  onEditAgentClick(agent: AgentLibraryDetails): void {
    this.closeFilterBox();
    this.showCreateAgent = true;
    this.agentInfoId = agent.Id;
    this.editAgent.emit(agent);
  }

  onFlipAgentClick(agent: AgentLibraryDetails): void {
    this.closeFilterBox();
    this.flipAgent.emit(agent);
  }

  onShareAgentClick(agent: AgentLibraryDetails): void {
    this.closeFilterBox();
    this.shareAgent.emit(agent);
  }

  onCreateAgent(): void {
    const individualAvailabilityValue = this.agentAvailabilityList.find(x => x.value === 2)?.value;
    const individualCount = this.agentList.filter(item => item.Availability === individualAvailabilityValue).length;
    if (individualCount < this.customAgentLimit) {
      this.showCreateAgent = true;
      this.agentInfoId = null;
    }
    else {
      this.showToaster(this.ERROR, this.limitedACreateAgent);
    }
  }
  onPublishAgent(agent: AgentTest): void {
    this.publishAgent.emit(agent);
    this.closeTestPreview.emit(true);
    console.log('publishAgent:', this.closeTestPreview);
    this.fetchAgents();
  }

  onTestAgent(agent: AgentTest): void {
    this.testAgent.emit(agent);
  }
  closeCreateAgent(closeEvent: any) {
    this.showCreateAgent = closeEvent;
    this.closeTestPreview.emit(true);
    console.log('closeCreateAgent', this.closeTestPreview);
    this.fetchAgents();
    this.searchText  = "";
  }

  closeDeleteAgentConfirmation(closeEvent: any) {
    this.fetchAgents();
  }

  showToaster(severity: string = 'error', message: string = '', position: string = 'top-left', life: number = 5000) {
    this.toasterService.showToast({
      title: '',
      message: message,
      severity: severity,
      life: life,
      sticky: false,
      position: position,
      fullSize: true,
    });
  }

}
