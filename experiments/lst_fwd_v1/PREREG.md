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
fills, still add at least 0.39 bp a day of the stake, net at 7.5 bp a side?** The 0.39 is the stake's break-even,
1.52 bp a day, less cash at 1.13 (`docs/reviews/yields_20261203.md:10`; R553 PREREG, "Question").

## The one-page approach (CLAUDE.md)
0. **What the lab knows.**
   - R553 (frozen rule, PASS in sample) and its post-run fill check. On BNSOL fitted: 47 trips in 754 days. 24 had at
     least 15 BNSOL traded strictly through both quotes inside the fill minute. Their mean net is 14.7 bp a trip
     (recomputed from `results/trips.csv` and `fill_check.csv`, this lane's `power` reads the same files).
   - The trips cluster. By quarter of exit: 10, 10, 6, 0, 1, 5, 12, 0, 3 (2024Q4 to 2026Q4; two empty quarters). A
     Poisson model understates the spread, so the power below bootstraps 30-day blocks.
   - **The full-fill yield is falling.** By exit year, full trips and their net per window day:
     - 2024: 2 of 10, 0.39 (76 days);
     - 2025: 14 of 17, 0.59;
     - 2026: 8 of 20, **0.36, under the bar** (321 days to 11-17).

     The 2026 full share is 40%. The upper model (all trips) gave 0.71 and 0.89 in 2025 and 2026: the fill, not the
     discount, is what weakened.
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
   fill minute was 818 SOL of quote volume, about 755 BNSOL. So a 15 BNSOL stake (about 2,000 €, assumed) is not
   capacity-bound; its fill is. (R553's FINDINGS calls the 818 "BNSOL"; it is the kline's quote column, in SOL.)
5. **What we see that others do not.** Nothing. This is a forward check of a public-data replay.
6. **Cheapest decisive observation.** A year of daily public files, read once by a scheduled job. No session, key or
   order is needed.

## Data (fetched only at the read)
- **Source:** `https://data.binance.vision/data/spot/daily/klines/BNSOLSOL/1m/BNSOLSOL-1m-{day}.zip` and
  `.../aggTrades/BNSOLSOL/BNSOLSOL-aggTrades-{day}.zip`, public, keyless. Each zip is checked against Binance's own
  `.CHECKSUM` file when one is published. A zip whose CHECKSUM is missing is kept and marked "none published" in the
  manifest; the candle check is then its only check. The URL, status and sha256 of each file are written to `results/<stage>/inputs_manifest.csv`.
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
  at the previous close with no volume (no fill can happen), and the day is listed. A missing day among the seven
  fair-input days (2026-12-04..10) makes the read VOID_DATA, since the first week's fair would be wrong.
- **The fields (L088), checked inside the read, before it starts.** For every traded minute, the 1m open, high, low, close and volume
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
- **Net per trip** = gross − 2 × fee.
- **Full-fill yield (decided on)** = sum of the full trips' nets / window days. It is not a lower bound on what a
  bot would earn: the volume through is counted after the fill, with no queue position (see blind zones). R553 called
  the same quantity a "lower bound"; here it is the full-fill yield.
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
- **Interim** (182 days, due 2027-06-13, read only until 2027-08-12): **STOP** if the decision row has ≤ 1 full trip, or the net sum over all
  trips is ≤ 0. Otherwise **CONTINUE**, and the interim writes the word only, no statistic.
  - Data trouble (below) gives CONTINUE_DATA_FLAG: it never stops the lane.
  - A STOP is final: the final read then does nothing.
  - If the interim was not read by 2027-08-12 (60 days after its due date), it is skipped for good. The final then
    runs alone. This stops a late run (the monthly fallback line) from reading the 182-day interim in, say, October,
    and stopping the lane on stale data.
  - The interim's STOP fires only on ≤ 1 full trip or a net loss. It is a stop for a pair that has gone quiet, not
    for a weak edge (power table: 0.075 STOP under a half margin).
- **Final** (365 days, due 2027-12-13), on the decision row (1x, 15 BNSOL):
  - **VOID_DATA** if any of these holds:
    - more than 0.5% of traded minutes fail the candle check;
    - more than 10% of the window's days (36) are missing;
    - a fair-input day is missing.
  - **PROMISING** if all three hold:
    - full-fill yield ≥ **0.39 bp a day**;
    - **≥ 8** full trips;
    - mean net per full trip ≥ **7.5 bp** (half R553's).
  - **DEAD** if the full-fill yield is < **0.20 bp a day**.
  - **INCONCLUSIVE** otherwise.
- **What each verdict buys.**
  - PROMISING buys a proposal to the owner of a small real stake through `lab.gate.go_real()`. That is the second
    period the Harvey block rule asks for (the first was in sample). It is not money by itself.
  - DEAD and STOP close this rung: the BNSOL -30/0 maker quote at retail fee with the envelope fair.
  - INCONCLUSIVE leaves it open, with the route written in the FINDINGS. A second forward year would be a new lane.
- **One read per stage.** `results/<stage>/.read_started` is created after these steps, and before any trip is
  simulated or any statistic computed:
  - every file is fetched and its CHECKSUM matched;
  - the files are loaded;
  - the candle check is done.

  A second read of a stage refuses.
  - **A crash before the start** (a loader error, say from a new column) starts nothing. The job fails, and the next
    scheduled day tries again.
  - **A crash after the start** writes `summary.json` with verdict VOID_ERROR and the error's type, and the stage is
    spent.
  - **"One read" means one committed read.** If all four pushes of the results fail, the next scheduled run reads
    again on the same frozen window.

## Power (the runner's own decision code, `python scripts/run_lst_fwd.py power`, 4,000 simulated years)
Each forward year is 13 blocks of 30 days, drawn with replacement from R553's BNSOL timeline (754 days, tail week
out). Full flags are R553's in-minute fill check at 15 BNSOL. The interim and the final read the same simulated year;
a STOP ends it. The shares are of the joint outcome:

| Truth (scenario) | Implied full-fill yield | PROMISING | INCONCLUSIVE | DEAD | STOP at interim |
|---|---|---|---|---|---|
| as in sample | 0.47 | **0.641** | 0.253 | 0.032 | 0.075 |
| trips × 0.83 (at the bar) | 0.39 | 0.455 | 0.367 | 0.056 | 0.121 |
| trips × 0.5 | 0.23 | 0.097 | 0.452 | 0.183 | 0.268 |
| full share × 0.5 | 0.23 | 0.095 | 0.453 | 0.185 | 0.267 |
| net −7.5 bp a trip | 0.23 | 0.037 | 0.569 | 0.319 | 0.075 |
| trips × 0.25 | 0.12 | 0.003 | 0.137 | 0.277 | 0.583 |
| no trips | 0 | 0 | 0 | 0 | 1.000 |

- **Power** (PROMISING if R553's full-fill yield is the truth) is **0.64**, above 50%.
- **False PROMISING** at half the edge is 0.04-0.10.
- **Wrong kill** (DEAD or STOP) under the in-sample truth is 0.11.
- **The fill definition moves the table.** The full flags above come from R553's in-minute check. This lane's window
  (entry to exit, exit to next entry) counts at least as many. At its upper end every trip is full. The same code
  with every trip full (`power`, second block) gives:

  | Truth (every trip full) | Implied yield | PROMISING | INCONCLUSIVE | DEAD | STOP |
  |---|---|---|---|---|---|
  | as in sample | 0.92 | 0.928 | 0.045 | 0.003 | 0.024 |
  | trips × 0.5 | 0.46 | 0.557 | 0.286 | 0.049 | 0.109 |
  | trips × 0.25 | 0.23 | 0.081 | 0.406 | 0.195 | 0.318 |

  So the false-PROMISING rate at a true yield near 0.23 is 0.04-0.10 under both fill definitions. The power at a true
  yield near 0.46 is 0.56-0.64.
- **Why one year and not less.** At the in-sample rate, half a year expects 5.8 full trips, under the 8 needed, so
  a 182-day final could rarely read PROMISING. The trips come in clusters, and a quarter with no trip (2025Q3)
  occurred in sample. Why not more: the stake's break-even question is the owner's this year, and the interim already
  stops a pair that has gone quiet at half-time.
- **Standard error of the read.** The full-fill yield has a Poisson SE of about 0.47/√11.6 = 0.14 bp a day at the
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
  - **The post-only guard** uses the last trade, not the book. After a fall, a bid at last × (1 − 1 bp) could cross a
    lower ask and be rejected (LIMIT_MAKER) or fill as a taker. R553 called it "assumed sufficient" (FINDINGS); it is
    unmeasured here too.
  - **The exit leg's window** can run for days (exit to next entry), with the ask assumed to rest at its first fill
    price. A real bot re-prices it each hour.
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
- **π = 0.20** that the forward full-fill yield is truly ≥ 0.39.
  - The evidence that lifts it above the family's 14%: the margin, 30 bp, came from the fee arithmetic (twice the
    round trip). It was chosen after the pilot's counts at -30/-5, so it is not blind (R553 FINDINGS).
  - It stays well under a coin flip, for four reasons:
    - the in-sample full-fill yield is only 0.47 (Poisson t 0.83 against the bar);
    - 2026 alone was 0.36, under the bar, with a 40% full share;
    - Thorp's shrink halves it to about 0.24;
    - the fill model's own blind zone.
- **Power** 0.56-0.64 at a true 0.46-0.47; **α** (PROMISING at a true 0.23) 0.04-0.10, taken as 0.07.
- **P(PROMISING) = 0.20 × 0.60 + 0.80 × 0.07 ≈ 0.18** (F151).
- **F152: the lane ends DEAD or STOP.** Under the in-sample truth, 0.11. Under the weak rows of the first table
  (0.23), 0.39-0.45; under the second table's weak row, 0.51. Taken as 0.45 for the 80%: 0.20 × 0.11 + 0.80 × 0.45
  ≈ **0.38**.
- **F153: the forward full-trip share at 15 BNSOL is at least 0.51**, R553's share (24 of 47): **0.50**. The wider
  fill window favours it. The most recent year, 2026, was 0.40.

## Stop rules
- One read per stage. No new levels, stakes, fees or windows after the freeze; a changed idea is a new lane.
- The idle book's carry is a separate question for a separate lane (the next step R553's FINDINGS names).

