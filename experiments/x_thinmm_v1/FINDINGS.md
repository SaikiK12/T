# x_thinmm_v1 FINDINGS: passive quotes on Kraken's thin perps, hedged on a deep venue (R865 FAIL)

PREREG `b83e6cf2` frozen in 53e296be7 after the power step, before any fill or P&L statistic. One frozen read
(`results/.read_started`, 2026-12-23T13:46Z). Rows: Kraken executions and Binance klines before 2026-10-01 only (every
request ended before the cut, R569); no Kraken book read (R514). Unit THINMM, wave 11.

## Verdict: FAIL
At every k, a minute-level maker on Kraken's thin perps, hedged on a deep venue, loses money per fill at 1x costs, and
by more than on liquid coins. The dislocation that pays the carry is not harvestable per fill at a one-minute quote
refresh. About half of the fills at k = 10 bp come in minutes where the world price ran through the stale quote. The
rest wait for a closing print while Kraken stays dislocated, and the forced unwind gives the dislocation back.

## T1 (decisive): thin coins, mean net bp per fill (notional-weighted), day-clustered t
Source: `results/summary.json` (`T1_thin`). 403 of 444 thin coin-days used (41 had fewer than 5 prints).

| k | fills | notional | days | 1x | 2x | 3x | Binance hedge 1x | entry vs world | markout 1 / 5 / 30 min |
|---|---|---|---|---|---|---|---|---|---|
| 10 bp | 9,639 | $2.44M | 209 | -33.2 (t -32.1) | -49.7 (t -44.1) | -66.1 | -34.0 | -11.2 | -11.4 / -10.1 / -13.0 |
| 20 bp | 7,143 | $1.90M | 207 | -30.2 (t -21.4) | -47.5 (t -31.7) | -64.8 | -31.0 | -4.8 | -4.8 / -3.8 / -5.7 |
| 40 bp | 3,164 | $0.94M | 194 | -24.9 (t -14.4) | -43.4 (t -23.6) | -61.9 | -25.7 | +3.9 | +3.2 / +5.1 / +7.8 |

- Holm one-sided p = 1.0 at all three k; no k passes. Each k has fills on far more than 20 days, so none is
  underpowered. Every k has a 1x mean < 0 with t <= -2, so the frozen verdict rule gives FAIL.
- The power step's MDE was 3.6 to 14.4 bp per fill. The point estimates sit 25 to 66 bp below zero.
- Inventory: 14% to 22% of the filled notional nets against an opposite fill. 56% to 72% is force-unwound after
  60 minutes, and 2% to 3% of those unwinds are stale (no closing-side print before coverage ended). 36% to 40% of
  the fills are bids.

## T2 (label): per capital-day against CARRY_KHL on the same coin-days
Source: `results/summary.json` (`T2`). 354 thin coin-days have Kraken and Hyperliquid funding.

