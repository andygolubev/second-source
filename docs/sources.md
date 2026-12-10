# Evidence ledger

The prepared investigation concerns experienced contributors completing real issues in familiar repositories in early 2025. Randomization assigned issues to AI access or no AI. Developers recorded their screens and reported implementation time. The contrast in timing, the pre-task predictions and the post-study recollections identify three measurements within one recruited cohort. The data describe this investigation’s support for each scoped finding. [METR methods and scope](https://metr.org/blog/2025-07-10-early-2025-ai-experienced-os-dev-study/) · [Paper, abstract and versions](https://arxiv.org/abs/2507.09089)

| Edition | Passage provenance |
| --- | --- |
| Authors’ paper, arXiv v2, July 25, 2025 | Abstract identifies the 16 participants, 246 tasks and three distinct results. July 12 was the v1 submission date. [arXiv](https://arxiv.org/abs/2507.09089) |
| METR overview, July 10 | Methods and Core Result summarize the team’s own experiment. [METR](https://metr.org/blog/2025-07-10-early-2025-ai-experienced-os-dev-study/) |
| Ars Technica, July 14 | Kyle Orland links to the METR overview and study and reports all three figures. The curated paths follow the overview link. [Ars Technica](https://arstechnica.com/ai/2025/07/study-finds-ai-tools-made-open-source-software-developers-19-percent-slower/) |
| Reuters dispatch, July 10 | Identifies METR and interviews its researchers. Original web page access was unresolved (HTTP 401). The dispatch and its three figures were verified through the credited republication. The direct measurement relationship denotes identification of the study in prose. [Original URL](https://www.reuters.com/business/ai-slows-down-some-experienced-software-developers-study-finds-2025-07-10/) |
| MarketScreener, July 10 | Displays the Reuters byline, dateline, attribution to METR and the paragraph comparing prediction, recollection and timing. Each curated passage routes to the matching wire statement. [MarketScreener](https://www.marketscreener.com/news/latest/AI-slows-down-some-experienced-software-developers-study-finds-50481020/) |

IDs, exact short excerpts and original annotations are in [the fixture](../fixtures/metr.json). Document publisher means the outlet or host of this edition. Paper authorship belongs to the METR researchers. Selecting the METR publisher removes paths through its overview. Selecting the METR **study** removes the measurements wherever they are reported.

The synthetic case uses invented tools, tasks, documents and example.org addresses to exercise counting edge cases. Live cases contain discovered metadata, bounded quotations, review decisions and status information. Provider response bodies and full article text stay outside the stores.

The METR overview lists Joel Becker, Nate Rush, Beth Barnes and David Rein. The same four researchers authored the paper. The reporting-credit query counts the research team once across those two documents and Reuters once across the wire and its reprint. Evidence origins are counted separately from reporting credits. [Overview and contributors](https://metr.org/blog/2025-07-10-early-2025-ai-experienced-os-dev-study/) · [Paper authors](https://arxiv.org/abs/2507.09089)

## Two detectors at CERN

The measurement origin here is a detector's 2011–2012 collision-data campaign. ATLAS and CMS recorded separate collections at different collision points of the same accelerator. Counting two origins expresses this collection-level distinction. It makes no assumption that all systematic uncertainties are statistically independent. The first public versions of both papers on July 31 are pinned in the fixture. [ATLAS paper](https://arxiv.org/abs/1207.7214v1) · [CMS paper](https://arxiv.org/abs/1207.7235v1)

The CERN release is dated July 4 in its text. It reports the two preliminary results presented at the seminar. We model those as two preliminary measurements and the papers’ later fitted values as two more measurements using the respective campaigns. The release predates both papers and the graph contains no citation from it to either publication. [CERN release](https://repository.cern/records/tk9t9-k4z54) · [CERN openlab announcement](https://openlab-archive-iv-v.web.cern.ch/openlab-archive-iv-v/node/799.html) · [Curated data](../fixtures/higgs.json)

## Bluesky quote-posts

On November 26, 2026, we checked three public records through Bluesky’s public API. The two July 12 posts both embed the July 10 METR record. The fixture preserves the embedded record URI and content identifier (CID), UTC timestamps, short excerpts and public links. Its two branches are selected examples. The meaning-change labels are editorial readings of the visible words. [Original METR post](https://bsky.app/profile/metr.org/post/3ltn3t3amms2x) · [Job-performance wording](https://bsky.app/profile/rogueren.net/post/3ltqhc5ct522v) · [Test-specific wording](https://bsky.app/profile/elsieyork.bsky.social/post/3ltqzr5wlnc2l)

Each passage expresses a scoped claim. `QUOTES_POST` points from a later passage to the passage in the embedded record. The import checks the URI, CID and highlighted text. Relate traverses these edges around the selected claim for the comparison. Only the timing claim has an evidence path to the METR trial. The scope-preserving quote attributes its qualitative result to METR. The broader job-performance wording has a social link and zero verified origins in this case.

## Tools and assistance

The homepage walkthrough shows the curated trial, quote-post and newsroom credit cases, a fresh hosted search and a saved gallery investigation. The search returned one Xinhua page with three passages. The closing counts were queried from the downloaded timing store. Playwright captured the browser, FFmpeg edited the footage, and Kokoro-82M generated the English voiceover locally. English captions accompany the film. [Recorded investigation](https://second-source.info/?case=live-6d5915c4dfb4afbad74bd9e2faf84996&claim=claim#live-map) · [Kokoro model card](https://huggingface.co/hexgrad/Kokoro-82M)

Codex substantially assisted with planning, implementation, source inspection, test development and documentation. OpenSpec tracked the change. Relate runs all graph queries. Flask and Waitress serve the reader, Pydantic validates inference output, and Playwright exercises the UI. Optional live research uses Tavily and Nebius Token Factory. The paper-trail illustration was generated with OpenAI ImageGen. The interface uses Inter and Barlow Condensed. These fonts and STIX Two Text are bundled under the included SIL Open Font Licenses. [Font licenses](../second_source/static/fonts/) · [Relate SDK](https://github.com/relatedb/relate) · [OpenSpec](https://github.com/Fission-AI/OpenSpec)
