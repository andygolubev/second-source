# Second Source · submission kit

## Devpost fields

### Project name

Second Source

### Elevator pitch

Five links can lead back to one experiment. Trace a headline to the people who measured it, see what survives when a source drops out, and choose what to read next.

### Project story

#### Why an editor needs a second source

Your editor wants a second source for “AI made developers 19% slower.” Five links land in your inbox. Did anyone else measure it?

All five documents in this investigation trace to one METR experiment. Sixteen experienced contributors working in familiar open-source repositories took 19% longer on average when AI tools were allowed. Click the MarketScreener passage to see the Reuters credit behind it. [Try the editor challenge](https://second-source.info/editor-challenge) · [METR’s account of the trial](https://metr.org/blog/2025-07-10-early-2025-ai-experienced-os-dev-study/)

#### What changes when you set a source aside?

Set aside Reuters. Four documents remain, and Ars Technica still leads to the measured result. Restore all sources and set aside the METR study. Five documents remain on screen and the verified origin count drops to zero. An editor looking for a replication now knows what to ask the reporter for.

Change the headline from taking longer on these tasks to being “worse at your job.” The repost still traces to METR. The broader claim has no verified origin in this investigation. [Compare the wordings](https://second-source.info/editor-challenge?headline=job#words)

#### Which source should I open next?

In the Higgs case, start with the ATLAS paper and mark CERN’s announcement as read. You’ve reached two detector datasets and read one team’s own account. The CMS paper adds **zero new datasets and one firsthand account**. Select **Show evidence** to read what the CMS team observed. [Choose your next source](https://second-source.info/next-source)

#### How the graph earns those numbers

Each investigation is a single Relate database. A passage links a claim to an earlier passage or a measurement. The measurement links to its study and observations. Recording attribution at the passage level lets one paper describe its authors’ data in one paragraph and cite another team in the next.

Embedded Relate 1.2.0 runs the Cypher that follows those paths, counts distinct collections, applies exclusions and ranks unread sources. Missing attribution shows up as **contribution unknown**. Download the same file to reproduce the answer. [CERN database](https://second-source.info/api/higgs/export) · [Ranking query](https://github.com/andygolubev/second-source/blob/main/queries/next_source_gains.cypher)

#### From a new claim to a source map

Paste a claim and watch the app find pages, check quotations and follow leads, up to five sources per investigation. The filmed Eiffel Tower search returned three passages from one page. Open its evidence note to see exactly which words support the finding. [96-second demo](https://second-source.info/#how-it-works) · [Saved search](https://second-source.info/?case=live-6d5915c4dfb4afbad74bd9e2faf84996&claim=claim#live-map)

### Built with

Relate by Neo4j, Cypher, Python, Flask, Waitress, Pydantic, JavaScript, Tavily, Nebius Token Factory, Nebius AI Cloud, Cloudflare Workers, Docker, GitHub Actions, OpenSpec, OpenAI Codex, Playwright, FFmpeg, Kokoro.

### Relate, third-party tools and significant AI use

Relate runs in the Python process in persistent single-file mode. The app uses transactions, bounded forward and reverse traversals, distinct origin counts and full-text passage search. Tavily Search and Extract discover and retrieve pages. On Nebius Token Factory, `deepseek-ai/DeepSeek-V4-Pro-0813` plans follow-ups and synthesizes findings, and `Qwen/Qwen3-30B-A3B-Instruct-2507` assesses passages. The backend validates structured records and matches quoted text to the retrieved page. Relate computes the evidence counts. A Nebius VM serves the app through a Cloudflare Worker deployed by GitHub Actions.

OpenSpec tracked design decisions. OpenAI Codex substantially assisted with design, programming, source inspection, testing, documentation and demo preparation. OpenAI ImageGen generated the paper-trail illustration. The video is a recording of Second Source, captured with Playwright and edited with FFmpeg, with English narration generated using Kokoro-82M. The bundled fonts have SIL Open Font Licenses. The source ledger credits the papers, reporting and original posts. [Source and media credits](https://github.com/andygolubev/second-source/blob/main/docs/sources.md) · [Voice model](https://huggingface.co/hexgrad/Kokoro-82M)

### Prior work

The public repository and first application commit are dated November 23, 2026, during the contest period. That commit includes the Python app, Cypher queries, case fixtures and tests. Pre-existing components include the open-source Relate engine, Python and JavaScript tooling, the inference and narration models, and licensed fonts. The reporting, papers and posts used as evidence are credited to their original authors. [First application commit](https://github.com/andygolubev/second-source/commit/0437e42) · [Dependency lock](https://github.com/andygolubev/second-source/blob/main/uv.lock) · [Source ledger](https://github.com/andygolubev/second-source/blob/main/docs/sources.md)

### Judge setup

With Git, Python 3.11 or later, uv and make installed, run the following commands. The lockfile installs `relate-db==1.2.0`. Open the [local editor challenge](http://127.0.0.1:8765/editor-challenge). The prepared cases and saved gallery run without credentials.

```sh
git clone https://github.com/andygolubev/second-source.git
cd second-source
make demo
```

To reproduce the CERN reading result from a second terminal in the checkout, run this command. The same command accepts a downloaded investigation in place of `fixtures/higgs.rl`.

```sh
uv run --frozen python -m second_source.cli next-source fixtures/higgs.rl boson atlas cern
```

For a fresh paid search, run `make auth-init`. Put **your own** Tavily key in `.auth/tavily_api_key` and Nebius Token Factory key in `.auth/nebius_token_factory_api_key`, one value per file on your machine. Run `make stop`, then `make live`, open the local site and choose **New investigation**. The filmed search begins at 0:57. [Model IDs and limits](https://github.com/andygolubev/second-source#opt-in-to-live-research)

### Try it out

| Field | Link |
| --- | --- |
| Public repository | [github.com/andygolubev/second-source](https://github.com/andygolubev/second-source) |
| Working demo | [Editor challenge](https://second-source.info/editor-challenge) |
| Reading recommendation | [Choose your next source](https://second-source.info/next-source) |
| Demo video | [Watch with captions](https://second-source.info/#how-it-works) · [Download the MP4](https://second-source.info/static/media/how-it-works.mp4) |
| Persistent Relate store | [Download the CERN case](https://second-source.info/api/higgs/export) |
| Installation | [Run locally](https://github.com/andygolubev/second-source#run-locally) |

## Narrated product demo

The 96-second film opens with the editor challenge. The live segment records a new search on the hosted site. It returned three passages from one Xinhua page. The evidence note selects the passage about the six-metre increase to 330 metres. English captions are available in the player and MP4. Playwright recorded the UI, Kokoro generated the voiceover and FFmpeg edited the waiting time. [Recorded live investigation](https://second-source.info/?case=live-6d5915c4dfb4afbad74bd9e2faf84996&claim=claim#live-map) · [Voice model](https://huggingface.co/hexgrad/Kokoro-82M)

| Time | On screen |
| --- | --- |
| 0–16s | “My editor asked for a second source. I found five links. Did I do my job?” Follow the MarketScreener edition to its Reuters credit. |
| 16–36s | Set aside Reuters, restore the baseline, then set aside the trial. Read the graph’s counts for each selection. |
| 36–46s | Start with the ATLAS paper marked as read. Open the CERN announcement’s card and mark it as read. The list reaches two detector datasets and one firsthand account. |
| 46–57s | Inspect the CMS paper’s passage. It adds zero new datasets and one firsthand account. Mark it as read to see both collecting teams represented. |
| 57–77s | Start the Eiffel Tower search. Follow retrieval and passage assessment, copy the evidence note, then open its exact passage. |
| 77–96s | Open a saved gallery investigation, replay the timeline, download the timing case and reproduce the answer from the file. |

## Check the recommendation

The reading-list tests exercise all 56 possible selections across the three curated cases, comparing both gains for each of 124 unread-source choices. Expected origin memberships are listed independently in the test. Two saved live investigations also exercise abstention on ten pages with no verified measurement origin. These are checks of graph behavior on documented records. Live extraction accuracy needs its own evaluation. [Tests](../tests/test_next_source.py) · [Source ledger](sources.md)

```sh
uv run --frozen python -m unittest discover -s tests -p test_next_source.py -v
```

## Graph and exclusion walkthrough

The 95-second recording opens with the hosted gallery and its saved live search. The second uses the local reference fixture and a real download. Run `make demo` and open the [local METR reader](http://127.0.0.1:8765/?case=metr).

| Time | On screen |
| --- | --- |
| 0–13s | Open the gallery and the Olympic cardboard-bed investigation. |
| 13–40s | Replay the published timeline. Read Metro’s Paris report and AFP’s Tokyo fact-check. |
| 40–56s | Open the local METR reader. Trace the MarketScreener edition to its credited Reuters dispatch. |
| 56–74s | Set aside Reuters, restore, then set aside the study. Watch the origin count change from one to zero. |
| 74–95s | Restore the baseline. Select the retrospective estimate, download the store, and reproduce the counts with the CLI. |

## METR walkthrough for the reference reader

Start with `make demo` and open `/?case=metr`.

| Time | Action and narration |
| --- | --- |
| 0–12s | Open the METR case. “Did AI slow developers down? This claim concerns 16 experienced contributors working on familiar repositories. Five documents report the timing result.” |
| 12–27s | Click **MarketScreener** in the graph. Read its passage and attribution. “This edition carries a Reuters dispatch. The two outlets lead to the same measurement and cohort.” |
| 27–40s | In **Set aside**, select the Reuters **publisher**. “Four reporting documents remain. The reprint loses its route. The paper, METR overview and Ars Technica still reach the experiment.” |
| 40–52s | **Restore baseline**, then select **Study → METR early-2025 trial**. “Coverage stays at five. No verified origin found in this investigation.” |
| 52–66s | Restore. Choose **Retrospective estimate**. “Twenty percent describes what developers believed after completing the work. Nineteen percent was the timing result. The forecast is a third finding.” |
| 66–80s | Scroll to **Which claims depend on it?** and **Next research question**. “All three depend on the same cohort. The graph prompts a search for a replication. In prepared mode I can inspect that question offline.” Open the search action, then close it. |
| 80–100s | Click **Download .rl**. At a terminal in the checkout run `uv run python -m second_source.cli inspect ~/Downloads/metr.rl estimate` (adjust for the download location). “This is the actual database. Here are the same five documents, one measurement and one verified origin, with passage IDs for the paths.” |

## Pre-submission checks

Checked December 10, 2026, against public commit `d6195d2`.

- [x] GitHub’s public repository API returned both `relate` and `relate-neo4j-hackathon`. The repository uses the MIT license.
- [x] A fresh, unauthenticated clone started with `make demo` and an empty investigation list. All 55 automated tests passed with the packaged Relate version. The CERN store downloaded from the production site reproduced the public reading-list API result with the documented local command.
- [x] A signed-out browser exercised the METR exclusions, the CERN reading list and the saved Apophis timeline. The 96.4-second film played and its captions loaded. The film shows a new paid-provider search beginning at 0:57. The completed investigation is also available as a saved case.
- [x] Gitleaks 8.30.1 reported zero findings across all 25 commits in the fresh public clone. No paths under `.auth/` were tracked. To repeat the scan, run `gitleaks git --log-opts="--all --full-history" --redact=100 .`.

## Owner submission checklist

- [ ] Confirm the project start date, any personally owned code reused from before the contest, eligibility, team membership and rights to the submission materials. Include any earlier code in the **Prior work** field.
- [ ] Enter the fields above and add the **working demo** link. Include the AI and prior-work disclosures in the project story if the form has no separate fields.
- [ ] Upload the 96-second MP4 to YouTube or Vimeo with playback available to signed-out viewers. Put its watch URL in Devpost’s dedicated video field and test the preview. The self-hosted player is also suitable for **Try it out**. [Devpost video instructions](https://help.devpost.com/article/85-uploading-a-demo-video)
- [ ] Have one team member submit the single entry and list all teammates. Check that the dashboard shows **Submitted**, and retain the entry URL or confirmation. The deadline is **Friday, December 11, 2026 at 6:00 p.m. PST / 9:00 p.m. EST**, or **02:00 UTC on December 12**. Keep the repo public and tagged through the December 17 winner announcement. [Official rules](https://relate.devpost.com/rules) · [Event checklist](https://relate.devpost.com/#requirements)
