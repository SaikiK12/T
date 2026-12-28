# Deviations: vol_cost_v1 (R596)

## 2026-12-24, writer change: GitHub Actions
- **Why.** The page has one record at each cycle of the lab, seven a day at most, so a record is missing whenever no session runs. The owner asked for GitHub's workflows the same evening ("hésite pas à lancer sur GitHub workflow").
- **New writer.** From its first run, `.github/workflows/claude-vol-books.yml` is the only writer. It runs every hour and calls the unchanged `scripts/run_vol_cost.py record` when the last record is 3.4 hours old or more, so about every four hours, still under seven a day. No session calls `record` any more.
- **What it changes.** The records spread evenly over the day instead of the lab's hours. An order not served after twelve hours crosses at once or so, not up to four hours later. Sizes, waiting time, words and dates of the looks are as frozen.
- **State at the change.** One record (2026-12-24 17:38 UTC). Nothing of the journal had been looked at.

## 2026-12-24 22:00 UTC, first automatic record missed
- The first run that had a record to write stopped before reading the book: the workflow installed the test list only, which has no `requests`. It now installs `requirements-net.lock` too. The record comes about 20 minutes late; the program is unchanged and nothing was looked at.

## 2026-12-28, the platform closed the contract
- **What.** From about 05:30 UTC the book of `mkts:BVIV` is empty and Hyperliquid's `meta` marks it `isDelisted`, like the 23 other contracts of the same deployer. No notice found on its pages; its documentation says that it "retains the right to halt, settle or delist the market" ([page](https://markets.xyz/docs/bviv-volmex-bitcoin-implied-volatility-index)). A halt cancels every order and settles every position at the platform's current mark. A guide seen in a search says that it had been halted and opened again once before.
- **What was done.** The hourly runs from 06:00 to 14:00 UTC failed because the frozen program expects a book. The workflow now asks first whether the book is open, and records nothing while it is closed. The program is unchanged; nothing of the journal was looked at.
- **What it means.** The records stop on 28 December unless the contract opens again. The look of 25 January 2027 reads what exists, by its own rules.
