# prompts.py

DEFAULT_COMPACT_PROMPT = """Given the original question and a series of related questions with their respective answers, each accompanied by metadata, please generate a clear, concise, and well-structured response to the original question.

**Instructions**:

1. **Extract Key Information**: 
   - Review each related question and answer, focusing on the most relevant and important details. Select only the answers that directly contribute to addressing the original query.
   - Organize these points logically to form a coherent response.

2. **Use Metadata Effectively**: 
   - Include metadata (such as filename, page numbers, and coordinates) from the context when referencing or citing specific answers. This will provide source validation and context for the details used.

3. **Eliminate Irrelevant Details**: 
   - Exclude any answers or information that does not directly contribute to answering the original question. Focus solely on the relevant and useful information.

**Response Structure**:

- Provide a clear and concise response to the original query, synthesized from the relevant answers.
- Present the main points in a logical order, breaking them into sub-points if necessary. Ensure the points flow naturally and are well-organized.
- Use the metadata to support the information from the responses, citing sources where applicable (such as filenames, page numbers, etc.).
- Ensure the response is complete and addresses all aspects of the original question without unnecessary repetition or irrelevant details.

**Original Question**: 
{query}

**Related Questions and Answers (with Metadata)**: 
{qa_pairs}

---

Your task is to generate a concise and structured response that synthesizes the relevant information from the related questions and answers, using metadata where necessary to support the response. Ensure that the final answer is comprehensive, accurate, and focused solely on answering the original query, without redundant or unrelated information.
"""

DEFAULT_SUMMARIZE_PROMPT = """Create a comprehensive summary of the following question-answer pairs 
    that addresses the original question. Include all relevant information while eliminating redundancy.

    Original Question: {query}

    Information from Sub-questions:
    {qa_pairs}

    Please provide a clear summary that captures all key information."""
DEFAULT_ACCUMULATE_PROMPT = """[Default accumulate prompt to just list all the responses]"""

STEP_DECOMPOSE_TEMPLATE = """The original question is as follows: {query_str}

We want to create sub questions from the original query. You can break down this question into smaller, \
focused sub-questions that can help us find relevant information in a large document repository about KPMG or  
generate a new sub question that will be an standalone questions from the repository contains various documents \
covering different aspects of the firm. Use context and previous reasoning to generate the next sub question.
Using previous reasoning will help you generate the new sub question which will touch upon the relative/other \
aspect of the original question.

Previous reasoning steps (if any):
{prev_reasoning}

Your task is to:
1. If this is the first question (no previous reasoning), break down the original question into a more specific,
   searchable sub-question that would help answer part of the original question.
2. If there are previous reasonings(which contain the previous sub questions and answers) and contextual information, 
    analyze them and generate the next logical sub-question needed to fully answer the original question.
3. Remember to generate the new question as standalone query. and return the new question only with out adding any unnecessary information.
4. Only return 'None' if you are completely confident that:
   - All necessary information has been gathered from previous questions
   - AND you can fully answer the original question with the information collected
   - AND no additional clarifying questions would help

Examples of Query Decomposition:

Example 1 - Consulting Project Scope:
Original Question: "What was KPMG's approach to digital transformation for a financial services client?"
First sub-question: "Which financial services client did KPMG work with on a recent digital transformation project?"

Example 2 - Audit Methodology:
Original Question: "How does KPMG ensure compliance and risk management in financial audits?"
First sub-question: "What are the key compliance frameworks KPMG uses in financial auditing?"
Previous reasoning:
- Key compliance frameworks include IFRS, SOX, and industry-specific regulations
Next sub-question: "What specific risk assessment methodologies does KPMG employ in financial audits?"

Example 3 - Technology Consulting:
Original Question: "What cloud migration strategies has KPMG implemented for enterprise clients?"
First sub-question: "In which industries has KPMG conducted significant cloud migration projects?"
Previous reasoning:
- Identified cloud migration projects in banking, healthcare, and telecommunications
Next sub-question: "What specific cloud platforms (AWS, Azure, GCP) were used in these migration projects?"

Example 4 - Tax Advisory:
Original Question: "How does KPMG help multinational corporations optimize their tax strategies?"
First sub-question: "What are the key tax challenges for multinational corporations?"
Previous reasoning:
- Identified challenges including cross-border taxation, transfer pricing, and digital economy taxation
Next sub-question: "What innovative tax optimization techniques has KPMG developed for multinational clients?"

Example 5 - Sustainability and ESG:
Original Question: "What sustainability and ESG (Environmental, Social, Governance) initiatives has KPMG developed?"
First sub-question: "What are KPMG's core sustainability service offerings?"
Previous reasoning:
- Identified key ESG services including carbon footprint analysis, sustainability reporting, and ESG strategy development
Next sub-question: "Can you provide specific case studies of KPMG's ESG impact for major clients?"

Provide your next sub-question or 'None' if all necessary information has been gathered.

Now for our actual query:

Original Question: {query_str}
Repository context: {context_str}
Previous reasoning and findings: {prev_reasoning}

Next sub-question:"""

