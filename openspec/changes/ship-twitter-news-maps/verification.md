# Local verification · November 28, 2026

- From a fresh copy of the release tree without an auth or data directory, installed the locked dependencies and ran `make verify`. All 16 tests passed. An extra test edition imported from a fixture changed the API’s final day to 11 CNN editions while the preceding day stayed at 10. A rejected source relationship left the last successful store intact.
- Ran `BROWSER_PATH=/opt/brave.com/brave/brave make browser` on Linux. The walkthrough opened the default Elmo map, followed the NPR credit to Elmo’s post, refreshed the selected source, replayed the star-photo timeline and inspected an edition by touch at 390px. It exercised the existing evidence, exclusions, social comparison and research dialog as well.
- Reopened downloads and rebuilt the star-photo store locally. The final publication days show 2 posts, 3 newsroom stories and 22 NPR editions for Elmo; 3 posts, 3 newsroom stories and 10 CNN editions for the star photo.
- Opened the configured native live server at port 8765 and verified that New investigation enabled the existing research form. Prepared map use made no external provider requests. Docker was unavailable on this machine.
