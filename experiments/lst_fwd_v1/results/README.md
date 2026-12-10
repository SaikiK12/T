# R555 results (written by the read, never by hand)

Empty until the first read. `.github/workflows/claude-lst-fwd-read.yml` runs `scripts/run_lst_fwd.py scheduled`. It
writes one folder per stage, once.

- `interim/` (due 2027-06-13, window 2026-12-11..2027-06-10):
  - `.read_started` (created after every file is fetched and checked, before any statistic);
  - `inputs_manifest.csv` (each daily file's URL, status, sha256 and Binance CHECKSUM match);
  - `summary.json`. On CONTINUE it holds only `{"stage", "verdict"}`. On STOP it holds the full report below.
- `final/` (due 2027-12-13, window 2026-12-11..2027-12-10), not run if the interim read STOP:
  - `.read_started` and `inputs_manifest.csv`, as above;
  - `summary.json`:
    - the verdict (PROMISING, INCONCLUSIVE, DEAD or VOID_DATA) and the window;
    - the decision row (1x, 15 BNSOL): trips, full trips and full share, lower-bound and all-trip net in bp a day
      and € a day on 2,000 €, mean net per full trip, Poisson SE, positive-day share, worst month, best month's share;
    - the data check (traded minutes, candle mismatches, aggTrades in untraded minutes, missing days);
    - cash beside it (USD T-bill 1.13 bp, Livret A 0.47 bp a day), the 0.39 bar and the idle-book note;
    - every row: 1x, 2x, 3x and no-BNB costs, each at 10, 15 and 20 BNSOL;
  - `trips.csv`: every trip, with the volume traded strictly through its entry and exit quotes;
  - `by_month.csv`: the lower-bound net by month for every row. Read this table before the headline.

The FINDINGS is written by a session from these files. It must quote the PREREG's power table beside the verdict.