- The carry earns +5.40 bp per capital-day, gross of its costs (signed by the prior 7 days' gap, two legs).
- The maker book at 1x costs earns -105.3, -75.5 and -30.7 bp per capital-day at k = 10, 20 and 40 bp (capital 2q).
- Maker minus carry: -110.7 (t -16.5), -80.9 (t -13.5) and -36.1 (t -9.4).
- The two forms of the premium are not equivalent at this quoting speed. The carry collects the persistent gap; the
  per-fill book pays to enter and to leave it.

## T3 (label): thin minus liquid, 2x costs
Source: `results/summary.json` (`T3`, `liquid`).

- Thin minus liquid: -12.3 bp (t -8.95) at k = 10, -9.6 (t -5.03) at k = 20, -10.5 (t -4.01) at k = 40.
- The liquid control (147 of 185 coin-days; capped CAPACITY days use their complete part) also loses:
  - k = 10: 1x -21.6, 2x -37.4 (4,119 fills);
  - k = 20: 1x -20.3, 2x -37.9 (2,215 fills);
  - k = 40: 1x -13.8, 2x -32.9 (501 fills).
- Thin books are worse, not better, for a passive quoter.

## Capacity and inventory risk (thin; `results/summary.json` `capacity`, `results/coin_day.csv`)

| k | fills a coin-day | notional a coin-day | coin-days with a fill | net USD a coin-day 1x / 2x | 5th pct fill 1x | worst fill 1x |
|---|---|---|---|---|---|---|
| 10 bp | 23.9 | $6,043 | 99% | -20.1 / -30.0 | -94 bp | -1,763 bp |
| 20 bp | 17.7 | $4,717 | 98% | -14.2 / -22.4 | -95 bp | -1,751 bp |
| 40 bp | 7.9 | $2,322 | 89% | -5.8 / -10.1 | -107 bp | -1,092 bp |

- Kraken printed $46,032 a thin coin-day on average. Fills are capped by the size printed beyond the quote, so the
  sizes above are an upper bound for one $1,000 quoter.
- A forced unwind waits a median 23 to 25 minutes past its deadline for a closing-side taker print on thin coins
  (3.4 minutes on liquid coins). That is the inventory risk the hedge does not remove: the Kraken leg's basis to the
  world.
- Cash is 1.13 bp a day and the stake bar 1.52 bp a day. Every cell here is below zero.

## Where the loss comes from (post hoc, `scripts/x_thinmm_posthoc.py` -> `results/posthoc.json`; does not change the verdict)
Fills are bucketed by the world's move over the quote minute, signed for our side (thin coins, 1x).

| k | world with us | against, less than k | against, more than k (run over) |
|---|---|---|---|
| 10 bp | 24% of fills, -2.4 bp (t -1.58) | 27%, -19.1 | 49%, -48.5 (entry -28.0) |
| 20 bp | 22%, +5.0 (t 2.63) | 41%, -17.5 | 37%, -52.6 |
| 40 bp | 18%, +20.9 (t 6.55) | 53%, -11.2 | 29%, -60.8 |

- These buckets condition on the hedge price, so they describe the loss and are not a strategy. They say that a quote
  re-priced within the minute would avoid part of the run-over bucket, which is the latency game R700-R702 and R701
  measured as below cost.
- Fills that net fully lose 20.9 / 15.7 / 12.8 bp at 1x. Force-unwound fills lose 39.8 / 36.3 / 28.3 bp, with a mean
  unwind basis of -9.6 / -12.5 / -13.9 bp: Kraken is still dislocated an hour later, in the direction that hurts.

## Checks
- Kraken tape against Kraken charts v1 1m trade candles (8 new thin coin-days, `check_second_source.json`): the
  minute volume ratio is 1.0000 on all 8. The minute close equals the tape's last print in 82% to 98% of minutes; the
  rest are same-millisecond ordering ties, median absolute difference 0.0 bp.
- World mid against Kraken's own index (charts v1 spot 1h, `data/index_gap_20261223`, `posthoc.json`):
  - thin: median -14.3 bp over 10,656 hours (|gap| p95 31.9 bp, above 100 bp in 0.24% of hours);
  - liquid: median -8.3 bp over 4,440 hours.
  - This is the perp-below-spot basis INDEXGAP reported (Binance perp in USD against a spot index). It is not a unit
    error; the identity guard dropped no coin-day.
- Fees, read live 2026-12-23: the Kraken Futures fee-schedule API (`data/thinmm_20261223/fees/feeschedules.json`,
  sha256 fb027e00...68a80) gives a first tier of maker 0.02% and taker 0.05% on the linear (PF_) schedules. The
  "Consumer" schedules (0.25%/0.25%, the plain app per OWNERCHECKS) would make every cell worse.
- Fast suite on 904dcdd52 (`python -m lab check --suite fast`): 5,282 tests ran, with 1 failure and 2 errors, all
  outside this diff.
  - The failure is `tests/test_rule_check.py:49`, which expects 149 headline t rows. `registry/headline_t.csv`
    already has 151 at BASE 4d8596214, and this lane does not touch it.
  - The errors are the two openssl baselines (`test_m090_capture`, `test_record_m090_content`).
  - Six pytest-style modules were skipped (no pytest). `lab integrity` shows 1 error, the baseline `parting_v1`
    SIDECAR_INVALID.
- KATs: `tests/test_thinmm.py`, 9 tests. They hand-compute a netted bid and ask with a forced short unwind, the
  strict and taker-side fill rule, the no-cross void and its 10-minute window, the size and inventory caps, entry and
  markouts, CR1 clustered mean and difference, Holm, cost scaling, and a smoke run of the runner.

## Not checked, and limits
- No historical Kraken books, so queue position and quote depth are unknown.
  - Requiring a print strictly beyond the quote is conservative on fill counts and sizes.
  - The no-cross filter only sees prints. On a thin coin, a bid at W(1 - k) may sit above an unseen Kraken ask, and a
    real post-only order would then be rejected. Some fills here would not have existed. Their sign is unknown, but
    the run-over bucket is not of this kind (it is the world moving).
- The hedge is priced at Binance's 1m open while the owner's venue is Hyperliquid. The half-spread proxy (3 bp, from
  R510) and the fee (0.045%) are Hyperliquid's; Binance's own fee is shown as a reference.
- A second read would need `--reason`; there was none. The PREREG lists the sha256 of the CRLF working copies of
  `sample.csv` (0f6caf5d...) and `universe.csv` (731e7652...). Git stores them LF-normalised: blob contents hash to
  bb766904... and d525ef0f... The rows are identical. Lesson: write lane CSVs with `lineterminator="\n"` before
  hashing.
- Liquid coin-days that CAPACITY capped cover the first hours after 00:00 UTC only (median 6.3 h), so the control
  over-weights the Asian session.

## Owner sentence
Quoting passively on Kraken's small perps and hedging elsewhere loses 25 to 33 bp per fill even at normal fees. At a
re-pricing every minute, the quotes get run over whenever the world price moves. This cannot be done without a bot,
and even a bot re-pricing every minute loses here.

## Registry
- R865 FAIL, 9 trials (T1: 3 k; T2 and T3: labels, 3 each).
- F484-F486 resolved 0/0/0 by F487-F489.
- M1227 (T1), M1228 (T2) and M1229 (T3 and markouts) are TESTED.
