# PREREG: passive_hl_fwd (R882). R514's passive-entry saving, measured forward on the Hyperliquid legs R509 and R512 trade

Freeze with `lab.prereg.freeze()` before the first snapshot. Never edited afterwards; a change is a new lane.

- **Registry id:** R882
- **Gate:** 1 forward, a cost measurement. It trades nothing. It reads R509's and R512's ticket journals (`tickets.csv`
  and `decisions.csv` only, never their days, fills or PnL files) and Hyperliquid's public book and candles.
- **Owner (single writer):** Kiro (campaign unit HLPASSIVE, wave 7), then `.github/workflows/kiro-hl-passive.yml`.
  It writes only `experiments/passive_hl_fwd/journal/`.
- **Date registered (UTC):** 2026-12-23

**Methods:** M1183 (this measurement); M1184 (the hourly panel proposed below, not run). M555 is the Kraken twin
(R513, R514).

## Why
- **R513 (2026-11-20), on 91 days of Kraken history.** A resting order with a taker fallback saved +4.91 bp a
  leg-side at 6 h and +8.23 bp at 1 h on Kraken's thin perps, against an immediate taker order. R514
  (`experiments/passive_kraken_fwd`) measures it forward on the Kraken legs of R509 and R512.
- **Nothing measures the Hyperliquid legs.** CAPACITY put R510's Hyperliquid legs at 7.6 bp a leg-side (the $1,000
  walk plus the 4.5 bp taker fee), against 18 bp on Kraken. The campaign state estimates the lever at about
  +0.4 bp/day for the carry, which earns 0.6-2.5 bp/day over cash today.
- **Forward only.** Hyperliquid's history before its last ~5,000 candles is out of reach here (the S3 archive answers
  403, requester-pays), so there is no gate-0 history test.

## Rule (`scripts/forward_passive_hl.py`, reusing R514's frozen `scripts/forward_passive_kraken.py`)
- **Tickets.** Each new completed ticket of R509 (`experiments/xfund_eea_fwd/journal/tickets.csv`) or R512
  (`experiments/xfund_eea3_fwd/journal/tickets.csv`) with a Hyperliquid leg: enter, inherit or exit, not drop.
  - Completed means its (book, day, run) is in that lane's `decisions.csv` (R514's reader).
  - Only tickets whose run is at or after 2026-12-23 00:00 UTC; the earlier ones would all be `late`.
  - The ticket's price columns are not used.
- **Side.** Entering buys the long venue and sells the short one; exiting does the reverse (`lab.kraken.sides`).
- **Snapshot.** Hyperliquid's live `l2Book` (`lab.kraken.hl_book`, 20 levels a side) for the coin's Hyperliquid name
  (`hyperliquid` column of `experiments/xfund_eea_v1/symbols.csv` and `experiments/xfund_kaster_v1/symbols.csv`, for
  example `kNEIRO`). It records:
  - the best bid and ask, and the mid;
  - the side the Hyperliquid leg trades;
  - the $1,000 walk on that side, the average fill against the mid in bp (empty when 20 levels hold less);
  - the snapshot time.

  A snapshot more than 30 minutes after the ticket's run is marked `late`.
- **Evaluation**, at least 6 h 5 min after the snapshot, for H = 1 h and 6 h:
  - **The passive order** rests at the best bid (buy) or best ask (sell) from the snapshot.
  - **Filled** when a Hyperliquid 5-minute trade candle (`candleSnapshot`) with volume > 0, opening at or after the
    snapshot and closing by t + H, has its low strictly below a buy limit (its high strictly above a sell limit).
    Cost: side × (limit / mid − 1) + the 1.5 bp maker fee.
  - **Otherwise a taker order at t + H.** Cost: side × (P_{t+H} / mid − 1) + the walk + the 4.5 bp taker fee.
    - P_{t+H} is the open of the last 1-minute trade candle opening at or before t + H. Hyperliquid serves no
      mark-price candles; R514 uses Kraken's 1-minute mark.
    - Without a 1-minute candle: the close of the last 5-minute candle in the window. Without one: the mid.
      `px_src` records which.
  - **No walk** (20 levels under $1,000): the taker cost is 21 bp, R509's charge for a leg-side with no book record,
    as in R514.
  - **No 5-minute candle at all** in the window: nothing is written; the snapshot is retried at the next run.
  - **saving** = walk + 4.5 bp − passive cost, in bp per leg-side.
