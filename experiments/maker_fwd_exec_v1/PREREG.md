# PREREG: maker_fwd_exec_v1 (R546). R514's forward maker saving, re-evaluated on Kraken's executions instead of 5-minute candles

- **Registry id:** R546
- **Family:** carry (execution of the carry books). Forward, read once at R514's read: **1 trial.**
- **Why, and why now.**
  - **The flaw.** R514 (`experiments/passive_kraken_fwd/PREREG.md`, sealed, RUNNING) fills a resting order when a
    5-minute trade candle starting at or after the snapshot, and closing by snap + H, goes strictly through it
    (`scripts/forward_passive_kraken.py:159-160`).
  - **Why it is a flaw.** R544 found that a Kraken candle opens at the previous non-empty candle's close (477,848 of
    477,848 consecutive candle pairs). The first counted candle can therefore show a trade from before the snapshot,
    and a fill can be credited that never happened. `tests/test_maker_fwd_exec.py` builds that case on R514's own
    function.
  - **Its size on R513's history.** On R513 the same kind of fill moves the decided cell from +4.91 to as low as
    −8.29 bp (`experiments/maker_seconds_v1/FINDINGS.md`). R545 measures it on executions.
  - **Frozen now, before R514's read.** R514's journal has not been opened by me or by the room. This lane runs only
    at that read, on the same snapshots.
- **When it runs.** At R514's read, with `--asof` = the read day (00:00 UTC). Only snapshots whose 6 h horizon ended
  before it are used.
  - **The code refuses to run, and writes nothing,** if fewer than 30 distinct UTC days hold an on-time snapshot
    before `--asof`, or if `--asof` is in the future. So it cannot be spent early.
  - It reads only the snapshot dates for that check.

## Rule (`scripts/run_maker_fwd_exec.py`, tests `tests/test_maker_fwd_exec.py`, 6 OK before the freeze, one of them the whole run on a synthetic journal)
- **Same as R514:**
  - the snapshots (R514's `journal/snapshots.csv`);
  - the limit (best bid for a buy, best ask for a sell), the mid, and the $1,000 walk (21 − 5 bp when missing, as
    R514);
  - the fees (maker 2 bp, taker 5 bp);
  - the miss cost: the last 1-minute mark at or before t + H, plus the walk and the taker fee;
  - the decision rule. The room's critic checked `evaluate_exec` and `decide` line by line against R514's
    `evaluate_one` and `read`.
- **Different: the fill.** The order fills when a Kraken execution strictly through its limit happens in (snap,
  snap + H]. A trade at the limit does not fill it: the order joins the back of the queue at the best quote, as in
  R514.
- **Data, fetched at the read.**
  - **Executions** come from the public history (`/api/history/v3/market/{symbol}/executions`), with R544's pager,
    at most 200 pages a window.
  - **1-minute marks** come from the charts API, as in R514. The API serves past windows: 362 marks for a 6 h window
    on 2026-10-01, checked 2026-12-03.
  - Both are saved under `data/kraken_mk4/` with a receipt per snapshot. A failed fetch is retried three times and
    never cached.
  - `started.json` records the receipt file's hash after the fetch and before any evaluation.
- **A snapshot is bad** when its fetch failed, its window is capped, or the marks do not reach within 5 minutes of
  t + H. Bad snapshots are left out of the series and counted, by coin and by reason.

## Decision (frozen; R514's own rule, at H 1 h, snapshots not `late`)
| Verdict | Condition |
|---|---|
| **PASS** | 30 or more snapshot days, daily mean saving > 0 and NW t (lag 5) ≥ 2.0 |
| **FAIL** | 30 or more days and the mean ≤ 0, or 60 days without a PASS |
| **RUNNING** | otherwise |
| **INCOMPLETE** | more than 5% of snapshots bad |

**Reported, not decided:**
- H 6 h;
- a front-of-queue sensitivity in which a print at the limit also fills (at H 1 h);
- agreement with R514's candle evaluations, merged on lane, run, action, coin, symbol, side, snap_ms and h (unique
  on both sides, or the run stops):
  - the snapshots in both sets, and in only one (R514's evaluations are cut at its own sitting, this lane's at
    `--asof`);
  - fill rates, candle fills not confirmed by executions, and execution fills the candles missed;
  - the mean saving each way.

