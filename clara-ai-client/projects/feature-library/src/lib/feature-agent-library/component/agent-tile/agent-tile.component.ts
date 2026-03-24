import { Component, EventEmitter, Input, Output } from '@angular/core';
import { DomSanitizer, SafeHtml } from '@angular/platform-browser';
import { AgentLibraryDetails } from '../../model/agent-library.model';
import { NameValue } from '@kpmgclara-aichat-lib/design-library';

import { selectTranslation } from '@kpmgclara-aichat-lib/aichatstore';
import { ClaraAiTranslatePipe } from '@kpmgclara-aichat-lib/aichatservices';
import { Store } from '@ngrx/store';
import { AgentStatus } from '../../model/create-agent.model';
import { AgentLibraryService } from '../../services/agent-library.service';

@Component({
  selector: 'agent-tile',
  templateUrl: './agent-tile.component.html',
  styleUrl: './agent-tile.component.scss'
})
export class AgentTileComponent {

  @Output('editAgent') editAgent = new EventEmitter<AgentLibraryDetails>();
  @Output('shareAgent') shareAgent = new EventEmitter<AgentLibraryDetails>();
  @Output('flipAgent') flipAgent = new EventEmitter<AgentLibraryDetails>();
  @Output('useClick') useClick = new EventEmitter<AgentLibraryDetails>();
  @Output('learnMore') learnMore = new EventEmitter<void>();
  @Output('viewSkills') viewSkills = new EventEmitter<void>();
  @Output() close: EventEmitter<boolean> = new EventEmitter<boolean>();
  @Input('agentInfo') agentInfo: AgentLibraryDetails = new AgentLibraryDetails();
  @Input('availabilityList') availabilityList: NameValue[] = [];
  showKnowledgePopUp: boolean = false;
  showAgentLibraryPopUp: boolean = false;
  frontSide: boolean = true;
  CREATE_YOUR_OWN: string = 'Create your own';
  SEARCH_AGENT: string = 'Searching for Agents';
  USE: string = 'Use';
  NO_AGENTS_FOUND: string = 'No agents found';
  VIEW_SKILLS: string = 'View Skills';
  FLIP: string = 'Flip';
  EDIT_PROMPT: string = 'Edit prompt';
  REMINDER_LINK: string = 'https://kpmgus.sharepoint.com/sites/US-OI-BUS-RM/DRMPL/US_Data_Classifications_Standard.pdf';
  pencil: string = `<svg width="25" height="24" viewBox="0 0 25 24" fill="none" xmlns="http://www.w3.org/2000/svg">
<path opacity="0.3" d="M5.5 18.0795V18.9995H6.42L15.48 9.93953L14.56 9.01953L5.5 18.0795Z" fill="var(--history-tab-icon-color-active)"/>
<path d="M21.21 7.04C21.6 6.65 21.6 6.02 21.21 5.63L18.87 3.29C18.67 3.09 18.42 3 18.16 3C17.9 3 17.65 3.1 17.46 3.29L15.63 5.12L19.38 8.87L21.21 7.04ZM3.5 17.25V21H7.25L18.31 9.94L14.56 6.19L3.5 17.25ZM6.42 19H5.5V18.08L14.56 9.02L15.48 9.94L6.42 19Z" fill="#1E49E2"/>
</svg>`;
  share: string = `<svg width="25" height="24" viewBox="0 0 25 24" fill="none" xmlns="http://www.w3.org/2000/svg">
<path d="M18.5 16.08C17.74 16.08 17.06 16.38 16.54 16.85L9.41 12.7C9.46 12.47 9.5 12.24 9.5 12C9.5 11.76 9.46 11.53 9.41 11.3L16.46 7.19C17 7.69 17.71 8 18.5 8C20.16 8 21.5 6.66 21.5 5C21.5 3.34 20.16 2 18.5 2C16.84 2 15.5 3.34 15.5 5C15.5 5.24 15.54 5.47 15.59 5.7L8.54 9.81C8 9.31 7.29 9 6.5 9C4.84 9 3.5 10.34 3.5 12C3.5 13.66 4.84 15 6.5 15C7.29 15 8 14.69 8.54 14.19L15.66 18.35C15.61 18.56 15.58 18.78 15.58 19C15.58 20.61 16.89 21.92 18.5 21.92C20.11 21.92 21.42 20.61 21.42 19C21.42 17.39 20.11 16.08 18.5 16.08ZM18.5 4C19.05 4 19.5 4.45 19.5 5C19.5 5.55 19.05 6 18.5 6C17.95 6 17.5 5.55 17.5 5C17.5 4.45 17.95 4 18.5 4ZM6.5 13C5.95 13 5.5 12.55 5.5 12C5.5 11.45 5.95 11 6.5 11C7.05 11 7.5 11.45 7.5 12C7.5 12.55 7.05 13 6.5 13ZM18.5 20.02C17.95 20.02 17.5 19.57 17.5 19.02C17.5 18.47 17.95 18.02 18.5 18.02C19.05 18.02 19.5 18.47 19.5 19.02C19.5 19.57 19.05 20.02 18.5 20.02Z" fill="var(--history-tab-icon-color-active)"/>
</svg>`;
  flipGrey: string = `<svg width="21" height="20" viewBox="0 0 21 20" fill="none" xmlns="http://www.w3.org/2000/svg">
<path d="M4.74967 13.3747C4.44412 12.8469 4.21495 12.3052 4.06217 11.7497C3.9094 11.1941 3.83301 10.6247 3.83301 10.0413C3.83301 8.18023 4.47884 6.5969 5.77051 5.29134C7.06217 3.98579 8.63856 3.33301 10.4997 3.33301H10.6455L9.31217 1.99967L10.4788 0.833008L13.8122 4.16634L10.4788 7.49967L9.31217 6.33301L10.6455 4.99967H10.4997C9.11079 4.99967 7.93023 5.48926 6.95801 6.46842C5.98579 7.44759 5.49967 8.63856 5.49967 10.0413C5.49967 10.4025 5.54134 10.7566 5.62467 11.1038C5.70801 11.4511 5.83301 11.7913 5.99967 12.1247L4.74967 13.3747ZM10.5205 19.1663L7.18717 15.833L10.5205 12.4997L11.6872 13.6663L10.3538 14.9997H10.4997C11.8886 14.9997 13.0691 14.5101 14.0413 13.5309C15.0136 12.5518 15.4997 11.3608 15.4997 9.95801C15.4997 9.5969 15.458 9.24273 15.3747 8.89551C15.2913 8.54829 15.1663 8.20801 14.9997 7.87467L16.2497 6.62467C16.5552 7.15245 16.7844 7.69412 16.9372 8.24967C17.09 8.80523 17.1663 9.37467 17.1663 9.95801C17.1663 11.8191 16.5205 13.4025 15.2288 14.708C13.9372 16.0136 12.3608 16.6663 10.4997 16.6663H10.3538L11.6872 17.9997L10.5205 19.1663Z" fill="#B2B2B2"/>
</svg>
`;