- **Fees.** Hyperliquid perps, base rate, tier 0 (14-day volume up to $5M): maker 0.015%, taker 0.045%. Checked on
  https://hyperliquid.gitbook.io/hyperliquid-docs/trading/fees at 2026-12-23T04:16:24Z and 04:24:29Z, sha256
  `b086a4121ace4303d020882fbc9052296ca2720ab235514b8999c4103cbe4f11` both times (`fees_page.json`). The owner starts
  at tier 0. No staking or referral discount is assumed.

## Timing
- The carry tick (`claude-carry-paper.yml`) makes the R509/R512 tickets at 01:17-01:20 UTC and commits them at
  01:20-01:28 UTC (its git log, 2026-12-06..23).
- GitHub starts this repository's scheduled runs 40-90 minutes late (`claude-clock.yml`). A cron at `47 0-7 * * *`
  alone would therefore snapshot almost every ticket `late`.
- So the recorder runs when a carry tick completes (`workflow_run`), with the cron `47 0-7 * * *` and a manual
  dispatch as catch-up paths. The evaluations need no timing.

## Decision (`--read`: R514's `read`, unchanged)
- **The series.** Each snapshot day's mean saving at H = 1 h, over snapshots that are not `late` (day = UTC date of
  the snapshot).
- **PASS** at 30 or more days if the mean is above 0 and its Newey-West t (lag 5, over consecutive snapshot days) is
  at least 2.0.
- **FAIL** at 30 or more days if the mean is at or below 0, or at 60 days without a PASS.
- **RUNNING** otherwise. H = 6 h is reported.
- **NO_DECISION.** If R509 and R512 both stop making tickets with a Hyperliquid leg before the rule decides, the lane
  closes NO_DECISION seven days after their last such ticket. That is a monitor's result, recorded like any other.
- **What a PASS earns.** Evidence that the carry books' Hyperliquid legs can be entered passively at a lower cost. The
  next carry lane (a new id) would charge passive-then-taker costs on them. No money.

## Power (before the freeze: `scripts/passive_hl_power.py`, seed 20261223, output `power.json`)
- **Ticket flow.** R509/R512 runs from 2026-11-21 to 2026-12-22 had Hyperliquid legs on 7 of 32 days (0.22 a day),
  with 3.9 legs a ticket day (1 to 9).
