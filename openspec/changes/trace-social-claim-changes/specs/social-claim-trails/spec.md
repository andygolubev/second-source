# Social claim trails

## Purpose

Help a reader reconstruct a claim's documented path across posts and judge whether the wording still fits the underlying evidence.

## ADDED Requirements

### Requirement: Documented references
The reader SHALL display a directed source relationship only when the source material establishes a quote, repost or explicit citation. The reader SHALL be able to inspect the source, destination, relationship kind and supporting record. Chronology alone SHALL leave attribution unresolved.

#### Scenario: Two siblings quote one announcement
- **WHEN** two later posts embed the same earlier post
- **THEN** the graph links each later post to that original and shows both branches independently

#### Scenario: Similar sentence with no reference
- **WHEN** a later post uses the same wording but supplies no traceable reference
- **THEN** the reader can see its time and unresolved status without a verified attribution edge

### Requirement: Compare wording
The reader SHALL display the selected source passages with their authors, dates and links. It SHALL highlight exact words and identify the basis of the interpretation as curated, pending review or reviewed.

#### Scenario: A timing result becomes a job-performance claim
- **WHEN** the reader compares the two prepared Bluesky branches
- **THEN** the reader sees the original timing language beside the broader job-performance wording on one branch and the explicit test qualifier on the other

### Requirement: Evidence for each claim
The evidence totals SHALL refer to the claim expressed by the selected wording. A verified reference to an earlier post SHALL NOT itself establish support for a broader population, different metric or stronger conclusion.

#### Scenario: Repost refers to a study outside the scope of its claim
- **WHEN** the reader selects the job-performance wording in the prepared case
- **THEN** the reference to METR remains visible and the graph returns one reporting document, zero verified measurements and zero verified origins for that wording

#### Scenario: Scoped restatement
- **WHEN** the reader selects the test-specific wording and sets the underlying study aside
- **THEN** its one verified origin drops to zero and the historical quote relationship remains inspectable

### Requirement: Bounded discovery
The reader SHALL accept a public post URL or a pasted claim in live mode. It SHALL expose the collected sample, earliest observed record, limits, unresolved references and provider progress. An unavailable parent or exhausted budget SHALL preserve completed work. Reopening the same records SHALL preserve counts.

#### Scenario: Search starts from a sentence
- **WHEN** search returns two plausible posts
- **THEN** the reader can select a candidate and inspect its explicit references; both records retain their discovery provenance

#### Scenario: An embedded record changes or disappears
- **WHEN** the referenced version cannot be verified
- **THEN** the system identifies the missing or mismatched version, retains its known identifier and leaves the passage unresolved
