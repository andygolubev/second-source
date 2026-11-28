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
- **THEN** the map labels the timeline as discovery, shows recorded UTC times and identifies the missing publication dates. Where a provider supplies an estimated publication or update date, the reader can distinguish it from a discovery time.

#### Scenario: Open a sparse or undated map

- **WHEN** a map contains zero records, one record or undated records
- **THEN** the timeline remains visible. An empty map shows an empty state, undated records remain accessible and replay is disabled when there are fewer than two stops.
