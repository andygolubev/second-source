# Judge demo

## Purpose

Give a first-time visitor a shareable investigation they can understand in one minute and independently reproduce from its portable database.

## ADDED Requirements

### Requirement: Shareable prepared branch
A visitor SHALL be able to open a public prepared comparison without an account or provider credentials. A share link SHALL preserve the case and compared post. A prepared case SHALL identify its curated scope and use local data for all comparison and exclusion actions.

#### Scenario: A colleague opens a shared comparison
- **WHEN** a visitor opens a link to the test-specific quote-post in a fresh browser session
- **THEN** the page selects that branch, displays the source excerpts and shows one verified origin without launching a live search

### Requirement: Reproducible presentation
A judge SHALL be able to download the prepared store and reproduce its attribution branches and scoped counts with a documented local command. The public demonstration SHALL expose only intended public cases.

#### Scenario: Reopen the downloaded graph
- **WHEN** a judge opens the social case export using the documented Relate version
- **THEN** both quote-post references resolve to the same earlier post and the two claim scopes reproduce their different support totals

#### Scenario: Public demo service restarts
- **WHEN** the public demo restarts with the deployed volume
- **THEN** its prepared links and downloads work again, the list contains the approved public cases, and viewing or exporting a case incurs zero external inference calls
