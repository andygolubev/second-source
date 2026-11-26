# evidence-tracing

## ADDED Requirements

### Requirement: Verified units

Relate SHALL count distinct eligible reporting documents, measurements and verified observation collections for the scoped claim across every eligible path within the traversal bound.

#### Scenario: Verified units in an investigation

- **WHEN** a wire reprint, independent coverage, a paper and the authors’ blog report one experiment
- **THEN** each reporting document counts once and the experiment contributes one measurement and one origin

### Requirement: Shared data

The investigation SHALL distinguish analyses and cohorts, require compatible metric, population and collection for support, and expose related experiments separately.

#### Scenario: Shared data in an investigation

- **WHEN** two analyses share one cohort and a third uses a separate eligible collection
- **THEN** there are three measurements and two origins

### Requirement: Unresolved attribution

Cycles, inaccessible sources, ambiguous interpretation and unverified origins SHALL contribute zero verified origins. The reader SHALL see unresolved leads and traversal truncation.

#### Scenario: Unresolved attribution in an investigation

- **WHEN** a path only circles back to its starting passage
- **THEN** its evidence count is zero and the reader can inspect the unresolved attribution

### Requirement: Challenge support

A what-if view SHALL suppress paths through selected documents or publishers, or measurements of a selected study. Clearing the selection SHALL restore the baseline.

#### Scenario: Challenge support in an investigation

- **WHEN** a study underlies two claims and one also reaches another collection
- **THEN** the dependency view distinguishes total loss from retained support and lists both claims

### Requirement: Traceability

Passage and claim traces SHALL expose inspectable identifiers at each step. Display limits SHALL apply after counting.

#### Scenario: Traceability in an investigation

- **WHEN** eleven verified collections are reachable and the display limit is ten
- **THEN** the origin count is eleven
