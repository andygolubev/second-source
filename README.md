# Second Source

Follow a Twitter/X post into the news. See which newsrooms cited it, which websites carried their stories and how the wording changed. The evidence reader also traces reported measurements to the studies behind them.

## Run the investigation

With Docker Engine/Desktop and Compose v2, run `make docker-demo`. With Python 3.11+ and uv, run `make demo` in the checkout. Both serve **http://127.0.0.1:8765**. The prepared case works offline after setup.

**First click Iowa Public Radio, then Inspect NPR.** The 22 station websites in the Elmo sample all carry Bill Chappell’s article. Click **The question** to read the original post. In **The chorizo star**, choose **Replay** to see the physicist’s posts, the coverage and 10 copies of CNN’s story appear by publication day. Select any source to inspect its wording, evidence and public link. The address bar preserves the pinned source and date.

The two maps open directly at [Elmo’s check-in](http://127.0.0.1:8765/?case=elmo) and [The chorizo star](http://127.0.0.1:8765/?case=star). **New investigation** opens a prompt window on the current map. Use **Open investigations** on the right to switch cases. Select **Evidence investigations** to open the [METR evidence reader](http://127.0.0.1:8765/?case=metr).

## The METR evidence reader

**Click MarketScreener in Evidence paths.** Its passage inspector shows the Reuters attribution. Under **Set aside**, choose **Publisher → Reuters**, restore the baseline, then choose **Study → METR early-2025 trial**.

| Timing claim in this investigation | Reporting documents | Distinct measurements | Verified origins |
| --- | ---: | ---: | ---: |
| Baseline | 5 | 1 | 1 |
| Reuters publisher set aside | 4 | 1 | 1 |
| METR study set aside | 5 | 0 | 0 |

MarketScreener remains a reporting document when Reuters is excluded. Its route through the wire disappears. Ars Technica, the authors’ overview and the paper still reach the measured result. Setting aside the study removes that result from every path. Each comparison is a read-only query.

Switch **Finding** to **Retrospective estimate** for the participants’ 20% estimate or **Pre-task forecast** for their 24% prediction. Below the graph, inspect dependent claims, search the full-text passage index, or open the graph’s suggested search for separate observations. Choose the **Synthetic** investigation for distinct analyses of shared data, a replication, a scope mismatch and a citation cycle.

**Social example.** Open [the Bluesky quote-post trail](http://127.0.0.1:8765/?case=social) or choose **Explore a quote-post trail**. Compare two public posts that embed the same METR announcement. Selecting a branch highlights the changed words and shows the evidence for that version of the claim. The prepared example works offline. [Provenance](docs/sources.md#bluesky-quote-posts) · [Relate traversal](queries/wording.cypher)

## Reproduce an answer

Each investigation is a single Relate 1.2.0 file. Click **Download .rl** for a closed, consistent snapshot. This command runs the same named Cypher as the reader against the packaged case. Substitute your download path to check the exported file.

```sh
uv run --frozen python -m second_source.cli news fixtures/elmo.rl
uv run --frozen python -m second_source.cli inspect fixtures/metr.rl timing
```

`make seed` rebuilds the packaged stores from annotated JSON. Native startup copies missing cases into `data/`. Docker uses the named `investigations` volume. Live cases appear in **Open investigations** after restart. Use `make stop` for native mode or `make docker-stop` for Compose. Both preserve investigations.

The Twitter/X maps use `CITES_POST` for a report’s explicit reference and `REPUBLISHES` for an edition’s documented credit. Relate counts documents per day, groups editions by credited report and traces upstream sources. The JSON endpoint is `/api/<case>/view`; the same graph powers the landing page. The counts describe the selected sample. [Source records](fixtures/elmo.json) · [Star-photo records](fixtures/star.json) · [Edition query](queries/news_editions.cypher)

Relate traverses passage attribution, groups measurements and collections using distinct IDs, filters entire paths for exclusions, traces dependencies in reverse and retrieves indexed passages. The browser arranges the returned paths. A display limit of ten paths is independent of the aggregate queries. Attribution traversal covers six hops, with a frontier warning where a seventh exists. [Named queries](queries/) · [Schema and semantics](openspec/changes/build-second-source/design.md)

## Opt in to live research

1. Run `make auth-init`. Put the Tavily key in `.auth/tavily_api_key` and the Nebius Token Factory key in `.auth/nebius_token_factory_api_key`, one value per file. Keep these files local.
2. Stop the native prepared server and run `make live`, or run `make docker-live` to replace the prepared container. The live override mounts the two files read-only. `TAVILY_KEY_FILE` and `NEBIUS_KEY_FILE` override backend paths.
3. Choose **New investigation** or **Find another independent source**. Extending a prepared case creates a private live copy. Choose **Search for sources** to see which pages are being read and which quotations are being checked. The dialog closes and opens the source map automatically when the search finishes, including when it finds zero pages.
4. The source map shows how many pages were found and how many reviewed documents, measurements and verified origins support the claim. Cards sit at their publication date on a left-to-right timeline. Estimated dates are labeled, and pages with unknown dates stay together under **Date unknown**. Tap a card to read a passage, inspect its attribution and trace it to a measurement or collection. Use **Set aside** to challenge reviewed support, **Restore baseline** to undo the exclusion, or **Download .rl** to save the case. Page details retain retrieval times. Search history records run outcomes.
5. Open **Review attribution** on a quotation match. Check the document, claim, method and population. Identify its source passage or measurement, or name a study, result and collection with a written justification. Claiming a new origin requires explicit confirmation of separate collection. Leave ambiguous candidates pending.

A live search gets a shortlist and checks one source at a time. A Token Factory research planner compares the remaining leads with passages already in Relate. It can select the next page, stop with cited passages that address the question, or stop with an unresolved gap. The map explains the stop. Open **Page details** to see why a page was selected. Source counts include only pages admitted for reading. Quotation matches still need human attribution review.

**Five live sources per investigation is a hard ceiling**, including follow-ups and pages that failed retrieval. Previously saved cases and prepared reference material are preserved. The lifetime page-read budget also counts retries. There is one shortlist search per launch. Defaults are:

| Setting | Default | Purpose |
| --- | --- | --- |
| `RESEARCH_PAGES` | 5 | Maximum live sources and page reads, configurable down to 1 |
| `RESEARCH_SEARCHES` | 2 | Web searches across launches, 1–5 |
| `NEBIUS_PLANNER_MODEL` | `deepseek-ai/DeepSeek-V4-Pro-0813` | Choose the next shortlisted source or explain a stop |
| `RESEARCH_PLANNER_CALLS` | 7 | Planning calls across launches, 1–10 |
| `NEBIUS_MODEL` | `Qwen/Qwen3-30B-A3B-Instruct-2507` | Extract candidate quotations |
| `RESEARCH_MODEL_CALLS` | 5 | Quotation checks across launches, 1–5 |
| `RESEARCH_TIMEOUT` | 35 | Seconds per provider request, 1–60 |

Each launch has an idempotency key. An invalid planner decision or a provider failure produces a visible outcome and preserves completed page imports. Paid calls have no automatic retries. [Tavily Search](https://docs.tavily.com/documentation/api-reference/endpoint/search) · [Tavily Extract](https://docs.tavily.com/documentation/api-reference/endpoint/extract) · [Token Factory structured output](https://docs.tokenfactory.nebius.com/ai-models-inference/json)

## Verify

| Command | What it exercises |
| --- | --- |
| `make test` | Counting, exclusions, synthetic cases, imports, review, provider contracts, failure recovery and credentials |
| `make verify` | Tests, isolated persistent database experiment and packaged-store query |
| `make browser` | Keyboard trace, exclusions, claim switch, research prompt and export/reopen in Chromium |
| `make benchmark` | 120-document synthetic traversal, timings and EXPLAIN |
| `openspec validate build-second-source --strict` | Change artifacts with OpenSpec 2.1.1 |

For browser checks, install Chromium with `uv run --group browser playwright install chromium`, or set `BROWSER_PATH` to a compatible Chromium/Brave executable. [Verification record](openspec/changes/build-second-source/verification.md)

## Troubleshooting

- **Port 8765 in use.** Stop the other native or Docker instance before switching. For another native port, use `PORT=8766 make demo`.
- **Store locked.** Relate rejects a second writer. Download a snapshot to inspect concurrently. The reader opens and closes each connection on the requesting thread.
- **Reuters page unavailable.** The original URL returned HTTP 401 during preparation. The credited MarketScreener edition supplies the wire text. The inspection note identifies exactly which edition was readable.
- **Provider failure or insufficient text.** The research record shows which page failed. Earlier commits survive. A search snippet alone contributes no verified support.

[Source notes](docs/sources.md) · [100-second demo and submission checklist](docs/demo.md) · [OpenSpec change](openspec/changes/build-second-source/)
