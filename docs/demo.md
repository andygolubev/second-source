# Judge walkthrough · 100 seconds

| Time | Action and narration |
| --- | --- |
| 0–12s | From home click **Demo gallery** and open **The Olympic cardboard bed rumor**. “Imagine seeing this claim again three years after the last Olympics. What did the organizers say, and what could the athletes actually test?” |
| 12–30s | Click **Replay**. Open the AFP card at the July 2021 stop. Read the passage on the maker’s strength test or the organizers’ explanation. |
| 30–48s | At July 2024, open **Metro** and use the numbered passage buttons. “A video can show that the bed survives someone jumping on it. To check why it was designed that way, we need a different source.” |
| 48–58s | Point to **Date unknown** and select the page. “We still have its words. We lack a date to place it in the sequence.” |
| 58–72s | Click **Second Source**, **Demo gallery**, then **How Apophis came off the risk list**. Select the December 2004 bulletin. “Older telescope images let researchers rule out one specific impact year, 2029.” |
| 72–90s | Select the 2013 and 2021 JPL cards. “The next two updates address different encounters, in 2036 and 2068. The timeline lets you check what each announcement actually changed.” |
| 90–100s | Click **Download .rl**. “These five pages and 15 matched passages are in the same Relate database you just saw. You can open the saved investigation offline.” |

## METR walkthrough for the reference reader

Start with `SECOND_SOURCE_REFERENCE_FIXTURES=1 make demo` and open `/?case=metr`.

| Time | Action and narration |
| --- | --- |
| 0–12s | Open the METR case. “Did AI slow developers down? This claim concerns 16 experienced contributors working on familiar repositories. Five documents report the timing result.” |
| 12–27s | Click **MarketScreener** in the graph. Read its passage and attribution. “This edition carries a Reuters dispatch. The two outlets lead to the same measurement and cohort.” |
| 27–40s | In **Set aside**, select the Reuters **publisher**. “Four reporting documents remain. The reprint loses its route. The paper, METR overview and Ars Technica still reach the experiment.” |
| 40–52s | **Restore baseline**, then select **Study → METR early-2025 trial**. “Coverage stays at five. No verified origin found in this investigation.” |
| 52–66s | Restore. Choose **Retrospective estimate**. “Twenty percent describes what developers believed after completing the work. Nineteen percent was the timing result. The forecast is a third finding.” |
| 66–80s | Scroll to **Which claims depend on it?** and **Next research question**. “All three depend on the same cohort. The graph prompts a search for a replication. In prepared mode I can inspect that question offline.” Open the search action, then close it. |
| 80–100s | Click **Download .rl**. At a terminal in the checkout run `uv run python -m second_source.cli inspect ~/Downloads/metr.rl estimate` (adjust for the download location). “This is the actual database. Here are the same five documents, one measurement and one verified origin, with passage IDs for the paths.” |

## Owner submission checklist

- [ ] Confirm eligibility, project dates, ownership, team details and third-party rights.
- [ ] Publish the intended public GitHub repository, include setup instructions and the inspectable store, and keep it public through the winner announcement.
- [ ] Add the required GitHub topic **relate** and the recommended **relate-neo4j-hackathon**.
- [ ] Record the walkthrough and provide a video accessible to judges without login.
- [ ] Submit the description, repository link, demo and disclosure of significant AI assistance and third-party tools on Devpost. [Official rules](https://relate.devpost.com/rules) · [Submission requirements](https://relate.devpost.com/#requirements)