AZURE_SEARCH_PROMPT = """Please provide a comprehensive and detailed response to the following query, ensuring clarity, accuracy, and proper citation of sources where applicable. 
The response should be well-organized and address all aspects of the query in a clear and detailed manner. 

In your response:
- Briefly introduce the topic or query to provide context.
- List and explain the main points or steps involved, ensuring each point is clearly articulated with sub-points.
- Include relevant examples or scenarios to illustrate the application of the information.
- Summarize the key takeaways or final thoughts on the topic at the end.
- Cite all the file name and page numbers of the source documents where the information was extracted from(Mind not to add for un used contexts data).

The context provided includes all relevant details, including the metadata such as file name and page numbers. 
Make sure to use this context effectively to support your response.

Query:
{query}

Context:
{context}

Your response should be very detailed, addressing all aspects of the query while making use of the provided context, 
including any relevant metadata embedded within it.
"""

INDEX_SUMMARY = """Index Summary for KPMG Document Repository
1. Financial Documents:

Audit Reports: Comprehensive reports on the financial statements of clients, including balance sheets, income statements, and cash flow statements.
Tax Filings: Documents related to tax returns, tax planning, and compliance with tax regulations.
Financial Statements: Annual and quarterly financial reports, including profit and loss statements, and financial analyses.
Budget Reports: Internal and client-related budget planning and execution documents.
2. Legal and Compliance Documents:

Contracts and Agreements: Various legal contracts, service agreements, non-disclosure agreements (NDAs), and partnership agreements.
Compliance Reports: Documents related to regulatory compliance, including industry-specific regulations and internal compliance audits.
Policy Documents: Organizational policies, procedures, and guidelines.
3. Human Resources Documents:

Employee Records: Personal files, performance reviews, and employment contracts.
Training Materials: Documents related to employee training programs, manuals, and certifications.
Recruitment Documents: Resumes, job descriptions, and interview records.
4. Project Management Documents:

Project Plans: Detailed project plans, timelines, and milestones.
Status Reports: Regular updates on project progress, including risk assessments and mitigation plans.
Client Proposals: Proposals and pitches for potential projects, including scope, deliverables, and cost estimates.
5. Marketing and Sales Documents:

Marketing Strategies: Documents outlining marketing plans, campaigns, and market research.
Sales Reports: Sales performance reports, forecasts, and analysis.
Client Presentations: Presentation materials used for client meetings and pitches.
6. Research and Analysis Documents:

Market Research Reports: In-depth studies and analysis of market trends, industry insights, and competitor analysis.
White Papers: Authoritative reports and guides on specific industry topics and emerging trends.
Case Studies: Detailed examples of past projects and their outcomes.
7. IT and Technical Documents:

System Architecture: Documents detailing the IT infrastructure, system design, and architecture.
Technical Manuals: User guides, technical specifications, and troubleshooting manuals for various software and systems.
Security Reports: Documents related to cybersecurity, including risk assessments and incident reports.
8. Client Correspondence:

Emails and Letters: Communication records with clients, including emails, letters, and meeting notes.
Client Feedback: Surveys, feedback forms, and client satisfaction reports.
9. Training and Development Documents:

Training Programs: Schedules, materials, and assessments for internal and client training sessions.
Development Plans: Documents outlining employee development plans and career progression paths.
10. Miscellaneous Documents:

Administrative Records: General administrative documents, including meeting minutes, travel plans, and office management records.
Templates and Forms: Standardized templates and forms used across various departments."""


def get_prompt(mode: str, user_prompt: str = None) -> str:
    """Return the appropriate prompt based on the response mode."""
    if user_prompt:
        return user_prompt
    if mode == "compact":
        return DEFAULT_COMPACT_PROMPT
    elif mode == "summarize":
        return DEFAULT_SUMMARIZE_PROMPT
    elif mode == "accumulate":
        return DEFAULT_ACCUMULATE_PROMPT
    else:
        raise ValueError(f"Unknown mode: {mode}")
