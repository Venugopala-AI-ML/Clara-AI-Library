import { Component, ElementRef, EventEmitter, Input, OnInit, Output, SimpleChanges, ViewChild } from '@angular/core';
import { Observable, Observer, Subscription } from 'rxjs';
import { ConversationRequest, PromptChatInfo } from '../../model/conversation-request.model';
import { FormBuilder, FormGroup } from '@angular/forms';
import { DomSanitizer, SafeHtml } from '@angular/platform-browser';
import { PromptImproverService } from '../../services/prompt-improver.service';
import { ChatResponse } from '../../model/chat-response.model';
import { v4 as uuidv4 } from 'uuid';
import { HttpErrorResponse, HttpStatusCode } from '@angular/common/http';
import { PubSubSignalRHandlerService, ChannelLists, SignalRService, WpubsubService } from '@kpmgclara-aichat-lib/aichatservices';
import { VoiceRecognitionService } from '../../../feature-voice-to-text/services/voice-to-text.service';
import { ClaraAiTranslatePipe } from '@kpmgclara-aichat-lib/aichatservices';
import { loadSettings, loadtranslator, selectAllSettings, selectTranslation } from '@kpmgclara-aichat-lib/aichatstore';
import { Store } from '@ngrx/store';
@Component({
  selector: 'lib-prompt-improver',
  templateUrl: './prompt-improver.component.html',
  styleUrl: './prompt-improver.component.scss',
  providers: [VoiceRecognitionService]
})
export class PromptImproverComponent implements OnInit {
  @Input() inputMsg: string = "";
  @Input() showInputMsg: boolean = true;
  @Input() conversationStarter: string = "";
  @Input() promptPersonaId: string |undefined;
  @Input() dataSourceId: string | undefined;
  @Input() corelationSessionId: string | undefined;
  @Input() agentName: string | undefined;
  @Input() enableStreaming: boolean | undefined;
  @Input() agentId: string | undefined;
  @Input() isHeaderVisible: boolean = true;
  @Input() closeIconVisible: boolean | undefined;
  @Output() close = new EventEmitter<boolean>();
  @Output() acceptedResponseEvent = new EventEmitter<string>();
  @ViewChild('promptWindow')
  promptWindowDiv!: ElementRef;
  public request = new ConversationRequest();
  public chatMessages: PromptChatInfo[];
  public promptImproverForm: FormGroup;
  public isSendButtonClick = false;
  public visible: boolean = true;
  openPrompt: boolean = false;
  icon: string = `<svg width="40" height="40" viewBox="0 0 40 40" fill="none" xmlns="http://www.w3.org/2000/svg">
<path d="M20 40C31.0457 40 40 31.0457 40 20C40 8.9543 31.0457 0 20 0C8.9543 0 0 8.9543 0 20C0 31.0457 8.9543 40 20 40Z" fill="#0E3588"/>
<mask id="mask0_11913_137497" style="mask-type:luminance" maskUnits="userSpaceOnUse" x="8" y="7" width="24" height="26">
<path d="M31.7123 7.5H8.29102V32.5H31.7123V7.5Z" fill="white"/>
</mask>
<g mask="url(#mask0_11913_137497)">
<path d="M20.8736 32.5001C20.0219 32.5017 19.1722 32.4179 18.3373 32.2501C15.1204 31.5935 12.2868 29.7071 10.4398 26.9926C9.98504 26.3236 9.59654 25.6119 9.2798 24.8676C8.95562 24.1114 8.70813 23.3245 8.54105 22.5189C8.19986 20.8566 8.19986 19.1424 8.54105 17.4801C8.70828 16.6753 8.95577 15.8893 9.2798 15.1339C9.59653 14.3895 9.98503 13.6778 10.4398 13.0089C12.2856 10.2923 15.1203 8.4051 18.3386 7.7501C20.2825 7.35646 22.2914 7.42108 24.2061 7.93885C27.3494 8.79752 30.0377 10.841 31.7061 13.6401L27.541 15.1401C26.6625 13.9508 25.4856 13.0145 24.1293 12.4258C22.7729 11.8372 21.2852 11.617 19.8165 11.7876C18.3478 11.9582 16.9502 12.5135 15.7649 13.3974C14.5795 14.2812 13.6486 15.4624 13.0661 16.8214C12.5231 18.0965 12.3093 19.4876 12.4442 20.8669C12.5792 22.2462 13.0587 23.5695 13.8386 24.7151C14.5969 25.8286 15.6116 26.7437 16.7975 27.3831C17.9833 28.0225 19.3054 28.3676 20.6524 28.3892C21.9995 28.4109 23.332 28.1086 24.5378 27.5077C25.7436 26.9068 26.7873 26.0249 27.5811 24.9364L31.6773 26.4101C30.5549 28.271 28.9701 29.8099 27.0769 30.877C25.1838 31.9442 23.0467 32.5033 20.8736 32.5001ZM20.7911 26.6339C19.0479 26.6339 17.3762 25.9414 16.1436 24.7088C14.911 23.4762 14.2186 21.8045 14.2186 20.0614C14.2186 18.3182 14.911 16.6465 16.1436 15.4139C17.3762 14.1813 19.0479 13.4889 20.7911 13.4889C21.7411 13.4891 22.68 13.6931 23.5444 14.087C24.4089 14.481 25.1789 15.0558 25.8023 15.7726L19.6786 17.9739C19.2491 18.1217 18.8765 18.3998 18.6127 18.7696C18.349 19.1393 18.2072 19.5822 18.2072 20.0364C18.2072 20.4905 18.349 20.9334 18.6127 21.3031C18.8765 21.6729 19.2491 21.951 19.6786 22.0989L25.8348 24.3139C25.212 25.0424 24.4385 25.6271 23.5677 26.0277C22.6969 26.4282 21.7495 26.635 20.7911 26.6339Z" fill="white"/>
</g>
</svg>`;
  closeIcon: string = `<svg width="48" height="48" viewBox="0 0 48 48" fill="none" xmlns="http://www.w3.org/2000/svg">
<path d="M18.4 31L17 29.6L22.6 24L17 18.4L18.4 17L24 22.6L29.6 17L31 18.4L25.4 24L31 29.6L29.6 31L24 25.4L18.4 31Z" fill="#B2B2B2"/>
</svg>
`
  accept: string = `<svg width="95" height="33" viewBox="0 0 95 33" fill="none" xmlns="http://www.w3.org/2000/svg">
<rect y="0.472656" width="95" height="32" rx="16" fill="#1E49E2"/>
<path d="M31.7559 21.4727L30.7783 18.6973H26.957L25.9795 21.4727H24.25L27.9688 11.4375H29.7871L33.499 21.4727H31.7559ZM30.3545 17.2891L29.4043 14.5547C29.3678 14.4362 29.3154 14.2699 29.2471 14.0557C29.1787 13.8369 29.1104 13.6159 29.042 13.3926C28.9736 13.1647 28.9167 12.9733 28.8711 12.8184C28.8255 13.0052 28.7686 13.2148 28.7002 13.4473C28.6364 13.6751 28.5726 13.8893 28.5088 14.0898C28.4495 14.2904 28.404 14.4453 28.3721 14.5547L27.415 17.2891H30.3545ZM37.9031 21.6094C37.1876 21.6094 36.5678 21.4704 36.0437 21.1924C35.5197 20.9144 35.1163 20.4883 34.8338 19.9141C34.5512 19.3398 34.41 18.6107 34.41 17.7266C34.41 16.806 34.5649 16.054 34.8748 15.4707C35.1847 14.8874 35.6131 14.4567 36.16 14.1787C36.7114 13.9007 37.3426 13.7617 38.0535 13.7617C38.5047 13.7617 38.9126 13.8073 39.2771 13.8984C39.6463 13.985 39.9585 14.0921 40.2137 14.2197L39.7352 15.5049C39.4572 15.391 39.1723 15.2952 38.8807 15.2178C38.589 15.1403 38.3087 15.1016 38.0398 15.1016C37.5978 15.1016 37.2286 15.1995 36.9324 15.3955C36.6408 15.5915 36.422 15.8831 36.2762 16.2705C36.1349 16.6579 36.0643 17.1387 36.0643 17.7129C36.0643 18.2689 36.1372 18.7383 36.283 19.1211C36.4288 19.4993 36.6453 19.7865 36.9324 19.9824C37.2195 20.1738 37.5727 20.2695 37.992 20.2695C38.4067 20.2695 38.7781 20.2194 39.1062 20.1191C39.4344 20.0189 39.7443 19.889 40.0359 19.7295V21.124C39.7488 21.2881 39.4412 21.4089 39.1131 21.4863C38.785 21.5684 38.3816 21.6094 37.9031 21.6094ZM45.0621 21.6094C44.3466 21.6094 43.7268 21.4704 43.2027 21.1924C42.6786 20.9144 42.2753 20.4883 41.9928 19.9141C41.7102 19.3398 41.5689 18.6107 41.5689 17.7266C41.5689 16.806 41.7239 16.054 42.0338 15.4707C42.3437 14.8874 42.7721 14.4567 43.3189 14.1787C43.8704 13.9007 44.5016 13.7617 45.2125 13.7617C45.6637 13.7617 46.0715 13.8073 46.4361 13.8984C46.8053 13.985 47.1174 14.0921 47.3727 14.2197L46.8941 15.5049C46.6161 15.391 46.3313 15.2952 46.0396 15.2178C45.748 15.1403 45.4677 15.1016 45.1988 15.1016C44.7568 15.1016 44.3876 15.1995 44.0914 15.3955C43.7997 15.5915 43.581 15.8831 43.4352 16.2705C43.2939 16.6579 43.2232 17.1387 43.2232 17.7129C43.2232 18.2689 43.2962 18.7383 43.442 19.1211C43.5878 19.4993 43.8043 19.7865 44.0914 19.9824C44.3785 20.1738 44.7317 20.2695 45.151 20.2695C45.5657 20.2695 45.9371 20.2194 46.2652 20.1191C46.5934 20.0189 46.9033 19.889 47.1949 19.7295V21.124C46.9078 21.2881 46.6002 21.4089 46.2721 21.4863C45.9439 21.5684 45.5406 21.6094 45.0621 21.6094ZM52.1869 13.7617C52.8614 13.7617 53.4402 13.9007 53.9232 14.1787C54.4063 14.4567 54.7777 14.8509 55.0375 15.3613C55.2973 15.8717 55.4271 16.4824 55.4271 17.1934V18.0547H50.3754C50.3936 18.7884 50.5896 19.3535 50.9633 19.75C51.3415 20.1465 51.8702 20.3447 52.5492 20.3447C53.0323 20.3447 53.4652 20.2992 53.848 20.208C54.2354 20.1123 54.6342 19.9733 55.0443 19.791V21.0967C54.6661 21.2744 54.281 21.4043 53.8891 21.4863C53.4971 21.5684 53.0277 21.6094 52.4809 21.6094C51.738 21.6094 51.084 21.4658 50.5189 21.1787C49.9584 20.887 49.5186 20.4541 49.1996 19.8799C48.8852 19.3057 48.7279 18.5924 48.7279 17.7402C48.7279 16.8926 48.8715 16.1725 49.1586 15.5801C49.4457 14.9876 49.849 14.5365 50.3686 14.2266C50.8881 13.9167 51.4942 13.7617 52.1869 13.7617ZM52.1869 14.9717C51.6811 14.9717 51.2709 15.1357 50.9564 15.4639C50.6465 15.792 50.4643 16.2728 50.4096 16.9062H53.8549C53.8503 16.528 53.7865 16.193 53.6635 15.9014C53.545 15.6097 53.3627 15.3818 53.1166 15.2178C52.8751 15.0537 52.5652 14.9717 52.1869 14.9717ZM61.3215 13.7617C62.2193 13.7617 62.9393 14.0898 63.4816 14.7461C64.0285 15.4023 64.302 16.3776 64.302 17.6719C64.302 18.5286 64.1743 19.251 63.9191 19.8389C63.6685 20.4222 63.3153 20.8643 62.8596 21.165C62.4084 21.4613 61.882 21.6094 61.2805 21.6094C60.8977 21.6094 60.565 21.5592 60.2824 21.459C59.9999 21.3587 59.7583 21.2288 59.5578 21.0693C59.3573 20.9053 59.1887 20.7275 59.052 20.5361H58.9562C58.979 20.7184 58.9995 20.9212 59.0178 21.1445C59.0406 21.3633 59.052 21.5638 59.052 21.7461V24.8291H57.4387V13.9053H58.7512L58.9768 14.9512H59.052C59.1932 14.737 59.3641 14.5387 59.5646 14.3564C59.7697 14.1742 60.0158 14.0306 60.3029 13.9258C60.5946 13.8164 60.9341 13.7617 61.3215 13.7617ZM60.8908 15.0742C60.4488 15.0742 60.0933 15.1631 59.8244 15.3408C59.5601 15.514 59.3664 15.776 59.2434 16.127C59.1249 16.4779 59.0611 16.9176 59.052 17.4463V17.6719C59.052 18.2324 59.1089 18.7087 59.2229 19.1006C59.3413 19.488 59.535 19.7842 59.8039 19.9893C60.0773 20.1898 60.4465 20.29 60.9113 20.29C61.3033 20.29 61.6268 20.1829 61.882 19.9688C62.1418 19.7546 62.3355 19.4492 62.4631 19.0527C62.5907 18.6562 62.6545 18.1891 62.6545 17.6514C62.6545 16.8356 62.5087 16.2021 62.217 15.751C61.9299 15.2998 61.4878 15.0742 60.8908 15.0742ZM69.1777 20.3105C69.3874 20.3105 69.5947 20.2923 69.7998 20.2559C70.0049 20.2148 70.1917 20.167 70.3604 20.1123V21.3291C70.1826 21.4066 69.9525 21.4727 69.6699 21.5273C69.3874 21.582 69.0934 21.6094 68.7881 21.6094C68.3597 21.6094 67.9746 21.5387 67.6328 21.3975C67.291 21.2516 67.0199 21.0033 66.8193 20.6523C66.6188 20.3014 66.5186 19.8161 66.5186 19.1963V15.1289H65.4863V14.4111L66.5938 13.8438L67.1201 12.2236H68.1318V13.9053H70.2988V15.1289H68.1318V19.1758C68.1318 19.5586 68.2275 19.8434 68.4189 20.0303C68.6104 20.2171 68.8633 20.3105 69.1777 20.3105Z" fill="#FBFBFB"/>
</svg>`;
  reject: string = `<svg width="91" height="33" viewBox="0 0 91 33" fill="none" xmlns="http://www.w3.org/2000/svg">
<rect x="0.5" y="0.972656" width="90" height="31" rx="15.5" stroke="#C9D3F8"/>
<path d="M28.6416 11.4785C29.5029 11.4785 30.2139 11.5833 30.7744 11.793C31.3395 12.0026 31.7588 12.3216 32.0322 12.75C32.3102 13.1784 32.4492 13.723 32.4492 14.3838C32.4492 14.876 32.3581 15.2952 32.1758 15.6416C31.9935 15.988 31.7542 16.2751 31.458 16.5029C31.1618 16.7308 30.8451 16.9131 30.5078 17.0498L33.3447 21.4727H31.4922L29.0791 17.4668H27.4727V21.4727H25.832V11.4785H28.6416ZM28.5322 12.8457H27.4727V16.1133H28.6074C29.3685 16.1133 29.9199 15.972 30.2617 15.6895C30.6081 15.4069 30.7812 14.9899 30.7812 14.4385C30.7812 13.8597 30.5967 13.4495 30.2275 13.208C29.863 12.9665 29.2979 12.8457 28.5322 12.8457ZM37.824 13.7617C38.4985 13.7617 39.0773 13.9007 39.5604 14.1787C40.0434 14.4567 40.4148 14.8509 40.6746 15.3613C40.9344 15.8717 41.0643 16.4824 41.0643 17.1934V18.0547H36.0125C36.0307 18.7884 36.2267 19.3535 36.6004 19.75C36.9786 20.1465 37.5073 20.3447 38.1863 20.3447C38.6694 20.3447 39.1023 20.2992 39.4852 20.208C39.8725 20.1123 40.2713 19.9733 40.6814 19.791V21.0967C40.3032 21.2744 39.9181 21.4043 39.5262 21.4863C39.1342 21.5684 38.6648 21.6094 38.118 21.6094C37.3751 21.6094 36.7212 21.4658 36.1561 21.1787C35.5955 20.887 35.1557 20.4541 34.8367 19.8799C34.5223 19.3057 34.365 18.5924 34.365 17.7402C34.365 16.8926 34.5086 16.1725 34.7957 15.5801C35.0828 14.9876 35.4861 14.5365 36.0057 14.2266C36.5252 13.9167 37.1313 13.7617 37.824 13.7617ZM37.824 14.9717C37.3182 14.9717 36.908 15.1357 36.5936 15.4639C36.2837 15.792 36.1014 16.2728 36.0467 16.9062H39.492C39.4874 16.528 39.4236 16.193 39.3006 15.9014C39.1821 15.6097 38.9998 15.3818 38.7537 15.2178C38.5122 15.0537 38.2023 14.9717 37.824 14.9717ZM42.317 24.8359C42.08 24.8359 41.8544 24.8177 41.6402 24.7812C41.426 24.7493 41.246 24.7106 41.1002 24.665V23.3799C41.2551 23.4255 41.4055 23.4596 41.5514 23.4824C41.6972 23.5052 41.8635 23.5166 42.0504 23.5166C42.3466 23.5166 42.5904 23.4346 42.7818 23.2705C42.9778 23.1064 43.0758 22.7943 43.0758 22.334V13.9053H44.6822V22.4775C44.6822 22.9378 44.6002 23.3457 44.4361 23.7012C44.2766 24.0566 44.0214 24.3346 43.6705 24.5352C43.3242 24.7357 42.873 24.8359 42.317 24.8359ZM42.9801 11.8887C42.9801 11.5651 43.0667 11.3372 43.2398 11.2051C43.4176 11.0729 43.634 11.0068 43.8893 11.0068C44.1354 11.0068 44.3473 11.0729 44.525 11.2051C44.7073 11.3372 44.7984 11.5651 44.7984 11.8887C44.7984 12.2077 44.7073 12.4355 44.525 12.5723C44.3473 12.7044 44.1354 12.7705 43.8893 12.7705C43.634 12.7705 43.4176 12.7044 43.2398 12.5723C43.0667 12.4355 42.9801 12.2077 42.9801 11.8887ZM50.2006 13.7617C50.8751 13.7617 51.4538 13.9007 51.9369 14.1787C52.42 14.4567 52.7914 14.8509 53.0512 15.3613C53.3109 15.8717 53.4408 16.4824 53.4408 17.1934V18.0547H48.3891C48.4073 18.7884 48.6033 19.3535 48.977 19.75C49.3552 20.1465 49.8839 20.3447 50.5629 20.3447C51.046 20.3447 51.4789 20.2992 51.8617 20.208C52.2491 20.1123 52.6479 19.9733 53.058 19.791V21.0967C52.6798 21.2744 52.2947 21.4043 51.9027 21.4863C51.5108 21.5684 51.0414 21.6094 50.4945 21.6094C49.7517 21.6094 49.0977 21.4658 48.5326 21.1787C47.9721 20.887 47.5323 20.4541 47.2133 19.8799C46.8988 19.3057 46.7416 18.5924 46.7416 17.7402C46.7416 16.8926 46.8852 16.1725 47.1723 15.5801C47.4594 14.9876 47.8627 14.5365 48.3822 14.2266C48.9018 13.9167 49.5079 13.7617 50.2006 13.7617ZM50.2006 14.9717C49.6947 14.9717 49.2846 15.1357 48.9701 15.4639C48.6602 15.792 48.4779 16.2728 48.4232 16.9062H51.8686C51.864 16.528 51.8002 16.193 51.6771 15.9014C51.5587 15.6097 51.3764 15.3818 51.1303 15.2178C50.8887 15.0537 50.5788 14.9717 50.2006 14.9717ZM58.5012 21.6094C57.7857 21.6094 57.1659 21.4704 56.6418 21.1924C56.1177 20.9144 55.7144 20.4883 55.4318 19.9141C55.1493 19.3398 55.008 18.6107 55.008 17.7266C55.008 16.806 55.163 16.054 55.4729 15.4707C55.7827 14.8874 56.2111 14.4567 56.758 14.1787C57.3094 13.9007 57.9406 13.7617 58.6516 13.7617C59.1027 13.7617 59.5106 13.8073 59.8752 13.8984C60.2443 13.985 60.5565 14.0921 60.8117 14.2197L60.3332 15.5049C60.0552 15.391 59.7704 15.2952 59.4787 15.2178C59.187 15.1403 58.9068 15.1016 58.6379 15.1016C58.1958 15.1016 57.8267 15.1995 57.5305 15.3955C57.2388 15.5915 57.0201 15.8831 56.8742 16.2705C56.7329 16.6579 56.6623 17.1387 56.6623 17.7129C56.6623 18.2689 56.7352 18.7383 56.8811 19.1211C57.0269 19.4993 57.2434 19.7865 57.5305 19.9824C57.8176 20.1738 58.1708 20.2695 58.59 20.2695C59.0048 20.2695 59.3762 20.2194 59.7043 20.1191C60.0324 20.0189 60.3423 19.889 60.634 19.7295V21.124C60.3469 21.2881 60.0393 21.4089 59.7111 21.4863C59.383 21.5684 58.9797 21.6094 58.5012 21.6094ZM65.4277 20.3105C65.6374 20.3105 65.8447 20.2923 66.0498 20.2559C66.2549 20.2148 66.4417 20.167 66.6104 20.1123V21.3291C66.4326 21.4066 66.2025 21.4727 65.9199 21.5273C65.6374 21.582 65.3434 21.6094 65.0381 21.6094C64.6097 21.6094 64.2246 21.5387 63.8828 21.3975C63.541 21.2516 63.2699 21.0033 63.0693 20.6523C62.8688 20.3014 62.7686 19.8161 62.7686 19.1963V15.1289H61.7363V14.4111L62.8438 13.8438L63.3701 12.2236H64.3818V13.9053H66.5488V15.1289H64.3818V19.1758C64.3818 19.5586 64.4775 19.8434 64.6689 20.0303C64.8604 20.2171 65.1133 20.3105 65.4277 20.3105Z" fill="#1E49E2"/>
</svg>`;
  sendIcon: string = `<svg width="48" height="48" viewBox="0 0 48 48" fill="none" xmlns="http://www.w3.org/2000/svg">
<rect width="48" height="48" rx="24" fill="#F5F6FA"/>
<path d="M15 32V16L34 24L15 32ZM17 29L28.85 24L17 19V22.5L23 24L17 25.5V29Z" fill="#1E49E2"/>
</svg>
`
  avatar: string = `<svg width="40" height="41" viewBox="0 0 40 41" fill="none" xmlns="http://www.w3.org/2000/svg">
<rect y="0.472656" width="40" height="40" rx="20" fill="#F5F6FA"/>
<path d="M20.0002 20.4733C19.0835 20.4733 18.2988 20.1469 17.646 19.4941C16.9932 18.8414 16.6668 18.0566 16.6668 17.14C16.6668 16.2233 16.9932 15.4386 17.646 14.7858C18.2988 14.133 19.0835 13.8066 20.0002 13.8066C20.9168 13.8066 21.7016 14.133 22.3543 14.7858C23.0071 15.4386 23.3335 16.2233 23.3335 17.14C23.3335 18.0566 23.0071 18.8414 22.3543 19.4941C21.7016 20.1469 20.9168 20.4733 20.0002 20.4733ZM13.3335 27.14V24.8066C13.3335 24.3344 13.455 23.9004 13.6981 23.5046C13.9411 23.1087 14.2641 22.8066 14.6668 22.5983C15.5279 22.1678 16.4029 21.8448 17.2918 21.6296C18.1807 21.4143 19.0835 21.3066 20.0002 21.3066C20.9168 21.3066 21.8196 21.4143 22.7085 21.6296C23.5974 21.8448 24.4724 22.1678 25.3335 22.5983C25.7363 22.8066 26.0592 23.1087 26.3022 23.5046C26.5453 23.9004 26.6668 24.3344 26.6668 24.8066V27.14H13.3335ZM15.0002 25.4733H25.0002V24.8066C25.0002 24.6539 24.962 24.515 24.8856 24.39C24.8092 24.265 24.7085 24.1678 24.5835 24.0983C23.8335 23.7233 23.0766 23.4421 22.3127 23.2546C21.5488 23.0671 20.7779 22.9733 20.0002 22.9733C19.2224 22.9733 18.4516 23.0671 17.6877 23.2546C16.9238 23.4421 16.1668 23.7233 15.4168 24.0983C15.2918 24.1678 15.1911 24.265 15.1147 24.39C15.0384 24.515 15.0002 24.6539 15.0002 24.8066V25.4733ZM20.0002 18.8066C20.4585 18.8066 20.8509 18.6434 21.1772 18.3171C21.5036 17.9907 21.6668 17.5983 21.6668 17.14C21.6668 16.6816 21.5036 16.2893 21.1772 15.9629C20.8509 15.6365 20.4585 15.4733 20.0002 15.4733C19.5418 15.4733 19.1495 15.6365 18.8231 15.9629C18.4967 16.2893 18.3335 16.6816 18.3335 17.14C18.3335 17.5983 18.4967 17.9907 18.8231 18.3171C19.1495 18.6434 19.5418 18.8066 20.0002 18.8066Z" fill="#1E49E2"/>
</svg>
`
  micIcon: string = `<svg width="48" height="48" viewBox="0 0 48 48" fill="none" xmlns="http://www.w3.org/2000/svg">
<path d="M24 26C23.1667 26 22.4583 25.7083 21.875 25.125C21.2917 24.5417 21 23.8333 21 23V17C21 16.1667 21.2917 15.4583 21.875 14.875C22.4583 14.2917 23.1667 14 24 14C24.8333 14 25.5417 14.2917 26.125 14.875C26.7083 15.4583 27 16.1667 27 17V23C27 23.8333 26.7083 24.5417 26.125 25.125C25.5417 25.7083 24.8333 26 24 26ZM23 33V29.925C21.2667 29.6917 19.8333 28.9167 18.7 27.6C17.5667 26.2833 17 24.75 17 23H19C19 24.3833 19.4875 25.5625 20.4625 26.5375C21.4375 27.5125 22.6167 28 24 28C25.3833 28 26.5625 27.5125 27.5375 26.5375C28.5125 25.5625 29 24.3833 29 23H31C31 24.75 30.4333 26.2833 29.3 27.6C28.1667 28.9167 26.7333 29.6917 25 29.925V33H23ZM24 24C24.2833 24 24.5208 23.9042 24.7125 23.7125C24.9042 23.5208 25 23.2833 25 23V17C25 16.7167 24.9042 16.4792 24.7125 16.2875C24.5208 16.0958 24.2833 16 24 16C23.7167 16 23.4792 16.0958 23.2875 16.2875C23.0958 16.4792 23 16.7167 23 17V23C23 23.2833 23.0958 23.5208 23.2875 23.7125C23.4792 23.9042 23.7167 24 24 24Z" fill="#B2B2B2"/>
</svg>
 
`
sendIconRefresh: string = `<svg _ngcontent-ng-c1332906393="" width="52" height="48" viewBox="0 0 52 48" fill="none" xmlns="http://www.w3.org/2000/svg"><g _ngcontent-ng-c1332906393="" transform="translate(12,12)" id="Stop"><path _ngcontent-ng-c1332906393="" id="Vector" d="M9 15H15V9H9V15ZM12 22C10.6167 22 9.31667 21.7375 8.1 21.2125C6.88333 20.6875 5.825 19.975 4.925 19.075C4.025 18.175 3.3125 17.1167 2.7875 15.9C2.2625 14.6833 2 13.3833 2 12C2 10.6167 2.2625 9.31667 2.7875 8.1C3.3125 6.88333 4.025 5.825 4.925 4.925C5.825 4.025 6.88333 3.3125 8.1 2.7875C9.31667 2.2625 10.6167 2 12 2C13.3833 2 14.6833 2.2625 15.9 2.7875C17.1167 3.3125 18.175 4.025 19.075 4.925C19.975 5.825 20.6875 6.88333 21.2125 8.1C21.7375 9.31667 22 10.6167 22 12C22 13.3833 21.7375 14.6833 21.2125 15.9C20.6875 17.1167 19.975 18.175 19.075 19.075C18.175 19.975 17.1167 20.6875 15.9 21.2125C14.6833 21.7375 13.3833 22 12 22ZM12 20C14.2333 20 16.125 19.225 17.675 17.675C19.225 16.125 20 14.2333 20 12C20 9.76667 19.225 7.875 17.675 6.325C16.125 4.775 14.2333 4 12 4C9.76667 4 7.875 4.775 6.325 6.325C4.775 7.875 4 9.76667 4 12C4 14.2333 4.775 16.125 6.325 17.675C7.875 19.225 9.76667 20 12 20Z" fill="#B2B2B2"></path></g></svg>`
  streamingChatAnswer: string = '';
  chatAnwserResponse: any;
  isListening: boolean = false;
  translateData$: Observable<any> | undefined;
  transcribedText: string = "";
  isFirstMessage: boolean = true;
  isLoading: boolean | undefined;
  private subscription: Subscription | undefined;
  promptMsg: string = '';
  answer: any;
  chatMsg: string = '';
  improvedPrompt: boolean | undefined;
  timeoutId: any;
  initial: string | undefined = '';
  showPromptImproverShelf: boolean = true;
  CurrentChatId: any;
  sessionId: string = '';
  response: ChatResponse | undefined;
  connectionIdNew: string | null = '';
  promptImproverHeaderText: string = '';
  staticText:any;
  constructor(private sanitizer: DomSanitizer, private _promptImproveService: PromptImproverService, private _fb: FormBuilder, private pubSubSignalRHandler : PubSubSignalRHandlerService,
    private signalRService: SignalRService, private wpubsubService: WpubsubService, private voiceRecognitionService: VoiceRecognitionService,private store: Store,private claraAiTranslatePipe: ClaraAiTranslatePipe) {
    this.chatMessages = [];
    this.request.ChatId = uuidv4();
    this.promptImproverForm = this._fb.group({ requestQuestion: [], });
  }

