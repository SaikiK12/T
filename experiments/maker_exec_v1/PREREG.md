# PREREG: maker_exec_v1 (R545). Does R513's resting-order saving on Kraken's thin perps survive once fills come only from executions after the order?

- **Registry id:** R545
- **Family:** carry (execution of the carry books). One decided test: **1 trial.**
- **Origin:** R544 (`experiments/maker_seconds_v1/FINDINGS.md`, INCOMPLETE), and open question MK3
  (`docs/reviews/open_questions.md`).
  - **The finding.** A Kraken trade candle opens at the previous non-empty candle's close: 477,848 of 477,848
    consecutive pairs of five-minute candles on R513's 68 thin coins.
  - **The consequence.** R513's fill rule (`scripts/run_passive_kraken.py`) credits a fill when a candle starting at
    or after the order goes strictly through the limit. The first such candle's high or low can therefore be a trade
    from before the order.
  - **On R544's 259 targets:** 136 had no execution through the limit in the first five minutes. The candle-only flag below marked
    181, and 164 of them (91%) were false.
- **What the lab knows** (numbers quoted):
  - R513 PASS, +4.91 bp a leg-side at H 6 h (t 3.03), +8.23 at H 1 h (`experiments/passive_kraken_v1/FINDINGS.md`);
  - R543 FRAGILE (`experiments/maker_latency_v1/FINDINGS.md`, with its correction);
  - R544's bound, with the flagged fills as misses: −8.29 bp at H 6 h, lat 0, and −0.68 at H 1 h.
- **Seen data:** R513's candles and levels are seen; the executions of the flagged candles are new, except the 254
  windows R544 read (182 of the 1,921 below start in one of them).

