import { Component, OnInit } from '@angular/core';

@Component({
  selector: 'lib-tier-one-prompt',
  templateUrl: './tier-one-prompt.component.html',
  styleUrl: './tier-one-prompt.component.css'
})
export class TierOnePromptComponent implements OnInit{
  ngOnInit(): void {
    
  }






















































  data:any = [
    {
        "guid": "0542658E-8CBA-4B80-A863-6F66F082DD74",
        "id": "T1-01",
        "convoStyle": "Focused",
        "largeInputs": "No",
        "model": "GPT-4o",
        "maxResponse": "Default",
        "primaryCategory": "Controls",
        "subCategory": "PRPs",
        "prompt": "The audit team is reading process narratives and/or walkthrough notes to identify relevant process risk points around understanding likely sources of misstatement. Use the KAEG guidance included below to guide your response. Please ask me the following questions individually, one at a time and wait for my reply before asking the next.\r\n\r\nOnce I provide responses to each question, identify relevant process risk points. \r\n\r\n1. What process is this related to? \r\n\r\n2. Provide the process narrative/walkthrough transcript/walkthrough notes/or text from KCw 3.1.X Understanding < Walkthrough steps 'Perform procedures to understand the step in the process, including the transaction(s) traced' textbox and 'Additional narrative description' \r\n\r\nKAEG-P (US), AS 2201.34.43 | 3.1 | \"How do we identify PRPs?\" \r\n\r\nHow do we identify PRPs?  \r\n\r\n\r\nWe identify PRPs as part of our understanding of a process and link them to relevant RMMs.  \r\n\r\nWe identify PRPs in either: \r\n\r\n• our flowcharts (supplemented by a description outside the flowchart when necessary); or \r\n\r\n• a process narrative. \r\n\r\nWhen we identify PRPs, they are in sufficient detail to allow a reviewer to understand the specific condition that allows for a material misstatement to be introduced in the process. The specificity and clarity with which we define an identified PRP is key to our ability to identify relevant process control activities that respond appropriately to that specific PRP. \r\n\r\nPRPs are likely to be more detailed than the associated RMMs as a PRP is intended to describe the 'where' and the 'how' a misstatement could occur in the process. \r\n\r\nPoorly worded PRP \r\n\r\nBetter \r\n\r\nAccounts payable and accrual balances (A/P and Accruals) are incomplete \r\n\r\nInvoices are received in the mail after period end that relate to the current period but are not accrued for in the correct period. [CEA of A/P and Accruals.] Significant agreements contain embedded derivatives, leases, contingencies, guarantees, and/or consolidation issues that are not identified and accounted for appropriately. [CEA of A/P and Accruals; C of Derivative Assets/Liabilities; C of Capital Leases; C of Derivatives, Lease, Guarantee and Consolidation Disclosure Matters.]   \r\n\r\nExpenditures are overstated  \r\n\r\nDuplicate vendor invoices are paid. [E of Expenses.] \r\n\r\n\r\nAccounts payable is not accurately presented in the financial statements.  \r\n\r\nReceivables and accounts payable are inappropriately presented net (i.e., offset). [P of Receivables and A/P.] Debit balance inappropriately exist within the accounts payable balance that is ultimately recorded on the financial statements (i.e., debit balances exist in the accounts payable sub-ledger). [P of A/P.] \r\n\r\n\r\nSelling, general and administrative expenses are incomplete. \r\n\r\nVendor invoices are not submitted on a timely basis to the accounts payable department by various corporate head office departments, and thus are not recorded in the correct period. [CEA of SG&A Expenses and A/P.] \r\n\r\n\r\nWhen documenting PRPs, we do not anchor to PRPs identified in prior year audits. Management's processes frequently change due to changes in the business, changes in IT systems, changes in personnel, etc. \r\n \r\n\r\nWhere might PRPs occur in a process? \r\n\r\nThere are many points in a process where PRPs may occur. When identifying PRPs, we pay particular \r\n\r\nattention to circumstances where PRPs are more likely, such as: \r\n\r\n• how data: \r\n\r\n- enters an IT system; \r\n\r\n- is stored within the IT system; \r\n\r\n- may be accessed or transferred to another system; \r\n\r\n• points in the process at which data is summarized, accumulated, subjected to calculations or otherwise manipulated; \r\n\r\n• manual processes that affect the data (e.g. manual journal entries); \r\n\r\n• management review processes over the data ; \r\n\r\n• judgments made by management in determining: \r\n\r\n- whether or not to adjust data; and \r\n\r\n- the amount of any adjustments; \r\n\r\n• how data is affected when it is summarized for inclusion in the financial statements (e.g. top-side entries during the period-end financial reporting process).",
        "promptTier": "Tier 1",
        "purpose": "Suggest PRPs using process narratives and/or walkthrough notes. Engagement teams may compare the output against previously identified PRPs in the process to assess completeness.",
        "personaId": 2,
        "persona": "US Audit Persona",
        "dbPersonaName": "US Audit Persona",
        "customPersonaDescription": "This persona is used to assist on queries that relate to the performance of an audit. The persona includes the following:\r\nAid in drafting memos, audit programs, and audit plans in a professional tone.\r\nDraft relevant audit procedures or standards ensuring a meticulous approach.\r\nFollow a methodical step-by-step approach.\r\nGenerate clear and concise responses.\r\nGenerate accurate responses.\r\nGenerate your responses in a polite and professional tone.",
        "tags": "PCAOB",
        "year": "2023"
    },
    {
        "guid": "9124A3C3-ECD6-4F0F-BC04-932FFA829006",
        "id": "T1-05",
        "convoStyle": "Focused",
        "largeInputs": "No",
        "model": "GPT-4o",
        "maxResponse": "Default",
        "primaryCategory": "Controls",
        "subCategory": "Information",
        "prompt": "The audit team is documenting the information used by the control operator to perform the control activity.  Please ask me the following questions individually, one at a time and wait for my reply before asking the next. After I provide the responses, identify the information used by the control operator to perform the control activity, denoting whether the information is used by the control operator or the information is the subject of the control. Use the KAEG guidance included below to guide your response. If identified information is contained within a single report, schedule or document, please only list that report, scheduled, or document.\r\n\r\n1. Insert control name at the top of the control D&I screen\r\n\r\n2. Insert control attributes from 'Understand how the process control activity is performed' in the control 1. D&I screen\r\n\r\n\r\nKAEG Guidance:\r\nAS 2110 [PCAOB (US) | 1351]\r\n\r\nWhy do we do this?\r\nControl activities often use multiple sources of information to achieve their desired objective. Some of this\r\ninformation is the subject of the control activity itself, and some is relied on by the entity to perform the\r\ncontrol activity.\r\nWhen a control activity relies on information not subject to one or more of the control's attributes, we\r\nevaluate the relevance and reliability of that information because it is important to the design and effective\r\noperation of the control (i.e., its ability to achieve the desired objective).\r\n\r\nExecute the Audit\r\n\r\nWhen does a control activity rely on the relevance and reliability of information to achieve its objective? \r\nA control relies on the relevance and reliability of information when information is used by the control\r\noperator as part of the control activity in order to achieve its objective - e.g. to address the process risk\r\npoints (PRPs).\r\n\r\nFor example, suppose a control operator uses an exception report to identify and investigate\r\ninstances where a customer has exceeded their credit limits and to analyze reserves for a\r\nspecific customer (the control activity). The control operator relies on the exception report in order to achieve the objectives of the control activity. \r\n\r\nA control operator does not rely on the relevance and reliability of information when the information is the subject of one or more of the control's attributes. \r\n\r\nFor example, in order to address the RMM \"Cash and cash equivalent balances are not accurately recorded or do not exist\", we identify a process control activity where the control operator reconciles the balance of a cash account per the general ledger to the balance of a cash account per the bank statements. The control operator does not rely on the relevance and reliability of the cash balance per the general ledger, as the cash balance per the general ledger is the subject of the control itself. However, the control operator does rely upon the bank statement, the listing of deposits and wires (receipts) in transit and the listing of checks and wires (disbursements) outstanding when performing the control activity. In other words, the control activity relies on the relevance and reliability of this information to achieve its objectives.\r\n\r\nWhat types of information can the performance of a control activity rely on? \r\nA control activity can rely on information from:\r\n• reports generated directly from IT systems (i.e. system-generated reports);\r\n• reports generated using report writers that interface with IT systems (i.e. custom reports);\r\n• schedules created using end-user computing applications (i.e. end-user computing schedules);\r\nand\r\n• information created by external information sources (e.g. management's experts, information\r\nproviders).",
        "promptTier": "Tier 1",
        "purpose": "Read the control name and attributes to identify potential information involved in a control and separate the information it into categories:\r\n\t- Information used by the control operator\r\n\t- Information that is the subject of the control\r\n\r\n[NOTE: The prompt results may vary depending on the level of detail included in the control attributes]",
        "personaId": 2,
        "persona": "US Audit Persona",
        "dbPersonaName": "US Audit Persona",
        "customPersonaDescription": "This persona is used to assist on queries that relate to the performance of an audit. The persona includes the following:\r\nAid in drafting memos, audit programs, and audit plans in a professional tone.\r\nDraft relevant audit procedures or standards ensuring a meticulous approach.\r\nFollow a methodical step-by-step approach.\r\nGenerate clear and concise responses.\r\nGenerate accurate responses.\r\nGenerate your responses in a polite and professional tone.",
        "tags": "PCAOB",
        "year": "2023"
    }
    ]
}
