# Sample validation record

Validation date: 2026-09-25. Collection ran locally and was not deployed to DevX.

- First real fetch: 5 sources succeeded, 75 new documents.
- Second real fetch: 5 sources succeeded, 0 new, 0 updated, 75 unchanged.
- SQLite Cumulative: 75 unique documents and 75 initial content versions.
- 9 offline synthetic tests passed, covering time zones, missing times, error pages, unsafe links, keyword boundaries, repeated runs, version history and partial failure.
- Every raw response file was checked to exist and match its SHA-256; event time, severity and business impact fields remain empty.
- The results preview was opened in a browser and the first screen was checked.

## Source counts for this run

- fed_press: 20
- sec_press: 20
- cftc_press: 10
- ecb_press: 15
- bis_press: 10

## Data quality hints

- feed_summary_may_be_truncated: 19
- feed_summary_repeats_title: 20
- missing_feed_summary: 25

These hints show that feed content is incomplete; a successful collection is not the same as having full text or a completed risk analysis.
