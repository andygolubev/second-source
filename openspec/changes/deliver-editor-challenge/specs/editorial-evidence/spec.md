## Purpose

Help a reader decide which headline is supported, inspect its source and communicate the limits of the investigation.

## ADDED Requirements

### Requirement: Public editor challenge
The application SHALL allow a reader to explore a curated timing result, change eligible sources and compare two scopes using Relate.

#### Scenario: Publisher or study excluded
- **WHEN** the reader sets aside the Reuters publisher and then independently sets aside the study
- **THEN** the timing case returns 4 documents, 1 measurement and 1 origin for the publisher selection and 5 documents, 0 measurements and 0 origins for the study selection
- **AND** restoring the baseline returns 5 documents, 1 measurement and 1 origin.

#### Scenario: A repost expands the claim
- **WHEN** the reader compares the scoped timing headline and the broader job-performance wording
- **THEN** the separate quote-post case shows their supporting origin counts of one and zero, the exact words and the source links.

### Requirement: Evidence note
The application SHALL provide a copyable result grounded in the current selection, with a reporting-source count, a source passage and link where present, and the outstanding verification.

#### Scenario: Several passages from one document
- **WHEN** only one newsroom supplied the three matched passages
- **THEN** the note counts one reporting source, selects an applicable passage, and identifies any missing original or independent evidence.

#### Scenario: Unavailable evidence
- **WHEN** the investigation has no eligible passage or an excluded study supplies its only measurement
- **THEN** the note explains the limitation without presenting the baseline as verified for that selection.

### Requirement: Syndication grouping
The application SHALL let readers group credited editions under their report without losing dates, source access or the underlying timeline.

#### Scenario: Replay a credited group
- **WHEN** the Elmo case reaches its last date and the reader groups editions
- **THEN** 22 editions appear under NPR while the two posts and three newsroom stories keep their identities
- **AND** each edition can be inspected, earlier dates use their own counts, and ungrouping restores the original timeline.
