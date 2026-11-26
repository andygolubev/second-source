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