**What each combination allows** (no money in any case; N2 stays the owner's act):

| R514 | R546 | Allowed |
|---|---|---|
| PASS | PASS | A future carry lane (a new id) may charge passive-then-taker costs on the Kraken legs, at R546's saving, not R514's |
| PASS | FAIL, RUNNING or INCOMPLETE | Nothing. R514's PASS goes into `label_caveats.md` as the candle artifact |
| FAIL or RUNNING | PASS | Nothing at once. R546's saving is reported; a new forward lane would be needed to use it |
| FAIL or RUNNING | FAIL or RUNNING | Nothing. The maker route on Kraken stays unused |

## Forecast (written now, before any reading of R514)
- **Base rate.** The carry family passes 55% of its decided tests (`scripts/base_rates.py`, 2026-12-03). That rate
  is for carry levels, not for an execution cost, so it is not used directly.
- **Evidence.** On R513's history, with the flagged fills read as misses, H 1 h goes from +8.23 to −0.68 bp, and 91%
  of the flags checked on R544's 259 were false. R514 rests at the live best quote, not at mark × (1 ∓ hs), and
  liquid coins are in its mix, where the last trade is recent and the artifact smaller.
- **Forecasts (assumed):** P(R546 PASS) = 0.30; P(R514 PASS and R546 not) = 0.25.
  - Both are written to `registry/forecasts.csv` at the freeze.
  - R545's result will update them in a new forecast row before the read.

## Pre-mortem ("it misled because…")
1. **Executions miss trades.** On R544's 254 windows, the candles equal their open plus the executions. Liquidations
   or block trades that neither source reports would not show; they would make both lanes miss the same fills.
2. **The queue.** A real order at the best quote joins the back of its level. Only a print through the level surely
   fills it, which is what both lanes count. This biases both toward misses; the front-of-queue sensitivity shows
   how much.
3. **The best quote at the snapshot is a moment's quote.** A quote that moves away in the first second is not
   modelled.
4. **Snapshots taken late** are excluded, as R514 does. A different read day changes the sample; it is recorded in
   `started.json`.
5. **Bad snapshots are not random.** A capped window is likely a liquid coin. They are reported by coin.
6. **1-minute marks** carry the open convention too. The miss cost uses a mark at or before t + H, as R514 does, so
   both lanes share it.

## Critic rows applied before the freeze (`docs/reviews/room_20261203/critic_r546_prereg.md`)
1 (hashes), 2 (no cached failures), 3 (marks must cover t + H; the API serves past marks), 4 (the early-run guard),
5 (both sets reported), 6 (a unique merge key, checked), 7 (narrow exceptions), 8 (the queue assumption and the
at-limit sensitivity), 9 (INCOMPLETE and RUNNING in the table; bad snapshots by coin and reason), 12 and 15 (a
whole-run test on a synthetic journal), 13 (the base rate; forecast rows at the freeze), 14 (the caveat kept),
17 (the four combinations). Rows 10, 11 and 16 found no problem.

## Trials
1. Program trials 9,785,837 before (after R545), 9,785,838 after.

## Inputs (sha256)
```inputs
0337461b6fffd2e73b00ce7f7962ee03cb78e0c082407391c46ac9e23cbbfcce scripts/run_maker_fwd_exec.py
d513cb9756c9f4634d33a5110789aa10601d1143bc92301cbaa1edb8c2f1baec tests/test_maker_fwd_exec.py
d19ad1058cee04ae5982575c3c4bfb13a247cd22cd803bfceaba8dbab5eb3c5a scripts/forward_passive_kraken.py
8c3de807e489cd262777b3fb8dfd78f5188ea20ae36e96cbbabfce0b404741a7 scripts/run_maker_seconds.py
c172b1716b8a5adc0d682a543f9b5c220cc98ad0d27a08fd7b7ea4dee10d29be scripts/pilot_kraken_orders.py
b86298ff0b2fc4623113f341d6dd6c10ea3236b853a2a4bc69a8c341a595f0b3 scripts/run_passive_kraken.py
e39bb7725393a927757119dac488d0c9d420f245205a0aac4f407fc140733920 scripts/run_maker_latency.py
92ecfe0cfa2dae1f3ceef23f177fa84ad19f283d07036b2c1383566e022d0707 lab/kraken.py
3eb47ec2ae78a6531a71f4f564ceac71987d1616097c50cdd8d2913009bd5dba scripts/run_clockflow.py
3574d23d3218e86f32305e670c492091bc2d6aa65d2e8a72675be3971b66c508 lab/prereg.py
bc323ae56d57077dcace41ea9e0af02dfc03c0d954cf7eb736979350a537ca34 lab/stats.py
```
