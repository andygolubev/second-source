# live-research

## ADDED Requirements

### Requirement: Bounded discovery

Live mode SHALL use explicit backend file credentials, bounded Tavily Search and Extract and schema-validated Nebius candidates. It SHALL preserve original URLs, distinct reprints, available canonical URLs and retrieval metadata.

#### Scenario: Bounded discovery in an investigation

- **WHEN** Tavily supplies a snippet but extraction fails
- **THEN** the URL and unresolved status remain inspectable without a verified measurement

#### Scenario: Start or extend an open-web investigation

- **WHEN** a reader launches a search and a search call remains
- **THEN** use the reader's question and claim context in an unrestricted general web search. Consider up to ten results per search, including official websites, research and news. A saved social attribution shall not replace the reader's new question. If only social pages surface, the planner can seek other websites or resolve an explicit attribution within the existing budget.

#### Scenario: Follow a web citation

- **WHEN** a checked passage contains a link to a public page absent from the search results
- **THEN** offer that URL and its citing passage to the planner. If opened, the target consumes one of the five page reads. The map links the two pages through the citing passage. A link by itself contributes zero verified origins.

### Requirement: Review and persistence

Each candidate SHALL identify its page, scope, attribution and a short verbatim passage validated against retrieved text. A schema-validated automatic assessment SHALL explain how that passage bears on the literal claim.

#### Scenario: Review and persistence in an investigation

- **WHEN** a second extraction fails after the first page was committed and the batch is retried
- **THEN** the first page is preserved exactly once, the failure has a visible status and provider output cannot execute queries

### Requirement: Live research activity

The live investigation dialog SHALL show the active operation, the page being read or checked, and each completed step. Interface labels SHALL use plain language and omit provider names and model identifiers. When the results are ready, the dialog SHALL close automatically and move keyboard focus to the source map.

#### Scenario: Inspect work while extraction runs

- **WHEN** Tavily finishes retrieving a page and a Nebius call for that page is still running
- **THEN** the reader sees the page title and domain, a completed retrieval step, and an active quotation check

#### Scenario: Open the results

- **WHEN** a search finishes, including a search with unresolved requests or zero pages
- **THEN** its source map or empty result appears without a second click, with failed run outcomes available in search history

#### Scenario: Keep a failed launch editable

- **WHEN** the launch request fails before returning an investigation
- **THEN** the dialog keeps the question and displays the error so the reader can retry

### Requirement: Automatic assessment

A live investigation SHALL select passages by source-local identifiers and retain their server-supplied text, source, scope, verdict, explanation and assessing model. A separate planner SHALL compare quotations across sources to produce a cited claim-level finding or an inconclusive result. Neither operation SHALL add a verified observation collection. Historical passages MAY be assessed on explicit request, without a new web search.

#### Scenario: Announcement and instrument differ

- **WHEN** a U.S. device clearance announcement states one eligibility threshold and the formal decision states another
- **THEN** seek the decision within the existing budgets and show both thresholds with inspectable citations, or report the formal scope unresolved if the record is unavailable

#### Scenario: Invalid excerpt identifier

- **WHEN** an assessor references text that the server did not supply for this document
- **THEN** discard the reference, preserve other valid findings, and mark an entirely unusable response inconclusive

#### Scenario: Detect a comparison with a different device

- **WHEN** the cross-source check finds that a matched excerpt describes a predicate device or a different population
- **THEN** it can correct that passage’s verdict and explanation while preserving its first assessment and quotation

#### Scenario: Inspect an older case

- **WHEN** a reader opens an older investigation with unassessed text
- **THEN** identify those quotations as unassessed and offer a bounded automatic check in live mode, with no spending on page load

### Requirement: Adaptive research depth

The server SHALL admit live sources individually. The planner SHALL select an eligible shortlist ID, stop with references to the claim's stored passages, or explain that no useful lead remains. Unread entries SHALL contribute zero pages on the map. With one lead and no passages to assess, the server MAY read the lead directly.

#### Scenario: Stop on sufficient material

- **WHEN** the planner judges that a primary-source passage covers the question and references its valid passage ID
- **THEN** the run saves the stopping reason and cited passage, the map lets the reader inspect the citation, and further shortlist pages are neither imported nor fetched

#### Scenario: Continue across a gap

- **WHEN** a material detail or conflicting attribution remains unresolved
- **THEN** the planner may select a remaining page that addresses it, with its reason visible in the activity and page details

#### Scenario: Bound the investigation across launches

- **WHEN** five distinct live sources have been admitted or five reads have been reserved, including failed attempts
- **THEN** an extension, restart or higher configured limit cannot admit another source or initiate another paid call for that investigation. Existing prepared references remain inspectable.

#### Scenario: Recover an invalid first source choice

- **WHEN** the first source selector returns malformed output or an unknown ID before any page is read
- **THEN** discard its selection and read the first eligible web result in search rank order within the existing budgets. Record the fallback on the page. A subsequent finding still requires checked passages.

#### Scenario: Distinguish an interruption from empty discovery

- **WHEN** discovery finds eligible URLs but reading stops before a page is admitted
- **THEN** the map shows the interruption and search history reports the number of eligible results and pages selected. Historical runs without a recorded shortlist count retain an unknown count.

#### Scenario: Reject an invalid evidence decision

- **WHEN** the evidence planner proposes an unlisted source, malformed output or a sufficiency decision without a valid stored passage
- **THEN** the run records an incomplete outcome, keeps previously imported pages and creates no evidence relationship for that decision

### Requirement: Trace a reported public statement

The system SHALL distinguish reporting editions, credited reporting organizations, and verified original statements. A statement SHALL have a stable platform permalink. Its existence and publication time SHALL be shown with the retrieved record that establishes them. Statement records and measurement origins have different units.

#### Scenario: A single edition quotes another platform

- **WHEN** several assessed passages on one page quote the same public statement
- **THEN** the finding counts one cited document, opens the operative quotation with its context, and shows the attributed speaker and platform. An unresolved attribution prompts a bounded lookup of the quoted words, speaker and date even when the reporting page was classified as firsthand.

#### Scenario: An archive preserves an inaccessible original

- **WHEN** a retrieved archive identifies the original permalink, matches the speaker and quoted words, and supplies the original publication date
- **THEN** the reader can inspect that archive passage and open the attributed URL. A failed direct read remains visible. Direct and archived records of the same post count as one original statement.

#### Scenario: A credited wire copy and a demand for action

- **WHEN** a news service's report and a republication bearing its byline or wire dateline are both cited
- **THEN** the map shows two documents and one credited reporting source. A request for someone's resignation alone supplies insufficient evidence for a claim that the employer fired them.
