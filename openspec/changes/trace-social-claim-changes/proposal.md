# Proposal

## Why

A reader deciding whether to share a viral claim needs to know who said it, which words changed, and whether the original evidence supports the version on screen. A newsroom editor faces the same problem at higher volume, where many posts may repeat one observation.

## What Changes

- Lead with a social question. Paste a post or claim, follow the recorded references, and compare two versions side by side. Give the reader the original passage and a link they can pass to a colleague.
- Make the first demonstration a fork in a real conversation. Two Bluesky posts quote the same METR announcement. One says “in this test”; the other speaks of being “worse at your job.” A reader can switch branches and challenge the evidence for each meaning.
- Build on the existing METR evidence reader, DART live-search experience and reversible exclusions. Explicit references establish the trail. Verified measurements and collections establish the evidence count for each scoped claim.
- Package a no-login, no-key prepared demonstration for the owner to host. Evaluate usefulness by watching fresh readers inspect a claim, identify the wording change and decide what they can responsibly report.

## Capabilities

### New Capabilities

- `social-claim-trails` covers bounded discovery, recorded social references, side-by-side wording and scoped support.
- `judge-demo` covers a shareable public example, offline replay, portable graph verification and a timed judge walkthrough.

### Modified Capabilities

The earlier `build-second-source` change defines evidence counting, live research and the investigation reader. This change adds social provenance alongside those behaviors.

## Impact

The local proof of concept includes a prepared Bluesky fixture and a named Relate query. General post ingestion, shareable branch selection and hosted deployment are future milestones. Bluesky is the first proposed live social adapter because the example has verifiable public quote records. X is an optional later adapter. The owner decides when to publish, provision infrastructure and submit to Devpost.