  promptImprover: any = {
   textAreaPlaceholder: 'Ask me anything...',
   promptImproverText: 'Prompt Improver',
   errorMsg: 'Apologies, I have no information about that. Please clear chat and try again.',
   forbiddenMsg: 'Apologies, I’m not able to answer that right now. Please try rephrasing your query in a different way or record your prompt in the SharePoint form so our product team can investigate the issue and provide a resolution.\n',
   busyMsg: 'Apologies, the system is experiencing a high load currently. Please try your query again in a minute.\n',
   tokenMsg: 'Apologies, you’ve requested a response larger than this model can handle. Please try your query with a different model that supports large data.\n',
  }

  ngOnChanges(changes: SimpleChanges): void {
    }
  onShelfClose(): void {
    this.visible = false;
    this.close.emit();
  }

  ngOnInit(): void {
    this.initiateSubscriptions();
     
    this.translateData$ = this.store.select(selectTranslation);
    this.translateData$.subscribe((data) => {
      let translatedText = this.claraAiTranslatePipe.transform('header.headerAppText', data);
      this.staticText=data;
      if(this.agentName){
         this.promptImproverHeaderText = this.agentName;
       }
       else{
         this.promptImproverHeaderText = this.translateText('promptImprover.promptImproverText',this.staticText);
       }
     console.log('data', data);
     console.log('translatedText', translatedText)
     });
     
     if(this.enableStreaming){
      console.log('insidengOninitdatabeforerecieveMessages:', 111);
     this.pubSubSignalRHandler.RecieveMessages(ChannelLists.ChatResponse, (data: any) => {
      console.log('insidengOninitdataafterReceivemessages:', data);
      if (this.CurrentChatId == data.content.id) {
        console.log('insidengOninitaftercurrentchatIdifcondition:', data);
      if(!!data.content.data){ 
        console.log('ngoninitbeforestreamingChatAnswer');
        this.streamingChatAnswer += data.content.data;// here result.answer in
        console.log('ngOnInitafterstreamingChatAnswer', this.streamingChatAnswer);
      } 
      } 
      });
    }
    
}