## Critic before the freeze
A Haiku critic read the draft, the runner, the tests and the workflow
(`docs/reviews/room_20261210/critic_r555_prereg.md`). It raised 4 blocking findings and 12 minor ones, and found no
look-ahead in the fair or the quote. It reproduced the power table exactly.
- **Blocking, all fixed:**
  - the empty Inputs table (filled below at the freeze);
  - a crash after the start would spend a stage with no verdict. The loader and candle check now run before the
    start, and a later crash writes VOID_ERROR;
  - a late interim could read in, say, October and stop the lane. The interim is now skipped after 2027-08-12;
  - the error rates were computed under narrower fill flags than the decision uses. A second table now gives them
    with every trip full.
- **Minor, fixed:**
  - the quarters (two empty quarters, not one);
  - 818 is SOL of quote volume, about 755 BNSOL;
  - the CHECKSUM-404 case is stated;
  - a missing fair-input day now voids;
  - the source of the 0.39 bar is given;
  - "one read" means one committed read.
- **Kinder than the data, fixed:**
  - "lower bound" is now "full-fill yield";
  - the fee-fitted margin is noted as not blind;
  - 2026's full-fill yield (0.36, under the bar) is stated;
  - the interim is a stop for a quiet pair, not a dead edge;
  - π lowered from 0.25 to 0.20 and F151-F153 recomputed;
  - F152 now uses the table's rates.
- **Left as is:** the power timeline drops the last 4 days and keeps the tail-week gap (small).

## Inputs
The runner refuses to read if any of these changed (`check_hashes`). R553's two result files are the power's inputs;
R553 has run once, so they do not change.

| File | sha256 |
|---|---|
| `scripts/run_lst_fwd.py` | 59db040d625ca98fce45c4afc2c099040ddacb78dc062ad8f2379adec9edc36c |
| `scripts/run_lst_discount.py` | 533002e87632d888bb4b3ee8f30e107976f132ce643a80d6e7cdc147ae5afbb7 |
| `tests/test_run_lst_fwd.py` | ce8f0a49f5ae7574578a2a59b28fc9c5de2f195aba138ad25c48af2bbc60cf7d |
| `lab/prereg.py` | 3574d23d3218e86f32305e670c492091bc2d6aa65d2e8a72675be3971b66c508 |
| `experiments/lst_discount_v1/results/trips.csv` | 747066c4c1cddbbe22a73c91beab953a62755a99b4fb2fdd3d6efaaab211607a |
| `experiments/lst_discount_v1/results/fill_check.csv` | f05659ac7eff6fd630966020352855d58c35a17c986d470d1ed804c3cc94da0e |
