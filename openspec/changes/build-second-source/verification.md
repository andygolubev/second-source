# Verification · 23 November 2026

## Result

The prepared application runs locally with the official embedded Relate 1.2.0 wheel. Both seeded investigations, the downloadable file, exclusions, live-mode contracts and manual candidate review passed. A follow-up smoke test with configured local credentials exercised both Tavily and Token Factory.

| What the timing query counted | Documents | Measurements | Verified origins | Surviving displayed routes |
| --- | ---: | ---: | ---: | ---: |
| Baseline | 5 | 1 | 1 | 5 |
| Reuters publisher excluded | 4 | 1 | 1 | 3 |
| METR study excluded | 5 | 0 | 0 | 0 |
| Exclusion cleared | 5 | 1 | 1 | 5 |

## Decisions confirmed by experiment

- Independent evidence means a separately collected relevant body of observations. One cohort can yield several measurements. Two independently written articles can both report one analysis. The synthetic latency claim has 6 documents, 3 measurements, 2 origins and 3 unresolved starting passages.
- The SDK selected single-file persistence for a path ending in `.rl`. On this machine, attempting to open a second writer produced `storage locked`. Explicit rollback removed a trial write. Close/reopen preserved both routes. Connections are thread-affine. Open, query and close on the same thread under one process lock. Each export reads a closed file under that lock.
- The reader bounds ATTRIBUTES_TO at six edges. A seven-edge test reaches the frontier and displays a warning. Zero-length paths allow a directly reporting passage. Unknown-origin measurements still count as measurements. Displaying ten paths leaves an eleven-origin aggregate intact.
- Relate’s FULLTEXT INDEX and SEARCH retrieved actual passage IDs and excerpt text in the pinned wheel. The count query’s EXPLAIN included a missing-index notification on the first benchmark. A range index on Claim.id produced NodeIndexSeek followed by path expansion.
- Reuters denied direct access (401). Its named dispatch is identified through the credited MarketScreener edition. The copy and wire are two documents. Their relationship has distinct inspector annotations.
- Models produce pending records. A reviewer may link one to an existing reporting passage or measurement, or attest to the collection behind an analysis. A wrong source ID, unmatched quotation or unexpected schema field fails validation. Failed reviews roll back all new study, measurement and origin nodes.

## Acceptance checks

| Check | Command or action and outcome |
| --- | --- |
| Engine experiment | `uv run python scripts/experiment.py` returned two routes / one origin, one route / one origin with the wire excluded, zero with the trial excluded, then two routes / one origin after reopen. |
| Behavior suite | `make verify` passed 11 tests, the engine experiment and the packaged CLI inspection. Tests cover wire coverage, convergence, shared and separate collections, unknown origins, partial and total dependency loss, exclusions, restoration, bounds, import idempotency, failure/restart, budgets, source and quote validation, review and auth-file preservation. |
| Data-driven API | Imported another observation into a live copy with the normal importer. The API returned two origins. The packaged investigation still returned one. |
| Browser | `BROWSER_PATH=/opt/brave.com/brave/brave make browser` passed the Chromium/Brave UI flow in a temporary directory. Keyboard activation opened the MarketScreener passage. Exclusions, restoration, the 20% finding, offline research dialog, synthetic dependencies and download/reopen passed with no page exceptions. |
| Clean startup | Copied the deliverable file set to a new directory without keys, virtualenv or stores. The locked install, tests, browser walkthrough and Compose startup succeeded. |
| Docker | Used a temporary Docker Engine 28.5.1 and Compose 2.26.1 on Linux arm64. Built the image, opened the base Compose service at localhost:8765, downloaded its store, inspected it with the native SDK, stopped/restarted Compose and queried the study exclusion. The live override mounted only two key files read-only and a writable data volume. |
| Secret boundaries | Both paths matched root gitignore. `git ls-files -- .auth` was empty. In a disposable build context, COPY of the entire context followed by a check for an absent .auth directory passed with a dummy file present on the host. |
| Provider contracts | Injected test transports for Search, Extract and Token Factory chat, including HTTP failure on a later page, replay, missing credentials, bad quotations and unknown fields. Verified stable pending candidates and durable review. |
| Live provider smoke | Posted the scoped METR question to `/api/research` using a temporary live store and budgets of one search, one page and one model call per attempt. Tavily Search and Extract returned the METR page. DeepSeek R1 0528 returned HTTP 404 and was absent from the account’s model list. Qwen3 30B Instruct returned three matching candidates in one run after an earlier 20-second timeout. Repeats exposed occasional quotation mismatches, so the importer now keeps matching candidates and records individual verification failures. The final run with the new default model and 35-second timeout kept two candidates, rejected one, counted zero verified origins and preserved the two pending candidates on reopen. The expanded 12-test suite passed. |
| OpenSpec | `openspec validate build-second-source --strict` passed using CLI 2.1.1. Proposal, design, three capability deltas and the task list remain together for review. |

## Live source reader

The adaptive research browser smoke used the real search and extraction services and the account’s `deepseek-ai/DeepSeek-V4-Pro-0813` planner in a temporary investigation with the default five-source limit. Asked when NASA’s Terra mission would stop collecting science data, the planner chose the mission’s own page, then stopped after one matched passage. The map opened that exact quotation from its stopping explanation. The origin count stayed at zero pending review. An earlier trial with `openai/gpt-oss-120b` returned malformed decisions. The reader preserved imported pages and reported the interruption. Contract tests exercise early stops at one, two or four pages, invalid citations, and a request for additional pages after the five-source limit and restart.

The November 28 navigation check opened the new-investigation dialog directly on a repost map, confirmed that the prompt had keyboard focus, and dismissed it back to the selected source. The old METR launch URL led to the prompt on the home map. The running Terra investigation displayed three source cards and eight matched passages on its Published timeline at desktop and phone widths. Its Karmactive card showed two pending passages and one failed check. The browser regression also exercised undated sources, the investigation menu, on-map exclusions and automatic navigation to completed search results.

On November 28, 2026 the desktop and touch browser checks opened an existing local search and compared all seven displayed passages across three pages with the Relate API. The investigation had zero verified origins. The repeatable browser fixture exercises keyboard passage selection, a reviewed credit to another page, a failed retrieval, an empty search, publication-date replay and an exclusion that removes and restores a verified origin. Run `BROWSER_PATH=/opt/brave.com/brave/brave make browser` on this machine. The fixture uses a private local store.

The browser suite also launched a search, watched its quotation check, and verified automatic focus on the source map for partial and empty results. A rejected launch kept the question editable. A separate live browser run on November 28 submitted the Terra satellite question with a budget of one search, one page and one model call. The reader opened the Karmactive page automatically with two quote-matched passages pending review. One additional candidate failed source or quotation verification. The run used a temporary investigation.

## Measured workload

`make benchmark` generated 120 reporting documents with fan-out and chains up to five attribution hops, sharing 12 measurements and 12 origins. On the native Linux aarch64 development VM with CPython 3.13.5, Relate 1.2.0 stored 274 nodes and 504 edges in 237,568 bytes. Across 31 warm executions of the distinct measurement/origin query, median wall time was 2.27 ms, minimum 2.16 ms and maximum 8.01 ms. These figures describe this fixture and process only. The benchmark prints the plan and timings on each run.

The native and container checks ran on Linux arm64. PyPI published matching abi3 wheels for macOS arm64/x86-64 and Linux x86-64. Those platforms were not run here. [Official Python integration](https://relatedb.ai/docs/get-started/python/) · [Package files](https://pypi.org/project/relate-db/1.2.0/#files)
