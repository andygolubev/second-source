# live-research

## ADDED Requirements

### Requirement: Bounded discovery

Live mode SHALL use explicit backend file credentials, bounded Tavily Search and Extract and schema-validated Nebius candidates. It SHALL preserve original URLs, distinct reprints, available canonical URLs and retrieval metadata.

#### Scenario: Bounded discovery in an investigation

- **WHEN** Tavily supplies a snippet but extraction fails
- **THEN** the URL and unresolved status remain inspectable without a verified measurement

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
