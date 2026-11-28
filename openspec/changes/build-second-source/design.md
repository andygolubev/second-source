# Design

## Context

The checkout has a license and OpenSpec 2.1.1 using spec-driven. The local platform is Linux arm64, Python 3.13. PyPI offers an abi3 wheel of relate-db 1.2.0 for this platform. Verify the runtime before choosing path predicates or export mechanics.

## Goals / Non-Goals

Give one reader an inspectable provenance graph with read-only counterfactuals. The local server owns case files. Hosted collaboration, autonomous fact verification and global claims about all available evidence are outside this release.

## Decisions

```text
Document --PUBLISHED_BY--> Publisher
Passage --IN_DOCUMENT--> Document
Passage --EXPRESSES--> Claim
Passage --ATTRIBUTES_TO--> Passage --REPORTS--> Measurement
Measurement --FROM_STUDY--> Study
Measurement --USES--> Origin
Claim --RELATED_TO--> Study
```

1. Use stable, case-local string IDs. A document identifies one edition at a URL. A publisher identifies its host organization. A passage identifies the specific statement at that URL. Copying a wire passage creates a new passage with an attribution edge. Store the wording and editorial rationale with the passage. Naming a study may identify its measurement without asserting a hyperlink.
2. Bind each reporting path to one scoped claim. Track task, population, tools, period and kind of result in its scope. A measurement identifies a particular analysis and metric. An origin identifies the observed cohort or independently collected body of observations. Human curation establishes these identities. Equal numbers, URLs, model confidence and wording cannot establish them. Represent missing information as unresolved. Scope-incompatible work is accessible through RELATED_TO only.
3. Count eligible reporting documents even where attribution fails. An excluded publisher removes its own documents from coverage and every support path traversing them. A reprint can remain in coverage after losing its attribution path. Excluding a study leaves coverage intact. Count measurements with eligible paths even if their collection is unknown. Count verified origins only at reachable USES endpoints. Compute all distinct aggregates in Cypher before applying display limits. Mark paths with possible continuations at maximum depth.
4. Select a study or collection to discover affected claims by reverse traversal. Compare eligible distinct origins before and after removal for each claim. For claims with unresolved paths or at most one origin, use the graph’s reason and claim scope to formulate a targeted question.
5. Use one embedded owner process. Serialize transactions and snapshots. Test close/reopen and writer lock behavior. Prefer closing/checkpointing before copying the database. Separate seed artifacts, mutable data directory and backend credentials. Clean startup creates absent cases only.
6. Each live search requires explicit user action. Search from a new claim or extend a private copy of a prepared case. Persist discoveries before extraction. Use normalized URL identities to retry safely. Extract page text for short matched passages only. Give Nebius a fixed schema, no tools and untrusted document text. Normalize Unicode and whitespace for quote checks. Record failures per page, including interrupted requests. Use fixed provider hosts, explicit request limits and bounded timeouts.
7. Keep the UI lightweight with server-generated graph results, accessible native controls, source links and text paths. A curated path and a live candidate have distinct states. Provide local and Docker entry points with pinned Python dependencies.

## Risks / Trade-offs

- Highly connected graphs can generate many paths. Bound citation depth, report a frontier and benchmark a reproducible workload.
- Embedded Cypher and index features can differ between releases. Verify the actual Python API and use equivalent database-side queries where necessary.
- Publishers can block retrieval. Cite verified syndication separately and label unavailable originals.
- A crash during ingestion can leave partial batches. Make each completed page durable and preserve explicit incomplete state.

## Migration Plan

Start with a disposable engine experiment. Seed two isolated stores from reviewable fixtures. Run the CLI reader before exposing the same query services through HTTP. Local data survives restarts and container shutdown. Replace packaged seeds by rebuilding offline from source control.

## Implemented storage and trust boundaries

Each passage caches its immutable document ID and publisher for filtering nodes inside a variable-length path. The importer writes the IN_DOCUMENT and PUBLISHED_BY links from the same record. ATTRIBUTES_TO requires a compatible scoped claim. Claims have a range index on ID, passages have a full-text index on quoted text. The common eligible-path fragment is expanded by the named count, trace and supported-passage queries. Coverage and the reverse query have their own entry points.

Live discovery adds Run → FOUND → Discovery → IDENTIFIES → Document. Lead links the document to the scoped claim and records retrieval state. The original URL and provider-established canonical URL are retained on the discovery. Matching canonical URLs can coalesce editions on the same host. Cross-publisher editions remain inspectable. A hash of normalized full page text identifies exact duplicates. A content group never establishes independence.

The server normalizes whitespace and Unicode NFKC, splits up to 350,000 characters of retrieved text into short excerpts, and selects query-relevant passages with source-local IDs. The judge chooses up to three IDs, assigns a source role and explains support, qualification, contradiction or insufficient evidence in scope. Only server-supplied text is written. Passage properties on CANDIDATE_FOR retain the verdict, explanation and model. Verified attribution and distinct collection identity use separate graph relationships. A passage verdict cannot create them.

A second model compares the actual excerpts, including material differences across sources. Its conclusion belongs to a Run with CITES_PASSAGE edges. On stopping, the planner can amend a passage verdict or rationale by referencing its ID. The graph preserves the first verdict and explanation and records the run that amended them. One targeted follow-up search per launch can replace weak leads, subject to the case-wide budget. The FDA device search looks for an authorized use in the agency decision archive, and reports unresolved scope if that record was unavailable. An explicit legacy check reads only the quotes already in the graph and has a lifetime allowance of five page assessments. No provider request occurs on page load.

Live research shortlists at most five candidate pages per search. The planner sees only bounded page metadata, the selected claim’s stored passages, prior retrieval outcomes and graph-derived verified-origin totals. It chooses a shortlist ID or a stopping decision. Its decision can cite existing passages through Run → CITES_PASSAGE → Passage. This relationship records why research stopped and has no part in evidence counts. A page joins the map only when the server reserves a read and writes the lead and discovery in one transaction. The server enforces the five-source ceiling across the entire investigation.

Each paid call consumes a durable case-local budget slot before the HTTP request. Complete pages commit independently. Failed calls produce a sanitized status. Restart marks unfinished runs and pending extraction interrupted. Secret file contents go only in backend authorization headers to fixed provider endpoints. The local server has one owner per data directory. Public multi-user hosting would require an authentication and authorization layer.

See [verified decisions, timings and limitations](verification.md).
