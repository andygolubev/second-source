# Verification · December 5, 2026

The public editor challenge reads the packaged timing and quote-post stores. The saved live gallery and the newsroom map retain their separate source records. [Open the editor challenge](https://second-source.info/editor-challenge)

| Timing selection | Reporting documents | Distinct measurements | Verified origins |
| --- | ---: | ---: | ---: |
| All sources | 5 | 1 | 1 |
| Set aside Reuters | 4 | 1 | 1 |
| Set aside the study | 5 | 0 | 0 |
| Restore all sources | 5 | 1 | 1 |

The MarketScreener edition remains inspectable when its path through Reuters is excluded. The paper, overview and Ars still reach the measurement. The coded trial wording in the separate quote-post store returns two documents, one measurement and one origin. The broader job-performance wording returns one document, zero measurements and zero origins.

## Checks performed

- On Linux aarch64 with Python 3.13 and Relate 1.2.0, exported the staged release tree into a new directory, installed the frozen dependencies and ran `make verify`. All 45 tests passed, including correction of an earlier publisher credit after retrieving a wire byline. The persistent-store experiment and packaged query passed. `make demo` served the challenge and gallery with an empty case menu and no credential directory. `make stop` stopped that instance.
- Ran `BROWSER_PATH=/usr/bin/brave-browser make browser`. Checked keyboard and touch controls, native form submissions with JavaScript disabled, independent filters, back and reload, both clipboard paths, opening a cited passage, replay and download. The newsroom case retained two posts, three newsroom stories and 22 dated editions under NPR. Reduced-motion mode preserved the same interactions.
- Ran the editor browser checks signed out through the public hostname at 1280- and 390-pixel viewport widths. Reopened the exported timing file with Relate and reproduced the baseline. The public video played and sought with English captions. FFprobe reported 96.4 seconds, H.264 video, AAC audio and an English subtitle stream.
- Submitted a new Eiffel Tower investigation through the public form using the configured live providers. The form reported search, page retrieval and passage assessment, then opened the result. Three checked passages came from one Xinhua document. The copied note cites the six-metre increase to 330 metres and reports one reporting source and zero verified measurement origins. Reopening this export and the earlier saved investigation reproduced the same distinction. [Recorded investigation](https://second-source.info/?case=live-6d5915c4dfb4afbad74bd9e2faf84996&claim=claim#live-map)
- The four deployment-action tests passed locally. The staged secret scan reported zero findings and Git continued to exclude the local credential paths. The backend release passed health and query checks on the VM and through the public Worker.

## Reproduce

Run `make verify` and `make browser` from the checkout. The standalone command for the file downloaded from the challenge is `uv run --frozen python -m second_source.cli inspect ~/Downloads/metr.rl timing`. The returned `after` object contains the three baseline counts.
