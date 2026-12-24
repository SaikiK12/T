# Deviations: vol_cost_v1 (R596)

## 2026-12-24, writer change: GitHub Actions
- **Why.** The page has one record at each cycle of the lab, seven a day at most, so a record is missing whenever no session runs. The owner asked for GitHub's workflows the same evening ("hésite pas à lancer sur GitHub workflow").
- **New writer.** From its first run, `.github/workflows/claude-vol-books.yml` is the only writer. It runs every hour and calls the unchanged `scripts/run_vol_cost.py record` when the last record is 3.4 hours old or more, so about every four hours, still under seven a day. No session calls `record` any more.
- **What it changes.** The records spread evenly over the day instead of the lab's hours. An order not served after twelve hours crosses at once or so, not up to four hours later. Sizes, waiting time, words and dates of the looks are as frozen.
- **State at the change.** One record (2026-12-24 17:38 UTC). Nothing of the journal had been looked at.