  flip: string = `<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none">
<mask id="mask0_4677_11923" style="mask-type:alpha" maskUnits="userSpaceOnUse" x="0" y="0" width="24" height="24">
<rect width="24" heigh =t="24" fill="#D9D9D9"/>
</mask>
<g mask="url(#mask0_4677_11923)">
<path d="M5.1 16.05C4.73333 15.4167 4.45833 14.7667 4.275 14.1C4.09167 13.4333 4 12.75 4 12.05C4 9.81667 4.775 7.91667 6.325 6.35C7.875 4.78333 9.76667 4 12 4H12.175L10.575 2.4L11.975 1L15.975 5L11.975 9L10.575 7.6L12.175 6H12C10.3333 6 8.91667 6.5875 7.75 7.7625C6.58333 8.9375 6 10.3667 6 12.05C6 12.4833 6.05 12.9083 6.15 13.325C6.25 13.7417 6.4 14.15 6.6 14.55L5.1 16.05ZM12.025 23L8.025 19L12.025 15L13.425 16.4L11.825 18H12C13.6667 18 15.0833 17.4125 16.25 16.2375C17.4167 15.0625 18 13.6333 18 11.95C18 11.5167 17.95 11.0917 17.85 10.675C17.75 10.2583 17.6 9.85 17.4 9.45L18.9 7.95C19.2667 8.58333 19.5417 9.23333 19.725 9.9C19.9083 10.5667 20 11.25 20 11.95C20 14.1833 19.225 16.0833 17.675 17.65C16.125 19.2167 14.2333 20 12 20H11.825L13.425 21.6L12.025 23Z" fill="#1C1B1F"/>
</g>
</svg>`;
  flipback: string = `<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none">
<mask id="mask0_2062_29004" style="mask-type:alpha" maskUnits="userSpaceOnUse" x="0" y="0" width="24" height="24">
<rect width="24" height="24" transform="matrix(-1 0 0 1 24 0)" fill="white"/>
</mask>
<g mask="url(#mask0_2062_29004)">
<path d="M18.9 16.05C19.2667 15.4167 19.5417 14.7667 19.725 14.1C19.9083 13.4333 20 12.75 20 12.05C20 9.81667 19.225 7.91667 17.675 6.35C16.125 4.78333 14.2333 4 12 4H11.825L13.425 2.4L12.025 1L8.025 5L12.025 9L13.425 7.6L11.825 6H12C13.6667 6 15.0833 6.5875 16.25 7.7625C17.4167 8.9375 18 10.3667 18 12.05C18 12.4833 17.95 12.9083 17.85 13.325C17.75 13.7417 17.6 14.15 17.4 14.55L18.9 16.05ZM11.975 23L15.975 19L11.975 15L10.575 16.4L12.175 18H12C10.3333 18 8.91667 17.4125 7.75 16.2375C6.58333 15.0625 6 13.6333 6 11.95C6 11.5167 6.05 11.0917 6.15 10.675C6.25 10.2583 6.4 9.85 6.6 9.45L5.1 7.95C4.73333 8.58333 4.45833 9.23333 4.275 9.9C4.09167 10.5667 4 11.25 4 11.95C4 14.1833 4.775 16.0833 6.325 17.65C7.875 19.2167 9.76667 20 12 20H12.175L10.575 21.6L11.975 23Z" fill="#F5F6FA"/>
</g>
</svg>`;
  global: string = `<svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 14 14" fill="none">
<path d="M6.99935 12.8334C6.20213 12.8334 5.44865 12.6803 4.73893 12.374C4.02921 12.0678 3.40942 11.6497 2.87956 11.1199C2.3497 10.59 1.93164 9.97022 1.62539 9.2605C1.31914 8.55078 1.16602 7.7973 1.16602 7.00008C1.16602 6.19314 1.31914 5.43723 1.62539 4.73237C1.93164 4.02751 2.3497 3.41015 2.87956 2.88029C3.40942 2.35043 4.02921 1.93237 4.73893 1.62612C5.44865 1.31987 6.20213 1.16675 6.99935 1.16675C7.80629 1.16675 8.5622 1.31987 9.26706 1.62612C9.97192 1.93237 10.5893 2.35043 11.1191 2.88029C11.649 3.41015 12.0671 4.02751 12.3733 4.73237C12.6796 5.43723 12.8327 6.19314 12.8327 7.00008C12.8327 7.7973 12.6796 8.55078 12.3733 9.2605C12.0671 9.97022 11.649 10.59 11.1191 11.1199C10.5893 11.6497 9.97192 12.0678 9.26706 12.374C8.5622 12.6803 7.80629 12.8334 6.99935 12.8334ZM6.99935 11.6376C7.25213 11.2876 7.47088 10.923 7.6556 10.5438C7.84032 10.1647 7.99102 9.76119 8.10768 9.33341H5.89102C6.00768 9.76119 6.15838 10.1647 6.3431 10.5438C6.52782 10.923 6.74657 11.2876 6.99935 11.6376ZM5.48268 11.4042C5.30768 11.0834 5.15456 10.7504 5.02331 10.4053C4.89206 10.0602 4.78268 9.70286 4.69518 9.33341H2.97435C3.25629 9.81953 3.60872 10.2424 4.03164 10.6022C4.45456 10.9619 4.93824 11.2292 5.48268 11.4042ZM8.51602 11.4042C9.06046 11.2292 9.54414 10.9619 9.96706 10.6022C10.39 10.2424 10.7424 9.81953 11.0243 9.33341H9.30352C9.21601 9.70286 9.10664 10.0602 8.97539 10.4053C8.84414 10.7504 8.69102 11.0834 8.51602 11.4042ZM2.47852 8.16675H4.46185C4.43268 7.9723 4.41081 7.78029 4.39622 7.59071C4.38164 7.40112 4.37435 7.20425 4.37435 7.00008C4.37435 6.79591 4.38164 6.59904 4.39622 6.40946C4.41081 6.21987 4.43268 6.02786 4.46185 5.83341H2.47852C2.4299 6.02786 2.39345 6.21987 2.36914 6.40946C2.34484 6.59904 2.33268 6.79591 2.33268 7.00008C2.33268 7.20425 2.34484 7.40112 2.36914 7.59071C2.39345 7.78029 2.4299 7.9723 2.47852 8.16675ZM5.62852 8.16675H8.37018C8.39935 7.9723 8.42122 7.78029 8.43581 7.59071C8.45039 7.40112 8.45768 7.20425 8.45768 7.00008C8.45768 6.79591 8.45039 6.59904 8.43581 6.40946C8.42122 6.21987 8.39935 6.02786 8.37018 5.83341H5.62852C5.59935 6.02786 5.57747 6.21987 5.56289 6.40946C5.54831 6.59904 5.54102 6.79591 5.54102 7.00008C5.54102 7.20425 5.54831 7.40112 5.56289 7.59071C5.57747 7.78029 5.59935 7.9723 5.62852 8.16675ZM9.53685 8.16675H11.5202C11.5688 7.9723 11.6053 7.78029 11.6296 7.59071C11.6539 7.40112 11.666 7.20425 11.666 7.00008C11.666 6.79591 11.6539 6.59904 11.6296 6.40946C11.6053 6.21987 11.5688 6.02786 11.5202 5.83341H9.53685C9.56602 6.02786 9.58789 6.21987 9.60247 6.40946C9.61706 6.59904 9.62435 6.79591 9.62435 7.00008C9.62435 7.20425 9.61706 7.40112 9.60247 7.59071C9.58789 7.78029 9.56602 7.9723 9.53685 8.16675ZM9.30352 4.66675H11.0243C10.7424 4.18064 10.39 3.75772 9.96706 3.398C9.54414 3.03828 9.06046 2.77091 8.51602 2.59591C8.69102 2.91675 8.84414 3.24973 8.97539 3.59487C9.10664 3.94001 9.21601 4.2973 9.30352 4.66675ZM5.89102 4.66675H8.10768C7.99102 4.23897 7.84032 3.8355 7.6556 3.45633C7.47088 3.07716 7.25213 2.71258 6.99935 2.36258C6.74657 2.71258 6.52782 3.07716 6.3431 3.45633C6.15838 3.8355 6.00768 4.23897 5.89102 4.66675ZM2.97435 4.66675H4.69518C4.78268 4.2973 4.89206 3.94001 5.02331 3.59487C5.15456 3.24973 5.30768 2.91675 5.48268 2.59591C4.93824 2.77091 4.45456 3.03828 4.03164 3.398C3.60872 3.75772 3.25629 4.18064 2.97435 4.66675Z" fill="#FBFBFB"/>
</svg>`;
  user: string = `<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 16 16" fill="none">
<path d="M7.99935 8.00033C7.26602 8.00033 6.63824 7.73921 6.11602 7.21699C5.59379 6.69477 5.33268 6.06699 5.33268 5.33366C5.33268 4.60033 5.59379 3.97255 6.11602 3.45033C6.63824 2.9281 7.26602 2.66699 7.99935 2.66699C8.73268 2.66699 9.36046 2.9281 9.88268 3.45033C10.4049 3.97255 10.666 4.60033 10.666 5.33366C10.666 6.06699 10.4049 6.69477 9.88268 7.21699C9.36046 7.73921 8.73268 8.00033 7.99935 8.00033ZM2.66602 13.3337V11.467C2.66602 11.0892 2.76324 10.742 2.95768 10.4253C3.15213 10.1087 3.41046 9.86699 3.73268 9.70033C4.42157 9.35588 5.12157 9.09755 5.83268 8.92532C6.54379 8.7531 7.26602 8.66699 7.99935 8.66699C8.73268 8.66699 9.4549 8.7531 10.166 8.92532C10.8771 9.09755 11.5771 9.35588 12.266 9.70033C12.5882 9.86699 12.8466 10.1087 13.041 10.4253C13.2355 10.742 13.3327 11.0892 13.3327 11.467V13.3337H2.66602ZM3.99935 12.0003H11.9993V11.467C11.9993 11.3448 11.9688 11.2337 11.9077 11.1337C11.8466 11.0337 11.766 10.9559 11.666 10.9003C11.066 10.6003 10.4605 10.3753 9.84935 10.2253C9.23824 10.0753 8.62157 10.0003 7.99935 10.0003C7.37713 10.0003 6.76046 10.0753 6.14935 10.2253C5.53824 10.3753 4.93268 10.6003 4.33268 10.9003C4.23268 10.9559 4.15213 11.0337 4.09102 11.1337C4.0299 11.2337 3.99935 11.3448 3.99935 11.467V12.0003ZM7.99935 6.66699C8.36602 6.66699 8.6799 6.53644 8.94102 6.27533C9.20213 6.01421 9.33268 5.70033 9.33268 5.33366C9.33268 4.96699 9.20213 4.6531 8.94102 4.39199C8.6799 4.13088 8.36602 4.00033 7.99935 4.00033C7.63268 4.00033 7.31879 4.13088 7.05768 4.39199C6.79657 4.6531 6.66602 4.96699 6.66602 5.33366C6.66602 5.70033 6.79657 6.01421 7.05768 6.27533C7.31879 6.53644 7.63268 6.66699 7.99935 6.66699Z" fill="#FBFBFB"/>
</svg>`;
  uppervoltaflag: string = `<svg xmlns="http://www.w3.org/2000/svg" width="13" height="8" viewBox="0 0 13 8" fill="none">
<g clip-path="url(#clip0_3604_32350)">
<path d="M0 0H13V8.00009H0V0Z" fill="#D80027"/>
<path d="M0 0H13V2.6666H0V0Z" fill="black"/>
<path d="M0 5.33301H13V7.99961H0V5.33301Z" fill="#FFDA44"/>
</g>
<defs>
<clipPath id="clip0_3604_32350">
<rect width="13" height="8" fill="white"/>
</clipPath>
</defs>
</svg>`;
deleteIcon: string = `<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none">
<path d="M7 21C6.45 21 5.97917 20.8042 5.5875 20.4125C5.19583 20.0208 5 19.55 5 19V6H4V4H9V3H15V4H20V6H19V19C19 19.55 18.8042 20.0208 18.4125 20.4125C18.0208 20.8042 17.55 21 17 21H7ZM17 6H7V19H17V6ZM9 17H11V8H9V17ZM13 17H15V8H13V17Z" fill="#1E49E2"/>
</svg>`;
  translateData$: any;
  agentLibraryData: any;
  deleteTileDialog:boolean=false;
  deleteId:string="";
  showLoadingSpinner: boolean = false;
  constructor(private sanitizer: DomSanitizer, private claraAiTranslatePipe: ClaraAiTranslatePipe, private store: Store,
     private agentLibraryService: AgentLibraryService
  ) {
    this.frontSide = false;
    this.translateData$ = this.store.select(selectTranslation);

  }

