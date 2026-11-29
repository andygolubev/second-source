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

## Automatic assessment, November 28, 2026

Three live cases ran through the local HTTP application with real Tavily Search/Extract and Nebius inference. Each row reports pages admitted for reading in its final run. The tests made no assumption about how many pages the planner should need below the five-page ceiling.

| Submitted claim | Pages | Observed result |
| --- | ---: | --- |
| The May 2025 Alzheimer’s blood test clearance was for symptomatic adults aged 55 and older | 2 | Qualified. The FDA announcement says 55 and older. The FDA clearance identifies symptomatic adults aged 50 and older in specialized care. The browser opened citations for each age. [Announcement](https://www.fda.gov/news-events/press-announcements/fda-clears-first-blood-test-used-diagnosing-alzheimers-disease) · [Decision summary, page 2](https://www.accessdata.fda.gov/cdrh_docs/reviews/K242706.pdf#page=2) |
| NASA’s DART spacecraft struck Dimorphos on September 26, 2022 | 2 | Supported. The investigation retrieved NASA Science and coverage. [NASA mission record](https://science.nasa.gov/mission/dart/) |
| DART struck Didymos itself, the larger asteroid, on that date | 2 | Contradicted. EarthSky and NASA JPL described the collision with the smaller moonlet. [NASA mission record](https://science.nasa.gov/mission/dart/) |

All three retained six assessed passages and zero traced measurements or verified observation collections. Reopening the cases after restarting the native service reproduced the cited findings. The older four-page FDA search also completed an automatic assessment of its six previously saved quotations from the browser. That action used its existing material.

The first experiments exposed a comparator-device excerpt being treated as if it described the blood test and a secondary account being described as independent. The planner can now amend individual passage interpretations, and the reader uses a cited explanation when a summary claims multiple independent sources without graph support. The assessed quote and its provenance stay inspectable. In one model comparison DeepSeek used the entire 2,600-token completion budget for internal reasoning and supplied empty output. The deployed DeepSeek planner returned validated decisions with explicit reasoning effort set to none. Qwen 30B Instruct handles the first pass. Both stages are model interpretations. Qwen 235B returned HTTP 403 on this account during a comparison.

Run `python3 scripts/check_live_claim.py fda`, `dart` or `wrong-target` against `make live` for a fresh paid experiment. Append `--case live-<id>` to verify a saved result without provider calls. The check requires the expected verdict, valid cited passages, and 1–5 admitted pages. The FDA check also requires both thresholds in quotations from the appropriate records.

`make verify` passed 26 tests, the persistent Relate experiment and the packaged-store inspection. `BROWSER_PATH=/opt/brave.com/brave/brave make browser` passed the launch, timeline, keyboard inspector and download/reopen checks. Strict validation passed for `build-second-source`.


## Recovery of the NVIDIA investigation

The original November 28 run recorded one search call, one planner call, zero page reads and zero assessment calls. It stopped during source selection. The original response body and shortlist size were not retained. The same saved case ran again through the live API within its existing budgets. Five eligible results yielded two pages (CBS News and PopTV Culture), six matched passages and four cited passages. The qualified finding distinguished the November 12 resignation from the November 23 reinstatement. Both dates were independently checked against the [NVIDIA transition announcement](https://investor.nvidia.com/news/press-release-details/2026/NVIDIA-Announces-CEO-Transition/default.aspx) and [board reinstatement announcement](https://investor.nvidia.com/news/press-release-details/2026/NVIDIA-Board-Reinstates-Jensen-Huang-as-President-CEO-and-Board-Director/).

The live browser check opened all four cited passages and showed both runs in Search history. The repeatable suite distinguishes an empty search, an interrupted selection and a malformed first selection that recovers within budget. `make verify` passed 27 tests and the engine checks.
