# Judge walkthrough · 100 seconds

| Time | Action and narration |
| --- | --- |
| 0–12s | Choose **Evidence investigations** to open the METR case. “Did AI slow developers down? This claim concerns 16 experienced contributors working on familiar repositories. Five documents report the timing result.” |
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