  ngOnInit(): void {
    this.translateData$ = this.store.select(selectTranslation);
    this.translateData$.subscribe((data: any) => {
      this.agentLibraryData = this.claraAiTranslatePipe.transform('agentLibrary', data);
    });
  }

  onAgentSelect(selectedAgent: AgentLibraryDetails, event: Event): void {
    event.stopPropagation();
    this.useClick.emit(selectedAgent);
  }
  enableUseButton(agent: AgentLibraryDetails): boolean {
    if (agent?.Availability == 2) {
      return AgentStatus.ReadyToUse === agent?.AgentState;
    }
    return true;
  }

  openKnowledgePopUp(): void {
    this.showKnowledgePopUp = true;
  }

  onLearnMoreClick(event: Event): void {
    event.stopPropagation();
    this.learnMore.emit();
    this.openAgentLibraryPopUp(event);
  }

  openAgentLibraryPopUp(event: Event): void {
    event.stopPropagation();
    this.showAgentLibraryPopUp = true;
  }

  closeAgentLibraryIcon() {
    this.showAgentLibraryPopUp = false;
  }

  closeKnowledgeIcon() {
    this.showKnowledgePopUp = false;
  }

  flipCard() {
    this.frontSide = !this.frontSide;
  }

  onEditAgent(agentData: AgentLibraryDetails, event: Event): void {
    this.editAgent.emit(agentData);
    event.stopPropagation();
  }

