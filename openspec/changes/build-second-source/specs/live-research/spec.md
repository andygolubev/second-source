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

The live investigation dialog SHALL show provider activity during a search, including the search service, each page being retrieved, and the model checking its passages. The dialog SHALL show outcomes and allow the reader to inspect the activity before opening the investigation.

#### Scenario: Inspect work while extraction runs

- **WHEN** Tavily finishes retrieving a page and a Nebius call for that page is still running
- **THEN** the reader can see the completed retrieval, the page and model, and the active inference step before the investigation finishes

### Requirement: Human attribution review

A live investigation SHALL retain quote-matched candidates for review and accept a human decision to associate a passage with an earlier reporting passage, a known measurement or a documented analysis and collection. A new collection SHALL require explicit confirmation and a written scope and attribution rationale.

#### Scenario: Review a new collection

- **WHEN** a reviewer identifies a study and measurement but leaves confirmation of separate collection unchecked for a previously unknown cohort
- **THEN** the entire review rolls back, the passage remains pending and the verified-origin count stays unchanged
