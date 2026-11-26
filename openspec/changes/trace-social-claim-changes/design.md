# Design

## Context

The product began by asking how many independent collections sit behind a widely repeated number. In the live DART test, discovery returned three pages and eight quotation matches. Zero reviewed origins looked like a failed search. The reader now exposes source pages and pending passages separately. The social pivot adds a question readers can ask *before* deciding whether to share: “Which words changed, and does the source still support this version?” [Previous change](../build-second-source/proposal.md) · [DART paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC12965290/)

**Local baseline, November 26, 2026.** The checkout has a prepared three-post Bluesky investigation, a single-file Relate store, a comparison view, and keyboard-accessible branch controls. Fourteen automated checks passed, including an idempotent social import and rollback on a mismatched reference. The browser walkthrough selected both branches and observed different support totals. The live application can search the web and review candidate passages. General social-network ingestion, branch-specific sharing, a hosted judge URL and audience testing are pending.

## Goals / Non-Goals

A reader should be able to identify the quoted author, point to the words that changed, and explain which version the study supports. For an editor, the practical decision is which sentence is safe to publish and which source to contact. The demo covers selected observable paths. Whole-platform surveillance, automated truth scores and estimates of a speaker’s intentions fall outside this release.

## Decisions

### Store statements and evidence as different things

A document identifies a particular post or article. A passage stores verbatim wording. A claim identifies a proposition with a defined population, metric, setting and time when known. Each passage expresses a claim. A neutral repost can repeat a proposition. Changing “task completion time” into “job performance” creates a different claim. Counts belong to that selected claim.

~~~mermaid
flowchart LR
  A["Broader quote-post"] -->|QUOTES_POST| C["METR announcement"]
  B["Test-specific quote-post"] -->|QUOTES_POST| C
  A -->|EXPRESSES| G["General job performance"]
  B -->|EXPRESSES| S["Coding time in this trial"]
  C -->|EXPRESSES| S
  B -->|ATTRIBUTES_TO| C
  C -->|REPORTS| M["Timing measurement"]
  M -->|USES| O["Developer cohort"]
~~~

The semantic annotations live on the comparison edge. The stored direction is later passage → quoted passage. The reader presents the original first so the change is easy to read. Exclusion is a read-only filter on evidence paths. A social edge survives a study exclusion because the historical reference still occurred. Dates order the records and cannot establish copying. The earliest label is scoped to the records collected.

### Use two branches of one real conversation

METR announced a timing result from a trial of 16 experienced open-source developers. Both selected July 12 posts embed the July 10 announcement. One preserves the experiment boundary, the other changes both the population and the outcome. The broader wording is a comment on the announcement. The annotation describes its language without assigning motive. [METR announcement](https://bsky.app/profile/metr.org/post/3ltn3t3amms2x) · [Broader wording](https://bsky.app/profile/rogueren.net/post/3ltqhc5ct522v) · [Test-specific wording](https://bsky.app/profile/elsieyork.bsky.social/post/3ltqzr5wlnc2l)

| Selected claim | Documents expressing it | Measurements | Verified origins |
| --- | ---: | ---: | ---: |
| Overall job performance | 1 | 0 | 0 |
| Timing in this experiment | 2 | 1 | 1 |
| Timing with the study set aside | 2 | 0 | 0 |

The counts cover these three curated posts. The fixture pins the quoted record URI and CID (its content identifier). Import matches both identifiers and checks that each highlighted phrase occurs in the corresponding excerpt. A mismatch rolls back the import. A named Cypher query traverses quote links up to four hops around the selected claim’s passages and returns the recorded comparisons. The existing evidence queries use their own six-hop bound. The frontend renders database results. [Fixture](../../../fixtures/social.json) · [Wording query](../../../queries/wording.cypher) · [Evidence eligibility query](../../../queries/eligible.cypher)

### Extend ingestion one platform at a time

For a Bluesky URL, resolve the author and record, then inspect the explicit embedded record and a bounded sample of incoming quotes. Preserve canonical record URI, version CID, public permalink, author, creation time, retrieval time and relation kind. A quote, repost, reply and citation carry different meanings. A reply alone establishes conversation context. For a pasted sentence, offer candidates from discovery, then follow the record the reader selects. Keep unrelated similar wording as an unresolved lead. Use the existing backend transport and activity UI for retries, budgets and per-resource outcomes. [Bluesky API reference](https://endpoints.bsky.app/)

Start the live experiment with one upstream hop, up to three downstream quote-posts and one model call per inspected pair, subject to the investigation’s remaining budget. Persist progress per record. On retry, reuse exact versions and completed pairs. Keep previously observed versions distinguishable from edits. Any future model suggestion must name the excerpts and highlight text actually present in both. Store proposed and reviewed interpretations separately. X can use the same contract once owner-provided API access and its usage terms are checked. The public judge path needs neither platform account.

### Prove value and volume separately

First test a decision. Give three fresh readers the broad post, ask who measured what, and ask which wording they would publish. Record the answer, time to find the original, and first point of confusion. Target two of three correct explanations within 90 seconds without guidance. Record actual results before making a usefulness claim.

Then demonstrate scale with a clearly labeled synthetic replay in which 980 posts trace to one original and 20 remain unresolved. After adding a repost, the post count rises by one. Add a reviewed, independently collected observation relevant to the same claim and verify that origins rise by one. Aggregate the complete bounded graph before limiting displayed branches. Measure store size, query latency, import time and actual machine context. The earlier 120-document benchmark is a separate measurement. A thousand social posts is a proposed workload.

## Risks / Trade-offs

- Private, deleted or changed posts → retain permitted provenance, indicate unavailable content, and follow platform display/deletion requirements before publishing a live adapter.
- A comparison feels like an accusation → show exact excerpts, full-post links, the reviewer’s reasoning and an unresolved state. Readers should be able to challenge the interpretation.
- Model or provider outage during judging → run the public example from packaged data. Keep optional, budgeted live research in a separately configured environment.
- Public access to private investigations → serve an allowlist of prepared cases from a clean demo volume. The local application currently lists live stores in its data directory. A developer’s data volume is unsuitable for the public deployment.

## Migration Plan

1. Preserve existing case IDs, exports and counting semantics. Older stores have no quote edges and continue to serve their current views. Add the social store through the existing missing-seed copy path.
2. Ship the reviewed example first. Add branch-specific stable permalinks and verify them in a clean session. Exercise unavailable references, replayed imports, older stores and keyboard navigation.
3. Prepare a single backend process on a Nebius VM behind HTTPS. Use a persistent demo-only volume, pin the image and Relate version, and snapshot a closed store before upgrades. Restore the previous image and snapshot on a failed smoke test.
4. After owner authorization for external work, provision and publish the read-only prepared demo. Test the public URL without credentials, restart it, download the graph and reopen it. Keep tokens under backend file mounts for any separately enabled live environment.
5. Record a 90–110 second video. Open the broad quote, select its source, switch to the scoped sibling, exclude the study, then reopen the graph. Capture the deployed URL and actual results in the verification record. Repository publication, cloud charges and Devpost submission are owner actions. [Contest requirements](https://relate.devpost.com/#requirements)
