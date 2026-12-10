## Purpose

Help an editor decide whether adding one document to another contributes a distinct, verified collection of observations for a scoped claim.

## ADDED Requirements

### Requirement: Compare the evidence two documents contribute
The reader SHALL expose the directional gain, shared origins and total verified origins for a pair of distinct documents under the same claim, computed from scoped Relate paths.

#### Scenario: Coverage repeats one experiment
- **WHEN** an editor starts with Reuters and adds the Ars report on the METR timing result
- **THEN** the comparison shows one shared origin, zero newly traced origins and the passages supporting the match.

#### Scenario: Separately collected data
- **WHEN** an editor starts with the ATLAS result and adds the CMS result
- **THEN** the comparison shows two distinct detector datasets and one new verified origin.

#### Scenario: Partial overlap and reversal
- **WHEN** the starting CERN announcement already covers both campaigns and the next document reports one
- **THEN** that document adds zero, while reversing the order adds the other detector campaign.

#### Scenario: Missing or bounded attribution
- **WHEN** a selected source lacks a verified route or reaches the attribution depth limit
- **THEN** the reader identifies the limitation and avoids claiming that missing paths establish independence.

### Requirement: Reproduce the comparison
The application SHALL provide a shareable local or public URL and a command that computes the pair result from the downloaded store.

#### Scenario: Compare offline
- **WHEN** a reader downloads the case and reopens it with the comparison command
- **THEN** the origin identities and their membership agree with the browser result without provider credentials.