- **Calendar**, if every ticket day is on time:
  - 30 snapshot days: median 2027-05-07 (p10 2027-04-12, p90 2027-06-08);
  - 60 days: median 2027-09-22 (p10 2027-08-15, p90 2027-11-03);
  - P(30 days by R509's look 2 on 2027-05-18) = 0.69.
- **Dispersion proxy.** No Hyperliquid row was read. The proxy uses Kraken 1-hour trade candles of the same 39 coins,
  01:00 UTC hours of 2026-01-01..2026-09-30 (`data/deepbid_20261223/kraken_trade_1h`, pyarrow filter), and a 2 bp
  touch:
  - fill rate within 1 h 68%;
  - SD 87 bp per leg-side, 70 bp per daily mean;
  - SE of the 30-day mean 12.8 bp.
  - A 10 bp touch: fill rate 64%, 75 bp per daily mean; the power below moves by 2 points or less.
  - Kraken's wider trade-print bounce likely inflates the SD, and biases the proxy's own mean (−27 to −29 bp),
    which is not used.
- **P(PASS) at 30 days, by true mean saving δ:**

  | δ (bp per leg-side) | −4 | 0 | 1 | 2 | 3 | 4 |
  |---|---|---|---|---|---|---|
  | 30 days | 9.1% | 15.9% | 17.7% | 19.6% | 21.4% | 23.2% |
  | 60 days | 5.2% | 11.3% | 14.0% | 15.0% | 19.4% | 20.7% |

  - The minimum detectable effect at 80% power is 34 bp at 30 days and 28 bp at 60.
  - With a true +2 bp, the rule FAILs at 30 days 36% of the time.
- **What this means.**
  - The rule cannot tell a 1-4 bp saving from none.
  - Its false-PASS rate is about 16%, not the nominal 2.3%. The daily means are skewed: fills add a small constant,
    misses subtract the drift. A lag-5 Newey-West t over 30 skewed days overstates significance.
  - The MDE is out of reach by construction. A filled leg saves at most the walk + the half-spread + 3.0 bp. A missed
    leg saves at most about the half-spread. On Hyperliquid that is about 6-8 bp.
  - So **this lane is a monitor**: its PASS or FAIL does not establish a 1-4 bp saving either way. What it records is
    the evidence: fill rates at the touch, spreads, walks and miss drifts on the carry's own Hyperliquid legs, live.
- **Martingale benchmark** (a bound, for the read). If prices were a martingale and the touch the only friction, a
  filled leg would on average end at its limit. The misses would then cost P(fill) × half-spread in expectation, and
  E[saving] = P(fill) × (walk + taker − maker) = 0.68 × (3.1 + 3.0) = 4.1 bp. Adverse selection only lowers it.
- **A design that could decide (M1184, not this lane).** Every coin of the 39, both sides, every hour, on daily means
  (proxy `panel_hourly`): SD 7.1 bp per day, MDE 4.0 bp at 30 days and 2.5 bp at 90, P(PASS | δ = 0) 7.8%. It needs
  an hourly touch recorder. Once a day at 01:00 UTC (`panel`): MDE 15 bp at 30 days.

## Expectations
- R513 at H = 1 h: +8.2 bp a leg-side on Kraken's thin coins, where a taker order cost 19-21 bp. Hyperliquid's taker
  cost is 7.6 bp, so the room is smaller: at most the 4.1 bp benchmark.
- **Forecasts**, written before the first snapshot:
  - F414 (R882-30d): the lane reaches 30 on-time snapshot days by 2027-06-30. p = 0.50.
  - F415 (R882-pass): the H = 1 h verdict is PASS. p = 0.15.
  - F416 (R882-mean): the mean saving at H = 1 h over on-time snapshots is above 0 at the decision. p = 0.35.
  - F417 (R882-fill): the H = 1 h fill rate over on-time snapshots is at least 60% at the decision. p = 0.65.
  - F418 (R882-late): at most 20% of the snapshots of the first 10 ticket days are `late`. p = 0.60.
  - F419 (R882-h6): the mean saving at H = 6 h is below the one at H = 1 h at the decision. p = 0.70.

## Not checked before the freeze
- **No live Hyperliquid call was made.** The `l2Book` and `candleSnapshot` parsers are tested on mocked responses in
  Hyperliquid's documented format. The recorder's first scheduled run is the live test.
- **Whether `workflow_run` fires** after the clock-dispatched carry ticks. If the first ticket days come out `late`,
  the fix is a dispatch from the carry tick or the clock, outside this lane's files.
- **Hyperliquid keeps about 5,000 candles per interval.** The 1-minute ones last about 3.5 days, the 5-minute ones
  about 17 days. Evaluations normally run within a day.
- **Our own order is not in the market.** Its queue position is not modelled. The conservative fill (a print through
  the level) avoids queue assumptions.
- **The proxy is Kraken's tape**, not Hyperliquid's.

## Trials
- **This round:** 1.
- **Program trials** before it: 9,786,737; after it: 9,786,738.

## Code and inputs
| File | sha256 |
|---|---|
| `scripts/forward_passive_hl.py` | e28e3eb5e51f5ffe42ac6031adcda034db52445758b60b590b0d0fe622c3a63b |
| `tests/test_forward_passive_hl.py` | 4b95ada53529ed4f5fc1c41621068245c4795e49367133662fba8595f056d112 |
| `scripts/forward_passive_kraken.py` | d19ad1058cee04ae5982575c3c4bfb13a247cd22cd803bfceaba8dbab5eb3c5a |
| `lab/kraken.py` | 92ecfe0cfa2dae1f3ceef23f177fa84ad19f283d07036b2c1383566e022d0707 |
| `lab/stats.py` | bc323ae56d57077dcace41ea9e0af02dfc03c0d954cf7eb736979350a537ca34 |
| `scripts/passive_hl_power.py` | 4a7d483ee1fbc3dc95b2f6ac0c7041f415c6f7b3af09bf41cbc6f5cc779eba21 |
| `experiments/passive_hl_fwd/power.json` | 0985f0300f81bdde4a4429c940a6bc4197a10f675fe58bfda5c9b13a815cc171 |
| `experiments/passive_hl_fwd/fees_page.json` | 18593e3621d677b4072bcfcac78cb37d42dc2932b65f597c901dd54f913e4a46 |
| `experiments/xfund_eea_v1/symbols.csv` | cf942d8f7e9235e5af3956b627d3edf06633f29f57c184a02670510b751975c0 |
| `experiments/xfund_kaster_v1/symbols.csv` | c0d111aff76f6591f1e20af728a64347bb8e0e0adf75e3abce15ac198c6f10c7 |
