# d_macro_release_fwd (R753): superseded by R754 before its first event

- **2026-12-21.** Review v1 of campaign edge-xasset-1 found four failure paths in R753's frozen runner
  (`scripts/forward_d_macro_release.py`):
  - an HTTP error other than 404 (or a network error) that persists after 4 tries on one file raised out of `run()`,
    so every later event, the status update and the 2027-12-20 read would stop until someone fixed it; a checksum
    mismatch did the same;
  - a zip whose Binance `.CHECKSUM` answered 404 was accepted at once as `none published`, although the PREREG says
    each file is checked;
  - FOMC records are keyed by statement month, so a meeting moved into another month would have been ticketed twice
    (old and new clock);
  - `results/.read_started` was created before the read was computed, so an exception at read time would have left
    the lane "already read" with no `read.json`.
- R753's runner and PREREG are frozen. [`d_macro_release_fwd_v2`](../d_macro_release_fwd_v2/PREREG.md) (R754) keeps
  R753's question, rule, window, costs, read date, power and forecasts, and fixes those paths in a new runner
  (`scripts/forward_d_macro_release_v2.py`).
- R753 never wrote a ticket and never read a forward price: its workflow runs only after the merge, and its one local
  run printed "before the start 2026-12-22T00:00:00Z: nothing fetched, nothing written". The workflow
  `.github/workflows/claude-d-macro-release-fwd.yml` now runs R754.
- The R753 row in `registry/rounds.csv` stays as registered (the journal is append-only); R754's row records the
  supersession. Forecasts F242 and F243 are voided by F244 and F245 and re-entered for R754 as F246 and F247.
- R753's runner and tests stay in the repo unchanged, because R753's PREREG hashes them.
