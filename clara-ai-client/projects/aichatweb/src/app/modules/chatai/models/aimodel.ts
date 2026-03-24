// import { DatasourceFilterModel } from "../../shared/models/datasource-filter-model";
// import { DatasourceModel } from "../../shared/models/datasource-model";
// import { QuestionModel } from "../../shared/models/mock-data-model";
// import { PromtPersonaModel } from "../../shared/models/prompt-persona-model";
// import { FeedBack } from "./chat-history";

// export const enum Approaches {
//     RetrieveThenRead = "rtr",
//     ReadRetrieveRead = "rrr",
//     ReadDecomposeAsk = "rda"
// }

// export type AskRequestOverrides = {
//     semanticRanker?: boolean;
//     semanticCaptions?: boolean;
//     excludeCategory?: string;
//     top?: number;  
//     promptTemplate?: string;
//     tryGPT4:boolean;    
//     usePublicData:boolean;
//     evaluatorKey : string;
//     Language : string;
//     QuerySpeller : string;
//     ModifiedKeyword : string;
//     Configuration : string;
// };

// export class AskResponse  {
//     SessionId:string="";
//     Id:string="";
//     question:string="";  
//     answer: string='';
//     thoughts: string ="";
//     data_points: string[]=[];
//     error?: string;
//     suggestion?:QuestionModel[]=[];
//     viewAnalysisBox:boolean=true;
//     feedBack:FeedBack= new FeedBack;
//     EvaluatorAnswer : string = '';
//     citationResults:any ;
//     IsError:boolean=false;
// };

// export class ChatTurn  {
//     user: string="";
//     bot?: string="";
// };

// export class ChatRequest  {
//     history: ChatTurn[]=[];
//     approach ?: Approaches;
//     overrides?: AskRequestOverrides;
//     promptPersona?:PromtPersonaModel;
//     datasource?:DatasourceModel;
//     DatasourceFilters? : DatasourceFilterModel;
// };
// export class UserChatSession
// {
//     SessionId:string="";
//     Name:string="";
//     CreatedDate:string="";
//     IsActive:boolean=false;
//     DataSourceId:string="";
//     PromptPersona:PromtPersonaModel= new PromtPersonaModel();  
//     answers:Array<AskResponse> = new Array<AskResponse>();
//     DatasourceFilters? : DatasourceFilterModel;
//     IsChatGPT4 : boolean = false;
// }


