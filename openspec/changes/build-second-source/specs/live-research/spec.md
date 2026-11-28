# live-research

## ADDED Requirements

### Requirement: Bounded discovery

Live mode SHALL use explicit backend file credentials, bounded Tavily Search and Extract and schema-validated Nebius candidates. It SHALL preserve original URLs, distinct reprints, available canonical URLs and retrieval metadata.

#### Scenario: Bounded discovery in an investigation

- **WHEN** Tavily supplies a snippet but extraction fails
- **THEN** the URL and unresolved status remain inspectable without a verified measurement

### Requirement: Review and persistence

Each candidate SHALL identify its page, scope, attribution and a short verbatim passage validated against retrieved text. Candidate interpretation SHALL require review before it can establish support.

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

### Requirement: Human attribution review

A live investigation SHALL retain quote-matched candidates for review and accept a human decision to associate a passage with an earlier reporting passage, a known measurement or a documented analysis and collection. A new collection SHALL require explicit confirmation and a written scope and attribution rationale.

#### Scenario: Review a new collection

- **WHEN** a reviewer identifies a study and measurement but leaves confirmation of separate collection unchecked for a previously unknown cohort
- **THEN** the entire review rolls back, the passage remains pending and the verified-origin count stays unchanged
