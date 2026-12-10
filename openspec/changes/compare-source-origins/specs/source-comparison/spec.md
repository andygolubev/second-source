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

### Requirement: Choose a document using two verified gains
For a scoped claim, the reader SHALL rank unread documents by newly reached observation collections or newly reached firsthand accounts, relative to the union of all documents marked read. Each gain SHALL be explainable from the stored passages and origin IDs.

#### Scenario: A primary source adds value after a press release
- **WHEN** the ATLAS paper and CERN announcement are marked read
- **THEN** the reading list covers two detector datasets and one firsthand account, and the CMS paper contributes zero new datasets and one firsthand account for the CMS data.

#### Scenario: One paper has two roles
- **WHEN** an article directly describes its authors’ observations and also reports or cites another team’s observations
- **THEN** both verified origins can contribute data while only the explicitly attested origin can contribute a firsthand account.

#### Scenario: Repetition and incomplete attribution
- **WHEN** a source repeats a wire report, a citation cycle has no origin, a page is inaccessible, or only a checked quotation is available
- **THEN** the wire edition can reach the same origin without firsthand credit, and each source with missing provenance is identified as unresolved. Partial and depth-limited routes disclose the gap alongside any verified gain.

#### Scenario: Reopen and undo
- **WHEN** a reader adds or removes sources, switches ranking goals, shares the URL, or reopens the exported store with the documented command
- **THEN** the same selection yields the same gains offline, and removing a source restores the corresponding earlier result.