  onShareAgent(agentData: AgentLibraryDetails, event: Event): void {
    this.shareAgent.emit(agentData);
    event.stopPropagation();

  }

  onFlipAgent(agentData: AgentLibraryDetails): void {
    this.flipAgent.emit(agentData);
  }

  onViewSkillsClick(event: Event): void {
    this.viewSkills.emit();
    event.stopPropagation();
    this.flipCard();
  }

  getTileAvailability(agent: AgentLibraryDetails): string {
    const availabilityItem = this.availabilityList.find((item) => item.value === agent.Availability);
    return availabilityItem ? availabilityItem.name : '';
  }

   getTileAvailabilityToolTip(agent: AgentLibraryDetails): string {
     const availabilityItem = this.availabilityList.find((item) => item.value === agent.Availability);
     return availabilityItem?.value === 2 ? this.agentLibraryData.customIndividualAgent : (availabilityItem?.name ?? '');
   }

  getSanitizedSvg(svgCode: string): SafeHtml {
    return this.sanitizer.bypassSecurityTrustHtml(svgCode);
  }

  onAgentDelete(){
    this.showLoadingSpinner=true;
    this.agentLibraryService.deleteAgent(this.deleteId).subscribe(
      (response:any) => {
        if(response){
        this.close.emit(true);
        }
        this.showLoadingSpinner = false;
      },
      (error) => {
        this.showLoadingSpinner = false;
      }
     )
    this.deleteTileDialog=false;
  }


  onDeleteAgent(agentData: AgentLibraryDetails, event: Event): void {
    this.deleteTileDialog=true;
    this.deleteId=agentData.Id
    event.stopPropagation();
  }
}
