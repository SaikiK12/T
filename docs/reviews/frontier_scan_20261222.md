# Frontier scan: edges the lab never tested, ranked by EV per week, with three descriptive probes (2026-12-22)

Unit FRONTIER2 (resumes FRONTIER). Ids R860-R879, M1180-M1199, F400-F419, lane prefix `f_`.
Work in progress: this file is committed first to declare the data split before any return or yield statistic.

## Data split (declared and committed before any return or yield statistic)

- **Binance airdrop events** (`data/frontier_binance_airdrops/events.csv`, 136 announcements 2020-10..2026-12):
  - described: events whose `price_day` is before **2025-07-01** (90 rows);
  - unread, kept for a possible frozen test: every event with `price_day` on or after 2025-07-01 (46 rows). No
    price, return or yield of these rows is computed, printed or plotted by this unit. Counts of rows and parse
    fields (symbol, program, reward tokens) may be counted for coverage, nothing else.
- **Prediction-market sums** (`data/frontier_predmkt_20261222/`): one live snapshot of 2026-12-22. It is described
  as a snapshot only; a test needs forward snapshots taken after a freeze.
- Any new probe data fetched by this unit follows the same rule: history before 2025-07-01 is described, history
  from 2025-07-01 is left unread, live snapshots are descriptive.
