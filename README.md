# Second Source

When five websites report the same finding, who actually measured it? Second Source traces the claim to the observations behind it. Mark what you’ve read and it shows which link adds evidence, which takes you to the people who collected it, and where attribution is still open.

**[Choose your next source](https://second-source.info/next-source)** · [The 30-second editor challenge](https://second-source.info/editor-challenge) · [Demo gallery](https://second-source.info/gallery) · [Watch the 96-second walkthrough](https://second-source.info/#how-it-works) · [About](https://second-source.info/about) · [Terms of use](https://second-source.info/terms)

## Try it in two minutes

1. Open **Choose your next source**. Start with the ATLAS paper already marked read. Mark the **CERN announcement** as read. You now have two detector datasets and one firsthand account. The CMS paper shows **+0 new datasets, +1 firsthand account**. Choose **Show evidence**, inspect its passage, then mark it as read.
2. Open the **editor challenge** and select **MarketScreener**. Its Reuters credit explains why two publications lead to the same measurement. Set aside Reuters, restore **All sources**, then set aside the originating study. Watch the counts change.
3. Open **Elmo’s newsroom timeline**. Choose **Group syndicated editions**, expand **22 credited editions** under NPR and select a station. The inspector shows its publication date, passage and byline evidence.
4. Open either saved live search in **Demo gallery**. **Copy evidence note** carries its finding, source quotation, link and remaining uncertainty. **Download .rl** gives you the database behind the screen.

### Which source should I open next?

Run `make demo` and open the [local reading list](http://127.0.0.1:8765/next-source). From a passage on a map, **I’ve read this. What’s next?** starts with that document. Every reading list has a shareable, read-only URL. Rank the investigation’s documents by **New data** or **Firsthand accounts**. A firsthand gain counts one per dataset when a selected passage is the collecting team’s own account. Open a candidate’s evidence to see its measurement, dataset and exact wording. If another source already reached that dataset, its passage is one click away.

Try **Black hole image** with the NSF announcement marked as read. **New data** puts the later EHT observing campaign first. **Firsthand accounts** puts the original team’s imaging paper first for the 2017 observations you have already traced. The PRIMO paper offers a new image reconstruction using the same 2017 data. [Evidence ledger](docs/sources.md#m87-observing-campaigns)

The graph reports unknown contribution for an untraced page. A quoted result or an article’s domain cannot identify an observation collection. When the reading list covers the available datasets, **Find more evidence** opens the existing bounded search form. Saved and prepared cases open without keys.

To reproduce the CERN decision after downloading the store, substitute the download path in this command. The JSON contains both gains, collection IDs and the passage paths. The HTTP equivalent is `/api/higgs/next-source?claim=boson&read=atlas&read=cern`. [Ranking query](queries/next_source_gains.cypher) · [Regression checks](tests/test_next_source.py)

```sh
uv run --frozen python -m second_source.cli next-source fixtures/higgs.rl boson atlas cern
```

## Does the second source add evidence?

Open **Compare two sources** from the home page. Start with Reuters and add Ars Technica. Both report the METR timing figure and the comparison shows **+0 new origins**. Choose **Higgs discovery**. Starting with the ATLAS paper and adding the CMS paper gives **+1**. Both papers are on arXiv, but the collaborations recorded collisions with different detectors. Starting with the CERN announcement and adding either paper gives **+0** because the announcement already covers both detectors. Click **Traced** to inspect the exact passage behind a cell.

This read-only comparison uses verified measurement origins for one claim in the baseline investigation. It labels missing evidence and the six-hop traversal bound. Candidate text, bylines and verified statements alone cannot identify a collection of observations. [Comparison query](queries/compare_origins.cypher) · [Source ledger](docs/sources.md#two-detectors-at-cern)

The packaged store works offline. To repeat the comparison from a checkout or from the browser’s **Download this investigation** file, run the following command with the file’s path.

```sh
uv run --frozen python -m second_source.cli compare fixtures/higgs.rl boson atlas cms
```

The JSON includes `added: 1`, `shared: 0`, `total: 2` and a source passage for each detector. Rebuild the file with `uv run --frozen python -m second_source.cli seed higgs fixtures/higgs.rl`.

## How this entry uses Relate

Second Source uses **embedded Python, single-file mode**. Each investigation has its own persistent Relate database so a reader can download the same graph the browser queried. A passage can cite an earlier passage, report a measurement, or quote a post. Measurements link to studies and to the observations they used. Those links let Cypher group wire copies, count distinct evidence and recompute support when a reader excludes a source. [Schema diagram](openspec/changes/build-second-source/design.md) · [Named queries](queries/)

Judges can inspect a saved live investigation in [gallery-apophis.rl](fixtures/gallery/gallery-apophis.rl), rerun its [page and passage counts](fixtures/gallery/README.md), or reproduce the exclusion in the [public METR case](#curated-evidence-cases). Both work offline. The submission requires a public GitHub repository with the topic `relate` and recommends `relate-neo4j-hackathon`. [Official rules](https://relate.devpost.com/rules) · [Event checklist](https://relate.devpost.com/#requirements) · [Submission guide](docs/demo.md)

### What we used

| Component | Role |
| --- | --- |
| Relate by Neo4j 1.2.0 | Persists the evidence graph and runs the Cypher behind the reader. |
| Tavily Search and Extract | Discovers candidate sources and retrieves page text for live investigations. |
| Nebius Token Factory | Runs DeepSeek to choose follow-ups and synthesize findings, and Qwen to assess passages. Exact model IDs and key-file instructions are in [live research setup](#opt-in-to-live-research). |
| Python, Flask, Waitress, Pydantic and browser JavaScript | Serve the app, validate model responses and render the interactive timeline. |
| Nebius AI Cloud, Cloudflare Workers and GitHub Actions | A Nebius VM runs the app and stores its investigations. GitHub Actions deploys the Cloudflare Worker that forwards public requests to the VM. |

Codex substantially assisted with design, implementation, source inspection, tests, documentation and demo preparation. OpenSpec tracked decisions. OpenAI ImageGen generated the paper-trail illustration. Playwright captured the walkthrough, FFmpeg edited it and Kokoro-82M generated its English narration. [Source credits and licenses](docs/sources.md#tools-and-assistance) · [Voice model](https://huggingface.co/hexgrad/Kokoro-82M)

### Prior work

The public repository and its first application commit are dated November 23, 2026, during the contest period. That commit includes the Python app, Cypher queries, case fixtures and tests. The project uses existing open-source libraries, third-party models and licensed fonts. The investigations cite previously published papers, news reports and social posts. [First application commit](https://github.com/andygolubev/second-source/commit/0437e42) · [Locked dependencies](uv.lock) · [Source ledger and asset credits](docs/sources.md)

## Run locally

From the checkout, run **`make demo`** with Python 3.11+ and uv, or **`make docker-demo`** with Docker Compose and make. Open the [local editor challenge](http://127.0.0.1:8765/editor-challenge) or the [saved gallery](http://127.0.0.1:8765/gallery). Both gallery investigations were created by the app and open without credentials or paid calls. To run a new investigation with your own keys, follow the [live research setup](#opt-in-to-live-research). Stop with `make stop` or `make docker-stop` respectively.

| Story | What to do on the map |
| --- | --- |
| **The Olympic cardboard bed rumor** | Click **Replay**. Read AFP’s Tokyo fact-check, then open Metro’s Paris coverage to see how athletes responded when the same claim resurfaced three years later. Five publishers, 15 matched passages. |
| **How Apophis came off the risk list** | Click the 2004 bulletin, then the 2013 and 2021 JPL cards. Each update addresses a different possible impact year. Five pages, 15 matched passages. |

The gallery previews count distinct pages across the whole investigation, including follow-up searches. The horizontal marks show dated coverage. Estimated dates can reflect a later update. In live mode **Run this claim again** opens a separate investigation. [Sources and run provenance](fixtures/gallery/README.md)

For a new live search, configure the two local key files and run `make live` as described below. The native data directory starts empty. To clear the saved menu later, run `make stop`, `make reset-cases`, then `make live` (or `make demo`). The reset moves the case stores into a dated subdirectory of `data/archive/` and prints the location. To restore one, stop the server and move its original `.rl` file back to `data/`.

## Curated evidence cases

The [editor challenge](https://second-source.info/editor-challenge), [METR evidence reader](https://second-source.info/?case=metr), quote-post case and [Elmo newsroom timeline](https://second-source.info/?case=elmo) read packaged stores. They work in the ordinary demo without keys. Gallery entries are saved runs of the live workflow. The investigations menu lists user-created runs.

**Click MarketScreener in Evidence paths.** Its passage inspector shows the Reuters attribution. Under **Set aside**, choose **Publisher → Reuters**, restore the baseline, then choose **Study → METR early-2025 trial**.

| Timing claim in this investigation | Reporting documents | Distinct measurements | Verified origins |
| --- | ---: | ---: | ---: |
| Baseline | 5 | 1 | 1 |
| Reuters publisher set aside | 4 | 1 | 1 |
| METR study set aside | 5 | 0 | 0 |

MarketScreener remains a reporting document when Reuters is excluded. Its route through the wire disappears. Ars Technica, the authors’ overview and the paper still reach the measured result. Setting aside the study removes that result from every path. Each comparison is a read-only query.

Switch **Finding** to **Retrospective estimate** for the participants’ 20% estimate or **Pre-task forecast** for their 24% prediction. Below the graph, inspect dependent claims, search the full-text passage index, or open the graph’s suggested search for separate observations. For development, `SECOND_SOURCE_REFERENCE_FIXTURES=1 make demo` also exposes [the synthetic fixture](http://127.0.0.1:8765/?case=synthetic) for distinct analyses of shared data, a replication, a scope mismatch and a citation cycle.

**Social example.** Open [the Bluesky quote-post trail](http://127.0.0.1:8765/?case=social) or choose **Explore a quote-post trail**. Compare two public posts that embed the same METR announcement. Selecting a branch highlights the changed words and shows the evidence for that version of the claim. The prepared example works offline. [Provenance](docs/sources.md#bluesky-quote-posts) · [Relate traversal](queries/wording.cypher)

The evidence note distinguishes matched documents, reporting sources and verified measurement origins. An explicit wire credit groups its editions. A page without a recorded credit uses its publisher. The METR team’s overview and paper have the same four authors. Source exclusions change eligible paths while the underlying publication record remains inspectable. The note labels archive-only confirmation and interrupted searches. The on-screen citation opens the exact passage used. [Source ledger](docs/sources.md) · [Credit query](queries/reporting_groups.cypher)

## Reproduce an answer

Each investigation is a single Relate 1.2.0 file. Click **Download .rl** for a closed, consistent snapshot. This command runs the same named Cypher as the reader against the packaged case. Substitute your download path to check the exported file.

```sh
uv run --frozen python -m second_source.cli news fixtures/elmo.rl
uv run --frozen python -m second_source.cli inspect fixtures/metr.rl timing
```

`make seed` rebuilds the packaged stores from annotated JSON. Public curated cases read directly from the package. Docker uses the named `investigations` volume. Live cases appear in **Open investigations** after restart. Use `make stop` for native mode or `make docker-stop` for Compose. Both preserve investigations.

The Twitter/X maps use `CITES_POST` for a report’s explicit reference and `REPUBLISHES` for an edition’s documented credit. Relate counts documents per day, groups editions by credited report and traces upstream sources. The JSON endpoint is `/api/<case>/view`; the same graph powers the timeline and its dated edition groups. The counts describe the selected sample. [Source records](fixtures/elmo.json) · [Star-photo records](fixtures/star.json) · [Edition query](queries/news_editions.cypher)

Relate traverses passage attribution, groups measurements and collections using distinct IDs, filters entire paths for exclusions, traces dependencies in reverse and retrieves indexed passages. The browser arranges the returned paths. A display limit of ten paths is independent of the aggregate queries. Attribution traversal covers six hops, with a frontier warning where a seventh exists. [Named queries](queries/) · [Schema and semantics](openspec/changes/build-second-source/design.md)

## Opt in to live research

1. Run `make auth-init`. Put the Tavily key in `.auth/tavily_api_key` and the Nebius Token Factory key in `.auth/nebius_token_factory_api_key`, one value per file. Keep these files local.
2. Stop the native prepared server and run `make live`, or run `make docker-live` to replace the prepared container. The live override mounts the two files read-only. `TAVILY_KEY_FILE` and `NEBIUS_KEY_FILE` override backend paths.
3. Choose **New investigation** or **Find another independent source**. Extending a prepared case creates a separate saved investigation. Cases on a shared server can be opened by other visitors. Use a local instance for private research. Choose **Search for sources** to see which pages are being read and which quotations are being checked. The dialog closes and opens the source map automatically when the search finishes, including when it finds zero pages.
4. Read the **AI finding** above the published timeline. Use **Inspect passage** to open a cited excerpt. Each source card shows whether its words support, qualify or contradict the claim, or leave it unresolved. The inspector gives the quotation, explanation, attribution and source link. Undated pages appear under **Date unknown**.
5. The separate evidence counts come from traced reporting, measurements and collections in Relate. A document can establish what an agency announced without identifying an independent study. Use **Set aside**, **Restore baseline** and **Download .rl** to inspect the graph. Older investigations offer **Check saved passages with AI**, which assesses their stored quotations without retrieving the pages again.

Each new search starts with Tavily’s general web index and can shortlist up to ten results per query. Newsrooms, public agencies, research publications and social posts are all eligible. If discovery yields only social posts, a follow-up can search beyond those platforms. An explicit attribution can instead prompt a lookup of the original post or formal record.

When a checked passage links to a study, report or other page, the planner can read that page even if it was absent from the search results. The map lets you move between the selected page and the exact passage that linked to it. The page judge selects excerpts from retrieved text and the planner cites the ones that support its finding. For a U.S. device clearance, the search checks the FDA decision for the authorized scope. When that record is inaccessible the scope remains inconclusive.

**Five live sources per investigation is a hard ceiling**, including extensions and failed reads. The server reserves each paid call before sending it. Loading a saved case spends no credits. The default settings are below.

| Setting | Default | Purpose |
| --- | --- | --- |
| `RESEARCH_PAGES` | 5 | Maximum live sources and page reads, configurable down to 1 |
| `RESEARCH_SEARCHES` | 2 | Web searches across launches, 1–5 |
| `NEBIUS_PLANNER_MODEL` | `deepseek-ai/DeepSeek-V4-Pro-0813` | Choose sources and synthesize the cited verdict |
| `RESEARCH_PLANNER_CALLS` | 7 | Planning calls across launches, 1–10 |
| `NEBIUS_MODEL` | `Qwen/Qwen3-30B-A3B-Instruct-2507` | Assess passages selected by source-local ID |
| `RESEARCH_MODEL_CALLS` | 5 | Page assessments across launches, 1–5 |
| `RESEARCH_TIMEOUT` | 35 | Seconds per provider request, 1–60 |

For public statements, the map distinguishes cited documents, credited reporting sources, and original posts. The reporting source comes from the retrieved byline, wire dateline, or publisher. The source inspector links a quoted claim to the matching archived or direct record and its publication time. A failed read of the original stays on the timeline. Relate groups verified records by the original post permalink. Study and measurement counts remain separate.

An attributed quote can trigger a second search scoped to its platform and public archives. For Trump’s Truth, if the text extraction omits the publication time, the backend can read the visible metadata table from the same public archive page. This keyless request runs within the investigation budget and checks the original URL before using the timestamp.

Each launch has an idempotency key. If the first automatic source selection is malformed, the server reads the highest-ranked eligible result. An invalid evidence decision or a provider failure is recorded as an interruption. Search history counts candidate sources and pages selected to read. Paid calls have no automatic retries. [Tavily Search](https://docs.tavily.com/documentation/api-reference/endpoint/search) · [Tavily Extract](https://docs.tavily.com/documentation/api-reference/endpoint/extract) · [Token Factory structured output](https://docs.tokenfactory.nebius.com/ai-models-inference/json)

For a reproducible paid test, start live mode and run `python3 scripts/check_live_claim.py fda`. Use `dart` for a supported claim or `wrong-target` for a contradicted one. Append `--case live-<id>` to check a saved result without using credits. [Recorded experiments](openspec/changes/build-second-source/verification.md#automatic-assessment-november-28-2026)

## Run on a Nebius VM

The [hosted app](https://second-source.info/) runs the Python server and Relate on one CPU-only Linux VM. Investigations live on its persistent disk in `/var/lib/second-source`. Token Factory runs the model remotely.

1. On an Ubuntu 24.04 VM with uv, install a clean checkout at `/opt/second-source`. In that directory run `uv sync --python /usr/bin/python3 --frozen --no-dev`. The systemd service needs read and execute access to the checkout and virtual environment.
2. Place the Tavily key in `/etc/second-source/.auth/tavily_api_key` and the Token Factory key in `/etc/second-source/.auth/nebius_token_factory_api_key`. Use a root-owned directory with mode 0700 and key files with mode 0600. The service manager supplies them privately to the application at startup.
3. Run `sudo install -m 0644 deploy/nebius/second-source.service /etc/systemd/system/`, then `sudo systemctl daemon-reload` and `sudo systemctl enable --now second-source`. Check the gallery with `curl -fsS http://127.0.0.1:8765/api/gallery-apophis/view`. For startup errors, use `sudo journalctl -u second-source -n 50`.
4. Point your HTTPS hostname at the VM and reverse proxy to `127.0.0.1:8765`. For Caddy, use this site block with your own hostname. The app accepts the HTTPS scheme from the loopback proxy so browser research requests pass its origin check. [Caddy reverse proxy](https://caddyserver.com/docs/caddyfile/directives/reverse_proxy)

```caddyfile
research.example.com {
    reverse_proxy 127.0.0.1:8765
}
```

## Deploy with GitHub Actions

The **Deploy to Cloudflare** workflow deploys the public Worker on pushes to `main`. The Worker forwards browser requests to the live Nebius server at `https://backend.second-source.info`. The VM holds the provider credentials and investigation files. Updating the VM application is a separate release.

Set the repository secrets `CLOUDFLARE_ACCOUNT_ID` and `CLOUDFLARE_API_TOKEN` for the account that owns the `second-source` Worker. The action uploads one JavaScript module through the Workers API, preserves existing Worker secrets, enables its workers.dev URL and checks the gallery at `https://second-source.info`. Keep the backend hostname pointed at the VM when configuring Worker routes. [Workflow](.github/workflows/deploy-cloudflare.yml) · [Worker upload API](https://developers.cloudflare.com/api/resources/workers/subresources/scripts/methods/update/)

## Verify

| Command | What it exercises |
| --- | --- |
| `make test` | Counting, exclusions, synthetic cases, imports, review, provider contracts, failure recovery and credentials |
| `make verify` | Tests, isolated persistent database experiment and packaged-store query |
| `make browser` | Desktop and mobile challenge, keyboard and no-script exclusions, clipboard fallback, grouped editions, research, film playback and export/reopen in Chromium |
| `make benchmark` | 120-document synthetic traversal, timings and EXPLAIN |
| `openspec validate build-second-source --strict` | Change artifacts with OpenSpec 2.1.1 |

For browser checks, install Chromium with `uv run --group browser playwright install chromium`, or set `BROWSER_PATH` to a compatible Chromium/Brave executable. [Editor challenge checks](openspec/changes/deliver-editor-challenge/verification.md) · [Core verification record](openspec/changes/build-second-source/verification.md)

## Troubleshooting

- **Port 8765 in use.** Stop the other native or Docker instance before switching. For another native port, use `PORT=8766 make demo`.
- **Store locked.** Relate rejects a second writer. Download a snapshot to inspect concurrently. The reader opens and closes each connection on the requesting thread.
- **Reuters page unavailable.** The original URL returned HTTP 401 during preparation. The credited MarketScreener edition supplies the wire text. The inspection note identifies exactly which edition was readable.
- **Provider failure or insufficient text.** The research record shows which page failed. Earlier commits survive. A search snippet alone contributes no verified support.

[Source notes and AI disclosure](docs/sources.md#tools-and-assistance) · [Devpost description and submission checklist](docs/demo.md) · [OpenSpec change](openspec/changes/build-second-source/)