## Rule (`scripts/run_maker_exec.py`, tests `tests/test_maker_exec.py`, 11 OK before the freeze)
- **Orders.** R513's thin coins, window and decision time (00:00 UTC; limit = the hourly mark × (1 ∓ hs), k 1). The
  horizons are H 1 and 6 h, and the latencies 0 and 5 min (R543's cells). The candle levels must reproduce R513 and
  R543 to two decimals (8.23 / 2.80 / 4.91 / 0.30), or the run stops.
- **Which fills are doubtful.** A fill is **open-only** when:
  - its only through candle is the first non-empty candle at or after the order's arrival;
  - that candle's extreme on the limit's side equals its open;
  - and its close is not through.

  Every other fill rests on a trade after arrival:
  - a later candle's open is the previous candle's close, itself after arrival;
  - in the first candle, a low below the open (buy) or a high above it (sell) is a trade, and so is the close.

  The flagged fills: 1,207 / 1,104 / 806 / 822 in the four cells, in **1,921 windows**.
- **Data, fetched after the freeze.** Kraken's public executions of each flagged fill's first candle, [start,
  start + 5 min), go under `data/kraken_mk3/` with a sha256 receipt per window (a failed answer is not cached and is
  retried; a window never fetched counts as bad). The receipt file's hash is committed before the run.
  - The pager is R544's (`scripts/run_maker_seconds.py`). A window is also bad when it is capped, or when it holds no
    execution although its candle has volume.
  - A page that brings only uids already seen ends the window as complete. That is not checked further; R544's 254
    windows each fit one page.
  - On R544's 254 windows, the candle's low and high equal the minimum and maximum of its open and the executions in
    254 of 254, so the executions hold every traded price the candle shows. Liquidations or block trades that neither
    source reports would not show.
- **Correction.** A flagged fill stands only if an execution strictly through the limit happened at or after arrival
  inside that candle. Otherwise it is a miss at R513's miss cost (the drift to t0 + H plus the taker cost). **A
  flagged fill in a bad window is also read as a miss** (against the saving), and the INCOMPLETE rule below limits
  how many there can be. All other orders keep R513's value. Arrival times sit on 5-minute boundaries (asserted).

## Decision (frozen)
On the corrected decided cell (H 6 h, lat 0, k 1, thin coins), R513's own test: the daily mean saving and its
Newey-West t (lag 5).

| Verdict | Condition |
|---|---|
| **CONFIRMED** | mean > 0 and NW t ≥ 2.0 (R513's PASS rule) |
| **WEAK** | mean > 0 and NW t < 2.0 |
| **ARTIFACT** | mean ≤ 0 |
| **INCOMPLETE** | more than 5% of the decided cell's flagged fills sit in bad windows (the share over all cells is reported) |
| **UNREADABLE** | fewer than 30 days |

**Reported, not decided:**
- the other three cells, H 1 h at lat 0 first (R514's decided horizon);
- R543's paired drop, recomputed;
- by side;
- the flag counts and the share confirmed false;
- a sensitivity in which a false fill whose last trade ended less than 5 minutes before arrival (by the previous
  non-empty candle's end) is read as an immediate taker order (saving 0), not a miss.

**What each allows** (no money in any case; N2, real fills, stays the owner's act):
- **ARTIFACT:**
  - R513's PASS is superseded in `label_caveats.md`, and the maker route on Kraken's thin legs is not shown;
  - R514's forward read cannot be used without R546 (its re-evaluation on executions);
  - MK3 is answered no.
- **WEAK:** the saving is not distinguishable from zero on executions; the same consequences, worded as "not shown".
- **CONFIRMED:** R513's saving survives on executions at H 6 h; R514 is still read beside R546.
- **INCOMPLETE / UNREADABLE:** nothing changes; R513 stays in doubt.
- **Break-even of the decision** (from R544's bound, `experiments/maker_seconds_v1/FINDINGS.md`): the correction
  moves the decided mean by 13.20 bp × q, where 13.20 = 4.91 − (−8.29) and q is the share of flags found false.
  - ARTIFACT needs q ≥ 0.37.
  - CONFIRMED needs about q ≤ 0.08, at an assumed corrected SE of 1.2 × R513's 1.62 bp.

## Forecast (written before the fetch)
- **No family base rate fits a cost re-measurement.** The prior comes from the calibration: the flag's precision q
  (the share of flags that are false) was 0.91 on R544's 259.
  - Those 259 are a selected set: filled in the first candle, never again within 6 h, and with a trade in the first
    five minutes.
  - So I take q ~ U(0.6, 0.98) with weight 0.8 and U(0.1, 0.6) with weight 0.2. The weight is my judgment.
- **Model** (assumed throughout).
  - The corrected H 6 h mean is 4.91 − 13.20 q, plus noise of half R513's SE (an allowance for the correction's own
    error).
  - The corrected series' SE is 1.2 × R513's (more misses, more variance).
  - 200,000 draws, seed 545.
- **Forecasts:**
  - **P(ARTIFACT) = 0.87**, P(WEAK) = 0.10, P(CONFIRMED) = 0.01, P(INCOMPLETE) = 0.02 (R544 had no bad window of
    254);
  - median corrected H 6 h level −4.9 bp;
  - at H 1 h (reported): P(mean ≤ 0) = 0.12, median +1.6 bp.
- **How much rests on the weight** (the critic's runs, `docs/reviews/room_20261203/critic_r545_prereg.md`, row 6):
  - P(mean ≤ 0) is 0.89 at weight 0.8, 0.73 at 0.5 and 0.46 at 0;
  - at q fixed at the measured 0.91 it is 1.00.
- The lifting evidence above any base rate is the 91% calibration on the 259. The selection (those orders never
  filled again) should, if anything, lower the false share on the full set, hence the low component.

## Pre-mortem ("it misled because…")
1. **Executions miss trades** (liquidations or block trades reported elsewhere). This was checked on 254 windows,
   where the candle equals its open plus the executions. A flagged window with no executions at all is bad and is
   counted.
2. **The book at the decision is unseen.** A false fill may have been a marketable order, not a miss: if the book
   was still past the limit at arrival, a real order would execute at once as a taker. The stale sensitivity bounds
   this for fills whose last trade is recent.
3. **R513's miss cost** (each order's drift to H plus the snapshot taker walk) sets the size of every correction. A
   bias in it moves the corrected level in proportion.
4. **One quarter, seen candles** (2026-08-17 to 11-15).
5. **The argument that other fills are real** rests on the open convention, measured on every candle. It fails if
   a candle's close is not the last trade.
   - The close equals the last execution in 243 of R544's 254 windows. The other 11 differ by one tick, perhaps from
     the order of executions in the same millisecond (a hypothesis, not checked).
   - The critic counts 65 of the 10,544 decided-cell fills whose first candle is through only by its close. They are
     not checked here.
6. **Shared windows.** 182 of the 1,921 windows lie inside R544's windows, which also gave the calibration.

## Critic rows applied before the freeze (`docs/reviews/room_20261203/critic_r545_prereg.md`)
1-2 (hashes and forecast rows at the freeze), 3 (P(INCOMPLETE)), 4 (empty windows bad), 5 (bad windows read as misses;
INCOMPLETE on the decided cell), 6-8 (weight, noise and 13.20 labelled and sourced), 9 and 12 (pre-mortem 5),
10 (pager note), 11 (shared windows); the notes: an alignment assert, sell-side and bad-window tests, "not shown",
a break-even line. A fetch failure is no longer cached (the R546 critic's row 2, which applies here too).

## Trials
1. Program trials 9,785,836 before, 9,785,837 after.

## Inputs (sha256)
```inputs
10e6055a6b77c3410dcfeaa26c957c576e4b38dfc89fd08ef246a16f0847f5a0 scripts/run_maker_exec.py
eae78261a83bb30a21d9c477e909506190122c1fd64647d4c73caf63e8bcdefb tests/test_maker_exec.py
8c3de807e489cd262777b3fb8dfd78f5188ea20ae36e96cbbabfce0b404741a7 scripts/run_maker_seconds.py
c172b1716b8a5adc0d682a543f9b5c220cc98ad0d27a08fd7b7ea4dee10d29be scripts/pilot_kraken_orders.py
e39bb7725393a927757119dac488d0c9d420f245205a0aac4f407fc140733920 scripts/run_maker_latency.py
b86298ff0b2fc4623113f341d6dd6c10ea3236b853a2a4bc69a8c341a595f0b3 scripts/run_passive_kraken.py
fcdddc6c850dcf4d40060a5195c0fefee0f03c9ad3e89e89d535aa06fbb10a91 experiments/maker_latency_v1/receipts.sha256
c0d111aff76f6591f1e20af728a64347bb8e0e0adf75e3abce15ac198c6f10c7 experiments/xfund_kaster_v1/symbols.csv
720e0c1597a6369848a80a771719cf534caecd5a77bb4d15d4a9a701990e9ec1 experiments/xfund_eea_v1/diagnostics/books_20261118.json
705b73f6dd5c7eae19ac7cd8a17303a37b488a2abbe922dd9c3307141f456292 experiments/xfund_kaster_v1/diagnostics/books_20261119.json
e01953b14bb204a73fed2eaaa08a58a33a2d0b711d7200c64b5876fd898da8ae experiments/xfund_eea_v1/diagnostics/kraken_volume.csv
c904750bb1b09a7c38309f6481a8eb294a42f0c4ccb0717c399974a5a57f60a1 experiments/xfund_kaster_v1/diagnostics/volume.csv
3eb47ec2ae78a6531a71f4f564ceac71987d1616097c50cdd8d2913009bd5dba scripts/run_clockflow.py
3574d23d3218e86f32305e670c492091bc2d6aa65d2e8a72675be3971b66c508 lab/prereg.py
bc323ae56d57077dcace41ea9e0af02dfc03c0d954cf7eb736979350a537ca34 lab/stats.py
```
