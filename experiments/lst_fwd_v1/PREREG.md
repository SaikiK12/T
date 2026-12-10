# PREREG: lst_fwd_v1. R553's BNSOL/SOL -30/0 resting quote, read forward (GE1)

- **Registry id:** R555
- **Owner (single writer):** the R555 lane worker (branch `claude/bnsol-fwd-r555`); after the merge, the workflow
  `.github/workflows/claude-lst-fwd-read.yml` writes `results/` and nothing else
- **Date registered (UTC):** 2026-12-10

Freeze with `lab.prereg.freeze()` before any statistic. After that, this file is never edited.

## Question
R553 found, in sample to 2026-11-17, that the BNSOL/SOL -30/0 resting quote adds +0.92 bp a day over the idle capital
at Binance's BNB retail fee, and +0.47 when only full fills count (`experiments/lst_discount_v1/FINDINGS.md`, "Yield
first" and "The fills"). **On a year of data that did not exist at this freeze, does the same rule, counting only full
fills, still add at least 0.39 bp a day of the stake, net at 7.5 bp a side?**

## The one-page approach (CLAUDE.md)
0. **What the lab knows.**
   - R553 (frozen rule, PASS in sample) and its post-run fill check. On BNSOL fitted: 47 trips in 754 days. 24 had at
     least 15 BNSOL traded strictly through both quotes inside the fill minute. Their mean net is 14.7 bp a trip
     (recomputed from `results/trips.csv` and `fill_check.csv`, this lane's `power` reads the same files).
   - The trips cluster. By quarter of exit: 10, 10, 6, 0, 1, 5, 12, 3 (2024Q4 to 2026Q4). A Poisson model understates
     the spread, so the power below bootstraps 30-day blocks.
   - The two critics of R553 (`docs/reviews/room_20261210/critic_r553_*.md`) and L107: a maker rule's per-trip t
     measures nothing; gate on the count of fills and their size.
   - No forward test of this pair exists. `scripts/seen_rounds.py --pages BNSOL` (2026-12-10) lists 15 pages: the
     pilot, its fee reader and critic, R553's critics, the Gemini triage and older queue notes. None is a forward
     read.
1. **Economic question.** Does the liquidity service R553 measured (buying BNSOL from hurried sellers below its
   envelope, selling back at the envelope) still pay a retail maker after the sample it was found in?
2. **Mechanism.** As R553 PREREG section 2, unchanged. "Assumed" for the forward period: that hurried sellers still
   come. Binance Margin's 2025-10-11 change removed one source; BNSOL kept trading below its envelope through 2026
   (R553 by-year: 17 trips in 2025, 20 in 2026).
3. **Barrier.** The fee. At 2x (15 bp a side) the edge is zero by construction (X − E = 30 bp).
4. **Fermi** (from R553's files, quoted above). 24 full trips in 754 days is 11.6 a year; at 14.7 bp, 0.47 bp a day.
   At the bar, 0.39 bp a day needs 9.7 full trips a year at 14.7 bp. **Capacity:** R553's median volume in a BNSOL
   fill minute was 818 BNSOL, so a 15 BNSOL stake (about 2,000 €, assumed) is not capacity-bound; its fill is.
5. **What we see that others do not.** Nothing. This is a forward check of a public-data replay.
6. **Cheapest decisive observation.** A year of daily public files, read once by a scheduled job. No session, key or
   order is needed.

## Data (fetched only at the read)
- **Source:** `https://data.binance.vision/data/spot/daily/klines/BNSOLSOL/1m/BNSOLSOL-1m-{day}.zip` and
  `.../aggTrades/BNSOLSOL/BNSOLSOL-aggTrades-{day}.zip`, public, keyless. Each zip is checked against Binance's own
  `.CHECKSUM` file. The URL, status and sha256 of each file are written to `results/<stage>/inputs_manifest.csv`.
- **Window:** quotes are live from **2026-12-11 00:00 UTC**, the day after this freeze. The first fair needs the 168
  hours before it, so the read also fetches 2026-12-04..10 (fair input only, no trip can start there).
  - **Interim:** window to 2027-06-11 00:00 UTC (182 days), due 2027-06-13.
  - **Final:** window to 2027-12-11 00:00 UTC (365 days), due 2027-12-13.
- **Nothing after 2026-11-18 was read in this session.** The runner's tests use synthetic files. One pre-seal day
  (2026-11-10) of both files was fetched into the session scratchpad to check the format, not committed:
  - both CHECKSUMs matched;
  - timestamps are in microseconds, with no header line;
  - the candle check found 0 mismatches on 612 traded minutes, and no aggTrade in an untraded minute.
- **GitHub's runners reach the host.** The lab's venue probe got HTTP 200 from data.binance.vision on 2026-11-10 (run
  42863150912, job log).
- **Missing files.** A 404 for a day within 5 days of the window's end means "not published yet". The read then defers
  without starting and tries again on the next scheduled day. An earlier 404 is a missing day: its minutes are flat
  at the previous close with no volume (no fill can happen), and the day is listed.
- **The fields (L088), checked inside the read.** For every traded minute, the 1m open, high, low, close and volume
  must equal the first, highest, lowest and last aggTrade price and the sum of quantities. Every untraded minute must
  hold no aggTrade. R553 found Binance's candles do not open at the previous close.

## Feature lineage and point-in-time availability

| Feature / formula | Parent fields | Provider, venue, instrument, units | Window and close rule | Computed time | Available by decision time? | Coverage | Missing rule |
|---|---|---|---|---|---|---|---|
| hourly close | 1m close | Binance spot BNSOLSOL, SOL per BNSOL | last minute of the hour (flat at the previous close if untraded) | hour end | yes | 2026-12-04 to the stage end | missing day: flat at the previous close |
| fair_k | hourly close | as above | sorted(close[k-168..k-1])[151] (R553 `fair_by_hour`) | open of hour k | yes, only closed hours | as above | as above |
| bid / ask | fair_k, last trade | as above | R553 `simulate`, E −30, X 0, 1 bp post-only guard | hour open, or the minute after a fill | yes | from 2026-12-11 00:00 | no quote before the first trade |
| trip | 1m low, high, volume | as above | R553 `simulate`: a fill when low < bid (high > ask) in a minute with volume | in the minute | the quote was live before the minute | as above | as above |
| entry qty through | aggTrades price, qty, time | as above, BNSOL | sum of qty with price < entry price, from the entry minute's start to the exit minute's start | at the read | not used to trade: it grades the trip | as above | missing day: no trades |
| exit qty through | as above | as above | sum of qty with price > exit price, from the exit minute's start to the next entry minute's start (or the window's end) | at the read | as above | as above | as above |

All inputs are point-in-time, one pair on one venue: no survivorship question. **A delisting** of BNSOL/SOL would
show as missing days. Past 10% of the window, the read says VOID_DATA (section "Decision").

## Rule
- **R553's BNSOL/SOL fitted row, imported unchanged.** `scripts/run_lst_fwd.py` imports `simulate`, `fair_by_hour`,
  `daily_pnl`, `RULES` and `FEES` from `scripts/run_lst_discount.py`, R553's frozen runner (hash below).
- The changes from R553 are the window, and that a position open at the window's end is closed at the last trade
  and charged the exit fee, as in R553.
- **Full trip at a stake of S BNSOL:** entry qty through ≥ S and exit qty through ≥ S. A trip open at the end needs
  only its entry full, since its exit is a mark.
  - This window is wider than R553's fill check, which counted only the fill minute. A quote not full in its first
    minute keeps resting at its price, so the volume through it until it is replaced counts.
  - Our order would have taken part of that volume, and a seller sweeping down fills the first bid it meets. So
    volume strictly through a level, with us resting there, fills us first, up to that volume (assumed; see blind
    zones).
- **Decision stake: 15 BNSOL** (R553's middle stake, about 2,000 € at the assumed price). Stakes of 10 and 20 BNSOL
  are reported.
- **Net per trip** = gross − 2 × fee. **Lower bound (decided on)** = sum of the full trips' nets / window days.
  **Upper value** = all trips (R553's frozen model), reported.

## Cost
Binance regular tier paying fees in BNB: **7.5 bp a side, maker** (R553 PREREG, "Cost";
`docs/reviews/room_20261208/reader_binance_lst_fees.md:17,20`). **1x = 7.5, 2x = 15, 3x = 22.5 bp a side**, plus
10 bp (no BNB). Assumed: the account holds BNB, and the fee schedule does not change in the window. No VIP tier, no
promotion.

## Break-even (before the freeze)
The edge per full trip is X − E = 30 bp, minus 15 bp of fees: **+15 bp at 1x** (R553 mean 14.7). Zero at 2x. The
bar needs 9.7 full trips a year at that margin. The rule is thin by count, not by margin.

## Decision (written as numbers; `decide_interim`, `decide_final`)
- **Interim** (182 days, due 2027-06-13): **STOP** if the decision row has ≤ 1 full trip, or the net sum over all
  trips is ≤ 0. Otherwise **CONTINUE**, and the interim writes the word only, no statistic.
  - Data trouble (below) gives CONTINUE_DATA_FLAG: it never stops the lane.
  - A STOP is final: the final read then does nothing.
  - If the interim never ran (the workflow was off in June), the final runs alone.
- **Final** (365 days, due 2027-12-13), on the decision row (1x, 15 BNSOL):
  - **VOID_DATA** if more than 0.5% of traded minutes fail the candle check, or more than 10% of the window's days
    (36) are missing.
  - **PROMISING** if all three hold:
    - lower-bound yield ≥ **0.39 bp a day**;
    - **≥ 8** full trips;
    - mean net per full trip ≥ **7.5 bp** (half R553's).
  - **DEAD** if the lower-bound yield is < **0.20 bp a day**.
  - **INCONCLUSIVE** otherwise.
- **What each verdict buys.**
  - PROMISING buys a proposal to the owner of a small real stake through `lab.gate.go_real()`. That is the second
    period the Harvey block rule asks for (the first was in sample). It is not money by itself.
  - DEAD and STOP close this rung: the BNSOL -30/0 maker quote at retail fee with the envelope fair.
  - INCONCLUSIVE leaves it open, with the route written in the FINDINGS. A second forward year would be a new lane.
- **One read per stage.** `results/<stage>/.read_started` is created after every file is fetched and checked, and
  before any statistic. A second read of a stage refuses.

## Power (the runner's own decision code, `python scripts/run_lst_fwd.py power`, 4,000 simulated years)
Each forward year is 13 blocks of 30 days, drawn with replacement from R553's BNSOL timeline (754 days, tail week
out). Full flags are R553's in-minute fill check at 15 BNSOL. The interim and the final read the same simulated year;
a STOP ends it. The shares are of the joint outcome:

| Truth (scenario) | Implied lower-bound yield | PROMISING | INCONCLUSIVE | DEAD | STOP at interim |
|---|---|---|---|---|---|
| as in sample | 0.47 | **0.641** | 0.253 | 0.032 | 0.075 |
| trips × 0.83 (at the bar) | 0.39 | 0.455 | 0.367 | 0.056 | 0.121 |
| trips × 0.5 | 0.23 | 0.097 | 0.452 | 0.183 | 0.268 |
| full share × 0.5 | 0.23 | 0.095 | 0.453 | 0.185 | 0.267 |
| net −7.5 bp a trip | 0.23 | 0.037 | 0.569 | 0.319 | 0.075 |
| trips × 0.25 | 0.12 | 0.003 | 0.137 | 0.277 | 0.583 |
| no trips | 0 | 0 | 0 | 0 | 1.000 |

- **Power** (PROMISING if R553's lower bound is the truth) is **0.64**, above 50%.
- **False PROMISING** at half the edge is 0.04-0.10.
- **Wrong kill** (DEAD or STOP) under the in-sample truth is 0.11.
- The full flags come from the in-minute check, which is narrower than this lane's window, so the power is a floor
  on that count.
- **Why one year and not less.** At the in-sample rate, half a year expects 5.8 full trips, under the 8 needed, so
  a 182-day final could rarely read PROMISING. The trips come in clusters, and a quarter with no trip (2025Q3)
  occurred in sample. Why not more: the stake's break-even question is the owner's this year, and the interim already
  stops a dead pair at half-time.
- **Standard error of the read.** The lower-bound yield has a Poisson SE of about 0.47/√11.6 = 0.14 bp a day at the
  in-sample rate, more with the clustering. So the 0.39 bar is a point gate, not a significance test. The power table
  is the error rate, and the FINDINGS must quote it.

## Blind zones (L104)
- **Cannot see:**
  - **Queue and size.** Volume strictly through a level is treated as filling us first, up to that volume. A seller's
    order that would have stopped at our level (a limit sell priced at it) is counted as through only if it printed
    below. Trades at our own price are never counted (the 2026-11 fill check: `qty_at_quote` is reported in R553
    only).
  - **Latency.** A quote is live at the hour open, and a new quote one minute after a fill.
  - Our own order's effect on later prices, and on the envelope fair.
  - A fee change inside the window, Binance's account rules, and BNB's own price risk.
  - **The idle book.** The stake must hold SOL to buy BNSOL. Held as SOL hedged with a short perp, its return is that
    hedge's carry and the perp venue's risk. **This lane does not measure it.** The yield is the overlay only, in the
    pair's own units.
  - Intraday clock: the hourly re-pricing is on UTC hours, as in R553.
- **False alarms it can raise:**
  - DEAD or STOP from a quiet year that would have been followed by a busy one (clustering: 0.11 under the in-sample
    truth).
  - VOID_DATA from a format change by Binance (a new column order or a header). A header line is handled. A column
    change fails the candle check, which is the intended reaction: no read is better than a wrong one.
  - A deferred read that never completes, if Binance stops publishing daily files. It shows as "deferred" in the job
    log every scheduled day.
- **Results it can never return:**
  - a yield above 30 − 15 = 15 bp a trip times the trip count (the margin is fixed);
  - any verdict before 2027-06-13 (interim) or 2027-12-13 (final);
  - an interim statistic when it reads CONTINUE;
  - the idle book's carry;
  - a WBETH result (not in this lane: R553 found it fading and under the bar under partial fills).
- **The clock guard.** The runner refuses to fetch before a stage is due, by the runner's system clock. A wrong clock
  on the runner could read early. GitHub's runners use NTP. The guard sits in `fetch` itself, so no code path can
  reach the data before the date.

## Pre-mortem: "it failed because…"
1. **BNSOL stopped trading at a discount.** Binance changed staking or Margin again, or market makers tightened the
   peg. A STOP or DEAD would then be right.
2. **Full fills were rarer than in R553.** Other makers sat at -30 bp, and the volume through was smaller than the
   stake. The decision reads full trips only, so this shows as INCONCLUSIVE or DEAD, not as a false PROMISING.
3. **The fair fell and stayed down.** A lasting move of the envelope leaves the ask high, and then exits near the
   entry. The mean net per full trip guard (7.5 bp) catches this.
4. **The workflow never ran.** The main session did not merge it, or GitHub disabled the schedule. The repository is
   public, and GitHub disables scheduled workflows in a public repository after 60 days with no activity. **This is
   likely if the lab goes quiet after 2026-12-10,** unless the lab's own bot commits count as activity (not checked). The read can then be
   started by hand (`workflow_dispatch`) on any later date. The window is fixed, so a late read is the same read.
5. **A format change.** Caught by the candle check as VOID_DATA (see blind zones).

Reason 4 changes nothing in the design: a late read is valid. It is named in the PR so the owner knows to re-enable
the workflow.

## Multiplicity
One decision row (the 15 BNSOL, 1x row); the other stakes and costs are reported, not decided on. **Trials: 1.**
Program trials before this round: 9,785,849; after: 9,785,850. This is the confirmation of one of R553's four rows,
chosen after R553's run by its fill check. Read against `registry.program_trials()`.

## Forecast (outside view, before the freeze)
- **Family: micro** (`registry/lane_families.csv`). Base rate: 1 pass of 7 decided (14%, `scripts/base_rates.py` on
  2026-12-10). The one pass is R553 itself. The lab's other in-sample passes outside carry rarely survived a forward
  period.
- **π = 0.25** that the forward lower-bound yield is truly ≥ 0.39. The evidence that lifts it above the family's 14%:
  - the margin is fixed by the fee arithmetic, not fitted;
  - BNSOL held in 2025 and 2026 in sample (0.71 and 0.89 bp a day, upper model).

  It stays well under a coin flip, for three reasons:
  - the in-sample lower bound is only 0.47 (Poisson t 0.83 against the bar);
  - Thorp's shrink halves it to about 0.24, under the bar;
  - the fill model's own blind zone.
- **Power** 0.64; **α** (PROMISING under a half edge) about 0.07.
- **P(PROMISING) = 0.25 × 0.64 + 0.75 × 0.07 ≈ 0.21** (F151).
- F152: the lane ends DEAD or STOP. 0.25 × 0.11 + 0.75 × 0.5 ≈ **0.40**.
- F153: the forward full-trip share at 15 BNSOL is at least R553's 0.51 (24 of 47): **0.60**. The wider fill window
  favours it, and more makers at the level would work against it.

## Stop rules
- One read per stage. No new levels, stakes, fees or windows after the freeze; a changed idea is a new lane.
- The idle book's carry is a separate question for a separate lane (the next step R553's FINDINGS names).

## Critic before the freeze
(filled before the freeze; see `docs/reviews/room_20261210/critic_r555_prereg.md`)

## Inputs
The runner refuses to read if any of these changed (`check_hashes`).

| File | sha256 |
|---|---|
