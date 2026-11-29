# investigation-reader

## ADDED Requirements

### Requirement: Prepared investigation

The reader SHALL open the measured 19% finding offline, switch between it, the 24% forecast and 20% retrospective estimate, inspect a passage and compare labeled baseline and what-if results by keyboard.

#### Scenario: Prepared investigation in an investigation

- **WHEN** the user sets aside METR’s study
- **THEN** the view reads “No verified origin found in this investigation.” and offers restoration

### Requirement: Research and retrieval

The reader SHALL search indexed passages and see graph-derived research questions for unresolved or singly supported claims.

#### Scenario: Research and retrieval in an investigation

- **WHEN** a single collection supports the selected claim
- **THEN** the reader sees the reason and a targeted replication search

### Requirement: Portable investigation

Each case SHALL have a consistent downloadable store and reproducible counts outside the application.

#### Scenario: Portable investigation in an investigation

- **WHEN** a judge downloads a case and opens it with the pinned Python SDK
- **THEN** the documented query reproduces the visible count

### Requirement: Timeline on every map

The reader SHALL place source cards above or below their recorded date on a single horizontal time axis in every map. Time SHALL advance left to right on desktop and mobile. Narrow viewports SHALL allow horizontal scrolling. Cards sharing a date SHALL share its segment, with undated cards in a distinct group. Readers SHALL be able to select a stop by keyboard or touch and replay maps with multiple stops.

#### Scenario: Follow a story over time

- **WHEN** a reader selects a publication day
- **THEN** the map shows records through that day, including records tied on the same day. An evidence path appears once every reporting document on it can be dated by the selected day. The visible path count changes independently of the investigation’s evidence totals.

#### Scenario: Open a live investigation without publication dates

- **WHEN** the store contains discovery times and lacks source dates
- **THEN** the Published timeline groups those pages under “Date unknown”. Retrieval times remain available in page details. An estimated publication or update date is labeled as an estimate.

#### Scenario: Open a sparse or undated map

- **WHEN** a map contains zero records, one record or undated records
- **THEN** the timeline remains visible. An empty map shows an empty state, undated records remain accessible and replay is disabled when there are fewer than two stops.

### Requirement: Investigation navigation

Every reader SHALL offer a right-aligned Open investigations menu with links to the active workspace’s saved investigations and an indication of the current saved case. New investigation SHALL open a blank prompt dialog on the current page and focus its input.

#### Scenario: Start with a blank workspace

- **WHEN** a reader opens home on a fresh installation, revisits home with saved investigations, or follows a retired case link
- **THEN** home offers a new blank investigation and a separate demo gallery, with no case selected or created. Startup adds no example stores to the active workspace.

#### Scenario: Inspect a genuine gallery run

- **WHEN** the reader opens a gallery example offline
- **THEN** its stored live run, findings, sources, passages, and Relate export are available without provider calls. Rerunning its claim in live mode starts a fresh investigation with a separate budget.

#### Scenario: Clear the saved case list

- **WHEN** the owner resets a stopped native workspace
- **THEN** its active case files move to a local archive, the saved list becomes empty, and the gallery remains available.

#### Scenario: Choose a story by its timeline

- **WHEN** a reader compares featured investigations
- **THEN** each preview shows the dated coverage span and distinct source pages and matched passages across all its saved searches. Undated pages count toward coverage and have no dated stop. Links in passages remain distinct from pages the application read.

#### Scenario: Start from a repost map

- **WHEN** the reader opens New investigation and then dismisses it
- **THEN** the same map, URL and selected source remain in place and focus returns to the launch button

### Requirement: Evidence in the live source map

The live map SHALL show the claim’s counts, source review states, available exclusions and export action. The inspector SHALL identify the measurement, study and collection traced from a reviewed passage under the selected exclusion.

#### Scenario: Challenge verified evidence in place

- **WHEN** a reader sets aside the only supporting study on the live map
- **THEN** the map shows zero verified origins alongside the baseline, the passage inspector reflects the exclusion, and restoring the baseline restores its verified evidence