  initiateSubscriptions(): void {

      this.promptMsg = this.inputMsg;
      this.visible = true;
      this._promptImproveService.getSendPrompts(this.inputMsg, this.agentId ,this.agentName).subscribe({
        next: (sessionId) => {
          this.isLoading = true;
          this.sessionId = sessionId;
          this.sendChatMessage();
        },
        error: (err) => {
          // Handle the error as needed, e.g., show an error message to the user
        }
      });
    }
  getSanitizedSvg(svgCode: string): SafeHtml {
    return this.sanitizer.bypassSecurityTrustHtml(svgCode);
  }
  onKeypressChange(event: any): boolean {
    if (
      event.keyCode === 13 &&
      !event.ctrlKey &&
      !event.shiftKey // enter without ctrl or shift
    ) {
      if (!this.isLoading && this.promptImproverForm.controls['requestQuestion'].value) {
        this.sendChatMessage();
      }
      return false;
    } else if (
      (event.keyCode === 13 && !event.ctrlKey && !event.shiftKey) || // enter without ctrl or shift
      event.keyCode === 10 // newline
    ) {
      const requestQuestion = this.promptImproverForm.controls['requestQuestion'].value;
      this.promptImproverForm.controls['requestQuestion'].setValue(requestQuestion + '\n');
      return true;
    } else {
      return true;
    }
  }
  getUUID(): string {
    return uuidv4().replaceAll('-', '');
  }
  startListening(): void {
    this.voiceRecognitionService.init();
      this.voiceRecognitionService.start();
      this.isListening = true;
      this.subscription = this.voiceRecognitionService.speechInput().subscribe((text) => {
        this.transcribedText = text;
        this.promptImproverForm.controls['requestQuestion'].setValue(this.transcribedText);
    })
     }
  
