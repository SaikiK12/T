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

## 2026-12-28, evening: my repair of the morning had moved a file that R597 pins
- **What.** The repair above edited `scripts/record_vol_books.py`, which [R597](../vol_weekend_v1/PREREG.md) froze (`c2f82ed1…`). R597's program checks its pins before each look, so the look of 5 July 2027 would have stopped. Found by the Cursor agent (pull request 215), not by our guard: `scripts/frozen_inputs_check.py` read the pages only, and the lanes frozen by `scripts/freeze_lane.py` keep their pins in `inputs.json`.
- **What was done.** The frozen file is back byte for byte; the workflow runs `scripts/record_vol_books_live.py`, which calls it and only keeps the date when Hyperliquid's contract is closed; a one-sided Bitfinex book is still a failure, as frozen. The guard now reads every `inputs.json`; run over all of them, no other pinned file of a waiting lane has moved.
- **What it cost.** Nothing in the data: between 14:14 and this repair Bitfinex's rows were written by the same lines of code.

## 2026-12-28, recording paused after the delisting
- **What.** Hyperliquid's `meta` for the `mkts` perp dex still marks `mkts:BVIV` `isDelisted: true`. The `l2Book` reply is two empty sides. No other active BVIV or EVIV contract is listed on Hyperliquid. Bitfinex's BVIV and EVIV remain the live books.
- **The failures named here.** Run 102 of `claude-vol-books.yml` at 08:46 CET (07:46 UTC) and run 103 at 09:00 CET (08:00 UTC) called the frozen `scripts/run_vol_cost.py record` and stopped on `IndexError: list index out of range` at `bids[0]`. The hourly books recorder had already failed at 07:00 and 08:00 CET (runs 100 and 101) with `2 books kept; missing: hyperliquid mkts:BVIV: IndexError`.
- **What was done.** Frozen files stay frozen: R596 hashes `scripts/run_vol_cost.py`, R597 hashes `scripts/record_vol_books.py`. That recorder stays at the hash R597 froze. The live hourly books now come from `scripts/record_vol_books_live.py` (Bitfinex BVIV and EVIV only; an empty or one-sided book keeps the date and leaves the rest blank). `claude-vol-books.yml` still records those Bitfinex books for R597, and it no longer calls R596's recorder. `registry/rounds.csv` is append-only, so R596's REGISTERED row is left as written; the pause lives here.
- **Journal.** Nothing of the journal was looked at. Last record: 2026-12-28 04:00 UTC. The look of 25 January 2027 reads what the journal holds, by its own rules.
