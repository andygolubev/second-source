## Context

A measurement uses an Origin that identifies a collection of observations. Reports and analyses can reach the same Origin. The existing eligible-path query enforces claim scope and a six-hop attribution limit.

## Decisions

- Compare a starting document A with a candidate B. For each origin reached from either, Relate classifies membership in A only, both, or B only. The last group is the gain. Changing the order can change the gain.
- Return an inspectable passage path for each document/origin relationship. Select a deterministic representative after finding every reachable origin. Keep missing and bounded attribution visible. Publisher or author equality never determines a match.
- Use the packaged METR graph and a separate ATLAS/CMS case. CERN reported preliminary results before publication of the papers. Record the announcement against the preliminary measurements from each detector. The later publications report refined results using the same detector campaigns. The two detectors share an accelerator.
- Use GET selections in a server-rendered page. Shared URLs, keyboard navigation and the local CLI work without a provider call. Limit the comparison to measurement origins. A checked social quotation alone cannot establish a measurement collection.

## Choosing the next source

For one claim, let D be the set of verified origin IDs reachable from the reader’s selected documents. Let F be the subset for which a selected passage is the collecting team’s own published account. Compute both sets over the entire selection. A candidate adds its reached origins outside D and its firsthand origins outside F. Either number can be positive on its own.

The fixture importer accepts a passage’s explicit `firsthand_origins`. It verifies that each origin belongs to a measurement directly reported by that passage before creating `(Passage)-[:FIRSTHAND_FOR]->(Origin)`. A citation to a primary paper, a common host, a study-team quotation in a press release, and a document’s primary-report flag cannot propagate this relationship. A reanalysis may use two collections while supplying a firsthand account of only one. Older stores remain readable and supply only the positive provenance actually recorded.

Group scoped paths in Relate by origin and starting document. Prefer a firsthand proof when one exists, then a deterministic short trail. Count each origin once per reading set and rank candidates by the chosen gain. Among equal firsthand gains, prefer a collecting-team account of observations the list already covers. Break remaining ties using the other gain and document ID. Keep origin IDs, measured results and source passages with the ranking. A source with no verified route has unknown contribution. A partial or bounded path establishes the gains on verified routes while leaving other evidence unresolved.

The reading list lives in the URL and the store opens read-only. The initial CERN example starts with the ATLAS paper. CERN’s announcement adds CMS observations. After both have been read, adding CMS’s paper contributes zero more datasets and one newly covered firsthand account. New searches use the existing explicit launch and investigation limits.