  stopListening(): void {
       this.voiceRecognitionService.stop();
       
       this.isListening = false;
     }
  translateText(key: string, staticText: any): string {
      return this.claraAiTranslatePipe.transform(key, staticText);
    }
  sendChatMessage(): void {
    const guuid = this.getUUID();
    if(this.conversationStarter && this.isFirstMessage && !this.showInputMsg){
      this.promptMsg = '';
      this.chatMessages.push({
        msg: '',
        id: '0',
        role: 'user',
        showAcceptBtn: false
      });
      this.chatMessages.push({
        msg: this.conversationStarter,
        id: '0',
        role: 'system',
        showAcceptBtn: false
      });
      this.isFirstMessage = false;
      this.isLoading = false;
    }
    else {
      if(this.showInputMsg){
        this.isLoading = false;
        this.promptMsg = '';
        this.conversationStarter = '';
      }
    if (this.promptMsg) {
      this.chatMsg = this.promptMsg
    }
    else {
      this.chatMsg = this.promptImproverForm.controls['requestQuestion'].value.replace(
        /\n/g,
        ''
      )
    };

    this.promptMsg = '';
    this.chatMessages.push({
      msg: String(this.promptMsg ? this.promptMsg : this.chatMsg).replace(
        /\n/g,
        '<br>'
      ),
      id: '0',
      role: 'user',
      showAcceptBtn: false
    });
    this.chatMessages.push({
      msg: '',
      id: '0',
      role: 'system',
      showAcceptBtn: false
    });
    this.scrollToBottom();
    if(this.isListening){
      this.stopListening();
      this.subscription?.unsubscribe();
      }
    this.promptImproverForm.controls['requestQuestion'].reset();

    this.request.history?.push({ user: this.chatMsg, bot: '' });
    this.request.ChatId = guuid;
    this.request.ChatHistoryId = guuid;
    this.CurrentChatId = guuid;
    this.promptImproverForm.controls['requestQuestion'].setValue('');
    this.isSendButtonClick = true;
    this.streamingChatAnswer = '';
    this.chatAnwserResponse = {}
    this.request.chatSessionId = this.sessionId;
    this.request.EnableStreaming = this.enableStreaming;
    this.request.promptPersonaId = this.promptPersonaId;
    this.request.dataSourceId = this.dataSourceId;
    this.request.agentId = this.agentId;
    this.isLoading = true;
     this.request.connectionId = this.pubSubSignalRHandler.getConnectionId();
      if (this.sessionId) {
      if(this.enableStreaming){
      this._promptImproveService.getImprovedPrompts(this.request, this.corelationSessionId).subscribe({
        next: (response: ChatResponse) => {
          console.log('responseofgetImprovedPrompts:', response);
          //"ChatResponse" remove the harcoding value and use it from the services.
          this.pubSubSignalRHandler.RecieveMessages("ChatResponse" , (data: any) => {
            console.log('dataofrecieveMessagesinsendChatMessage:', data);
            if (this.CurrentChatId == data.content.id) {
              console.log('insendchatmsgaftercurrentchatidifcondition');
            if(!!data.content.data){ 
              console.log('insendchatmessagebeforestreamingchatanswer');
              // this.streamingChatAnswer += data.content.data; // here result.answer in
              console.log('insendchatmessageafterstreamingchatanswer',this.streamingChatAnswer);
            } 
            } 
            });
          // this.streamingChatAnswer = response.answer;
          // this.response = response;
          this.saveChatToList();
        },
        error: (error: HttpErrorResponse) => {
          if (
            this.chatMessages[this.chatMessages.length - 1].msg === '' &&
            this.chatMessages[this.chatMessages.length - 1].id === '0'
          ) {
            this.chatMessages.pop();
          }
          this.chatMessages.push({
            msg:
              error.status == 0
                ? this.translateText('promptImprover.forbiddenMsg',this.staticText)
                : error.status == HttpStatusCode.TooManyRequests
                  ? this.translateText('promptImprover.busyMsg',this.staticText)
                  : error.status == HttpStatusCode.BadRequest &&
                    JSON.parse(error?.error?.detail)?.error?.code?.includes(
                      'context_length_exceeded'
                    )
                    ? this.translateText('promptImprover.tokenMsg',this.staticText)
                    : this.translateText('promptImprover.errorMsg',this.staticText),
            id: '0',
            role: 'system',
            errorCode: 0,
            showAcceptBtn: false
          });
          this.isSendButtonClick = false;
          this.scrollToBottom();
          this.isLoading = false;
          

          // Handle the error as needed, e.g., show an error message to the user
        }
      });
    }
    else{
      this._promptImproveService.getImprovedPrompts(this.request, this.corelationSessionId).subscribe({
        next: (response: ChatResponse) => {
          this.streamingChatAnswer = response.answer;
          this.response = response;
          this.saveChatToList();
        },
        error: (error: HttpErrorResponse) => {
          if (
            this.chatMessages[this.chatMessages.length - 1].msg === '' &&
            this.chatMessages[this.chatMessages.length - 1].id === '0'
          ) {
            this.chatMessages.pop();
          }
          this.chatMessages.push({
            msg:
              error.status == 0
                ? this.translateText('promptImprover.forbiddenMsg',this.staticText)
                : error.status == HttpStatusCode.TooManyRequests
                  ? this.translateText('promptImprover.busyMsg',this.staticText)
                  : error.status == HttpStatusCode.BadRequest &&
                    JSON.parse(error?.error?.detail)?.error?.code?.includes(
                      'context_length_exceeded'
                    )
                    ? this.translateText('promptImprover.tokenMsg',this.staticText)
                    : this.translateText('promptImprover.errorMsg',this.staticText),
            id: '0',
            role: 'system',
            errorCode: 0,
            showAcceptBtn: false
          });
          this.isSendButtonClick = false;
          this.isLoading = false;
          
          this.scrollToBottom();
          

          // Handle the error as needed, e.g., show an error message to the user
        }
      });
    }
      this.request.history = [];
      
      this.isSendButtonClick = false;
    }
  }
  }
  saveChatToList() {
    let msgIndex = this.chatMessages.findIndex(
      (item) => item.id == this.chatAnwserResponse.id
    );
    if (this.chatMessages[this.chatMessages.length - 1].msg === '' &&
      this.chatMessages[this.chatMessages.length - 1].id === '0'
    ) {
      this.chatMessages.pop();
      this.promptMsg = '';
      msgIndex = this.chatMessages.length - 1;
    }
    let regex = /^[^*]*\*[^*]*\*[^*]*$/
    this.improvedPrompt = false;
    let matches = this.streamingChatAnswer.match(regex);
    if (matches != null) {
      this.improvedPrompt = true;
    }
    this.chatMessages.push({
      msg: this.streamingChatAnswer,
      id: this.response?.chatId,
      role: 'system',
      showAcceptBtn: this.improvedPrompt
    });
    this.isLoading = false;
    this.onScroll();
  }

  scrollToBottom(): void {
    setTimeout(() => {
      if (this.promptWindowDiv)
        this.promptWindowDiv.nativeElement.scrollTop =
          this.promptWindowDiv.nativeElement.scrollHeight;

    });
  }

  onScroll() {
    // Check if user has scrolled to bottom
    const scrollHeight = this.promptWindowDiv?.nativeElement.scrollHeight;
    const scrollTop = this.promptWindowDiv?.nativeElement.scrollTop;
    const offsetHeight = this.promptWindowDiv?.nativeElement.offsetHeight;
    if (scrollHeight - scrollTop === offsetHeight) {
      this.scrollToBottom();
    }
  }

  AcceptClick(id: string | undefined, msg: string) {
    let regex = /\*(.*?)\*/;
    let matches = msg.match(regex);
    if (matches != null) {
      msg = matches[1];
      this.acceptedResponseEvent.emit(msg);
      this.visible = false;
    }
  }
  onReject() {
    this.visible = false;
    this.close.emit();
  }



  ngOnDestroy() {
    if (this.subscription) {
      this.subscription.unsubscribe();
    }
  }
}