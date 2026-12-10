# Second Source · submission kit

## Devpost fields

**Title** — Second Source

**Tagline** — Find the source worth opening next. Trace what adds new observations and what takes you to the people who collected them.

**Project description**

A journalist checking a headline can open five articles and still have only one experiment. Second Source puts those articles on a timeline, opens the passage behind each attribution and traces which reports share an origin. The same reader can examine a rumor as it resurfaces and see which parts of it each source actually addresses.

In the Olympic cardboard-bed investigation, reporting from Tokyo and videos from Paris answer different questions. A video of athletes jumping on a bed can tell us about its strength. A claim about the organizers’ intentions needs a source that speaks to their decision. In our curated METR example, removing Reuters leaves another path to the observed timing result. Removing the originating study reduces support for that number to zero verified origins in the investigation.

An editor can mark sources as read and decide what to open next. Start with the ATLAS paper and add CERN’s announcement. You’ve traced two detector datasets but read only one detector team’s own account. The CMS paper adds zero new datasets and one firsthand account. Open its passage, then mark it as read. Each recommendation comes from comparing the stored evidence paths for this claim.

Each investigation is a persistent Relate database. Named, parameterized Cypher queries traverse passage attribution, group shared measurements and observations, compute exclusions and find dependent claims. A reader can download the file behind the screen and rerun the same query offline. Live research follows source leads within a five-page limit and keeps unavailable material visible.

**Built with and AI disclosure** — Relate 1.2.0, Python, Flask, Waitress, Pydantic and browser JavaScript. Tavily discovers and retrieves sources. Nebius Token Factory assesses passages and chooses follow-up searches. GitHub Actions deploys a Cloudflare Worker in front of a Nebius VM. Codex substantially assisted with planning, coding, source inspection, testing, documentation and demo preparation. OpenSpec records the product decisions. The home illustration was generated with OpenAI ImageGen. Playwright and FFmpeg were used to capture and caption the walkthrough. [Attribution and licenses](sources.md#tools-and-assistance)

| Devpost link | Destination |
| --- | --- |
| Repository | [andygolubev/second-source](https://github.com/andygolubev/second-source) |
| Working demo | [Choose your next source](https://second-source.info/next-source) · [Editor challenge](https://second-source.info/editor-challenge) · [Saved gallery](https://second-source.info/gallery) |
| Live research | [New investigation](https://second-source.info/?new=1) |
| Narrated product demo | [Watch with English captions](https://second-source.info/#how-it-works) · [MP4](../second_source/static/media/how-it-works.mp4) |
| Graph and exclusion walkthrough | [Captioned MP4](second-source-demo.mp4) |
| Inspectable database | [Download the CERN reading case](https://second-source.info/api/higgs/export) · [Download the timing case](https://second-source.info/api/metr/export) |
| Judge setup and model IDs | [Local startup](../README.md#run-locally) · [Live provider setup](../README.md#opt-in-to-live-research) |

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

## Before making the repository public

From the repository root, `git ls-files -- .auth` should print nothing. Use `git check-ignore .auth/tavily_api_key .auth/nebius_token_factory_api_key` to confirm both files are ignored. To repeat the history scan on a full clone with Gitleaks 8, run `gitleaks git --log-opts="--all --full-history" --redact=100 .`. Ship the checked-in investigation fixtures. Keep local credentials and personal investigation files outside submission attachments.

## Owner submission checklist

- [ ] Review the entry, confirm eligibility, team members, ownership, project dates and any earlier code. The first repository commit is dated November 23, 2026.
- [ ] Push the reviewed submission files and make the intended GitHub repository public. In the repository sidebar open **About → ⚙ → Topics**, add **`relate`** (required) and **`relate-neo4j-hackathon`** (recommended), then save. Keep the repo public with its topic through the winner announcement, scheduled for December 17.
- [ ] Open the repository and demo signed out. Check that the saved investigation loads, the video plays, and **Download .rl** works. For paid research, judges can supply their own Tavily and Nebius keys using the linked local instructions.
- [ ] In Devpost, paste the title, tagline, description, tools and AI disclosure above. Add the GitHub and hosted demo links. Upload the captioned MP4 to a judge-accessible video host if the form requests a video URL. Check playback without signing in.
- [ ] Submit by **Friday, December 11, 2026 at 6:00 p.m. Pacific (9:00 p.m. Eastern)**. The rules accept a working demo link or a video up to two minutes. The event checklist also asks for a one-to-two-minute video. [Official rules](https://relate.devpost.com/rules) · [Submission checklist](https://relate.devpost.com/#requirements)
