# Demo gallery provenance

These Relate snapshots come from completed Second Source investigations. Each contains the original question, run ID, discovery records, source URLs, short passages and automatic assessments. The gallery reads the files directly. Opening or exporting them uses no provider credits.

To reproduce the Apophis card totals from the repository root, run the gallery query against its saved file. You can substitute the path to the browser download.

```sh
uv run --frozen python - <<'PY'
from pathlib import Path
from second_source.graph import connection, query, rows
with connection(Path("fixtures/gallery/gallery-apophis.rl"), read_only=True) as db:
    print(rows(db, query("gallery_sources"), claim="claim")[0])
PY
```

## The Olympic cardboard bed rumor

Five pages from five publishers, 15 matched passages and two links in those passages. **Replay** opens with AFP’s Tokyo reporting. Advance to July 2024 and select Metro or NBC to compare the Paris demonstrations. The fifth page, from Doğrula, has no date in the search data and appears under **Date unknown**.

The export contains three live research calls on November 29, 2026 UTC. The first (`d782ef532038436ca56af700a3e4ffaa`) read one fact-check. A Paris follow-up (`7cd0dcb399b447acbd255076d825a38f`) saved three additional pages before its synthesis failed validation. A final follow-up (`686a12736bdc45c69897a782e1208274`) added a fifth page and cited nine saved passages in its finding that the evidence contradicts the rumor. Search history retains the interrupted assessment.

- [AFP on the Tokyo rumor](https://factcheck.afp.com/doc.afp.com.9FC6VV)
- [FactCheck.org on the organizers’ stated purpose](https://www.factcheck.org/2021/07/scicheck-beds-for-olympic-athletes-were-not-designed-for-covid-19-concerns)
- [Metro on the athletes’ Paris demonstrations](https://metro.co.uk/2024/07/23/irish-olympian-attempts-debunk-anti-sex-beds-myth-paris-2024-21278320)
- [NBC on the Paris beds](https://www.nbc.com/nbc-insider/paris-2024-olympic-village-cardboard-beds-videos-airweave)
- [Doğrula on the Paris claim](https://www.dogrula.org/en/fact-checks/the-claim-that-the-cardboard-beds-at-the-paris-2024-olympics-are-anti-sex)

## How Apophis came off the risk list

Five pages and 15 matched passages. Three contemporary bulletins tell the story. Additional observations ruled out a 2029 impact in the 2004 bulletin. The 2013 release addresses 2036, and the 2021 release addresses 2068. A 2022 planetary-defense exercise and an encyclopedia page supply later context. The August 2026 endpoint is the search provider’s date for the encyclopedia page. It may reflect an edit.

The original search (`50f4096db2d8405b849102fc0eba3b70`) opened two pages. A follow-up (`16f88c7819e94a6bb06940495a04b13c`) looked for the original 2013 and 2021 JPL releases. The last search (`bece3a4b133a43ba8e4b474ad218eab2`) retrieved the December 2004 bulletin and compared the updates. All three ran on November 29, 2026 UTC.

- [CNEOS on the possible 2029 encounter](https://cneos.jpl.nasa.gov/news/news148.html)
- [JPL on the possible 2036 encounter](https://www.jpl.nasa.gov/news/nasa-rules-out-earth-impact-in-2036-for-asteroid-apophis/)
- [JPL on the longer-term assessment](https://www.jpl.nasa.gov/news/nasa-analysis-earth-is-safe-from-asteroid-apophis-for-100-plus-years/)
- [JPL on using Apophis for a planetary-defense exercise](https://www.jpl.nasa.gov/news/planetary-defense-exercise-uses-apophis-as-hazardous-asteroid-stand-in/)
- [Wikipedia overview](https://en.wikipedia.org/wiki/99942_Apophis)

Both featured snapshots came from the regular research and export endpoints in isolated workspaces. The source and assessment budgets were five pages each. Follow-ups used the existing search and planner budget options (up to five searches and ten planner calls per investigation). Each snapshot preserves the returned URLs and the actual passages, model judgments, and invocation records. The map can order coverage by date. Only an explicit attribution establishes that a later source cited an earlier one.

## Earlier gallery snapshots

The following examples remain accessible from their original bookmarked URLs.

### The first Alzheimer’s blood test

In May 2025, U.S. regulators cleared the first blood test to help diagnose Alzheimer’s disease in adults aged 55 and older who show symptoms.

Run `6cfe8bf8e0e74948b9067bfed2d210ec` started on 2026-11-28 UTC via the live research API. The saved finding is **qualified**.

- [FDA Clears First Blood Test Used in Diagnosing Alzheimer’s Disease | FDA](https://www.fda.gov/news-events/press-announcements/fda-clears-first-blood-test-used-diagnosing-alzheimers-disease)
- [May 16, 2025](https://www.accessdata.fda.gov/cdrh_docs/pdf24/K242706.pdf)

### The Parker Solar Probe launch

According to NASA’s Parker Solar Probe mission page, the spacecraft launched on August 12, 2018.

Run `39ac482041b34590b2a7f08342e84089` started on 2026-11-29 UTC via the live research API. The saved finding is **supported**.

- [Parker Solar Probe - NASA](https://www.nasa.gov/reference/parker-solar-probe)
- [Parker Solar Probe: The Mission](https://parkersolarprobe.jhuapl.edu/The-Mission/index.php)

The FDA file is an export of the earlier completed live acceptance case. The Parker Solar Probe case was run for the gallery with a two-page ceiling through the application’s research endpoint using Tavily and Nebius. The scientific findings, quotations and graph were not hand-seeded.
