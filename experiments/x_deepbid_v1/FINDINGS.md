# FINDINGS: x_deepbid_v1 (R880), deep resting bids on Kraken PF_ coins on crash days

**Verdict: NULL** (gate 0, seen data to 2026-09-30, PREREG sha256 `76a9d2c1`, frozen in 49f3158ac before any outcome).
The primary (bid 15% below the 00:00 UTC mark, 4 h exit, 1x) earns +1.88 bp/day on the capital it reserves at 2x
costs, t 0.99 against the owner's after-tax Livret A hurdle (0.679 bp/day), so it does not pass. Its daily PnL is
negatively skewed (skew -15.5): the worst day is 2025-10-10 at -13.9% of reserved capital. The positive-skew story
(small daily cost, rare big crash gains) does not hold on Kraken: crash days carry 29% of the gross PnL, ordinary
dips the rest. No reserved sample was read. Trials: 36 (32 unhedged + 4 hedged).

Run (verifies the PREREG first): `$PY scripts/deepbid_run.py run` (about 1 minute), then the tape fetches
(`scripts/deepbid_fetch.py m1|tape|aggtrades --plan ...`, plans in `results/`), `$PY scripts/deepbid_run.py tape`
and `$PY scripts/deepbid_run.py report`. Outputs in `results/`: `summary.json`, `variants.csv` (96 rows: 32 variants x
1x/2x/3x), `windows.csv`, `per_window.csv`, `per_year.csv`, `daily_2x.csv.gz`, `fills_1h.csv.gz`, `tape_plan.csv`,
`exec_plan.csv`, `hedge_plan.csv`, `tape_fills.csv`, `hedge_fills.csv`, `tape_summary.json`, `report.json`.

## Venue rules (live 2026-12-23 01:59-02:27Z; `data/deepbid_20261223/rules/rules.json`, URL, time and sha256 per page)
- Kraken Futures: the limit price must be within 20% of the mark; a spread-crossing limit outside the 20% collar is
  rejected (order-types page, sha256 dc8638f7). Error `PRICE_COLLAR`: a taker order would fill 20% away from the mark
  (errors page, 473872a9). So every print is within 20% of the mark of its moment; a bid deeper than 20% below the
  current mark cannot fill until the mark itself falls.
- Kraken Futures margin: margin is required to place a limit order, and the margin requirement covers open positions
  and open orders; initial margin starts from 1% (margining page, 2ca1d2bf). A resting bid therefore reserves initial
  margin at the venue; to run it at 1x the owner must hold the full notional as collateral (the PREREG's capital
  charge). The Kraken MTF margin-netting page answered HTTP 403.
- Fees (public `feeschedules`, sha256 a6baddc6): the linear-perp schedules start at maker 0.02% / taker 0.05% at
  zero volume (the owner's tier); one "Consumer MTF Linear" schedule is 0.25% / 0.25%. Which schedule an EEA retail
  account gets was not checked; at 0.25% maker the ladder's entry cost alone is 12x the 2 bp used here.
- Busted trades: Kraken's derivatives disclaimers keep the right to roll back trades it deems erroneous (896d5fcc).
  A fill on a flash-crash print is not guaranteed to stand. Kraken spot's trading rules: no automated circuit
  breakers, fat-finger prompts; spot market orders are cancelled when the spread exceeds 2.5-20% by pair (market
  price protection page, b55e0d62); a spot limit buy above the market executes as a market order.
- Hyperliquid: error `Oracle` "Order price too far from oracle" and a pre-validation reject for orders too far from
  the reference price (error-responses page, fa0e64fe); the page gives no threshold. Not verified further.
- OKX (live public API): price limits BTC-USDT-SWAP 47,460 / 46,987.5 around mark 47,222.3 (+0.50% / -0.50%),
  ATOM-USDT-SWAP 0.970 / 0.941 around 0.955 (+1.6% / -1.5%). A crossing order outside those bounds is rejected.
- Binance: fapi exchangeInfo HTTP 451 from this host; the developer docs answered HTTP 202 with an empty body. The
  5% PERCENT_PRICE cap comes from M073's record only (not re-verified).

## Crash windows (M1248, rule frozen before outcomes)
51 windows in 2022-03-22..2026-09-30 (14 in 2022, 6 in 2023, 15 in 2024, 11 in 2025, 5 in 2026): 46 from the BTC
-8%/24 h rule, 10 from the Kraken-median -15%/4 h rule, 5 both; 132 crash days of 1,652. The rule finds every date
the brief named: 2022-05-08 (Luna), 2022-06-12, 2022-11-07 (FTX, both rules), 2024-08-04 (both), 2025-04-06,
2025-10-09 (both; Kraken median 4 h low -45%). 2021-05-18 is found too but precedes PF_ history (69 BTC windows
before 2022-03-22, context only). The rule flags far more windows than "a handful": the PREREG's six-event power
statement was too pessimistic about the count, not about the conclusion.

## Unhedged ladder (M1246), 1h tier, every day (120,027 coin-days, 111 coins)
Bp per calendar day on reserved capital, L = 1, costs 2x (1x and 3x in `variants.csv`):

| k | exit | fill days | mean | t vs hurdle | skew | worst day (date) | crash-day mean | ordinary mean | crash share of gross |
|---|---|---|---|---|---|---|---|---|---|
| 5% | 1h | 1,429 | -13.10 | -7.88 | -5.4 | -1,262 (2025-02-03) | -65.0 | -8.6 | n/a |
| 5% | 24h | 1,428 | +2.64 | 0.36 | -2.3 | -2,514 (2022-05-11) | -122.1 | +13.5 | n/a |
| 10% | 4h | 843 | +1.21 | 0.31 | -8.4 | -1,602 (2025-10-10) | -25.7 | +3.5 | n/a |
| 10% | 24h | 842 | +8.86 | 2.35 | -1.1 | -1,845 (2025-10-10) | +33.6 | +6.7 | 33% |
| **15%** | **4h** | **412** | **+1.88** | **0.99** | **-15.5** | **-1,389 (2025-10-10)** | **+3.2** | **+1.8** | **29%** |
| 15% | 24h | 412 | +6.79 | 2.24 | +5.8 | -1,412 (2025-10-10) | +58.7 | +2.3 | 69% |
| 15% | target | 412 | +4.58 | 2.26 | -1.7 | -1,158 (2022-11-08) | +40.2 | +1.5 | 70% |
| 20% | 4h | 182 | +2.63 | 1.76 | +1.6 | -966 (2025-10-10) | +25.5 | +0.6 | 78% |
| 20% | 24h | 182 | +5.38 | 1.91 | +16.2 | -867 (2022-11-08) | +59.2 | +0.7 | 88% |
"n/a": gross PnL of mixed sign, the share is not meaningful (all 16 rows in `report.json`).
- Primary at 1x / 2x / 3x costs: +2.28 / +1.88 / +1.49 bp/day, t vs hurdle 1.32 / 0.99 / 0.65. Against cash
  (1.13 bp/day) the excess is +0.75 at 2x; against the stake bar 1.52 it is +0.36.
- Per year (primary, 2x): 2022 +2.02, 2023 +2.94, 2024 +6.34, 2025 -5.60, 2026 +4.36 bp/day; 2025 alone is about
  -20% of reserved capital.
- Per window (primary, 2x, sum over the window's days): worst 2025-10-09 -1,347 bp, 2025-02-02 -791, 2022-11-07
  -268; best 2024-12-19 +428, 2023-08-16 +319, 2026-08-22 +314; all 51 windows +426 bp.
- Multiplicity: the best grid cells (k 10% / 24 h t 2.35, k 15% target 2.26, k 15% / 24 h 2.24) are below the
  36-trial one-sided Bonferroni bar of 2.77 and far below the program bar (z about 5.7). The 24 h exits look better
  because they hold through the rebound and are not the primary; they are a hypothesis, not a result.
- 2x isolated: 13-59 liquidations per variant and worst days down to -61% (k 5%, 24 h); never better per unit of
  risk. 1x never liquidates (d = 1).
- Shallow bids (5%) lose at short exits: they buy ordinary dips that keep falling.

## Tape tier (48 crash coin-days, Kraken executions and 1m candles)
- Fill realism: on the same fills, the tape-timed PnL beats the 1h approximation by 0.17 percentage points on
  average, so the 1h tier is not flattering the result.
- Size printed strictly beyond the bid in the 10 minutes after the first through-print (lower bound): k 10% median
  2,566 USD (10th percentile 93), k 15% 1,711 USD (n 11), k 20% 10,147 USD (n 4). Capacity is a few thousand USD per
  coin per crash; full-size fills of larger rungs are not supported by the tape.
- k 5% is excluded from the tape tier: its first through-print precedes the fetched span.

## Hedged ladder (M1247), descriptive
29 fills (k >= 10%) on 22 coin-days and 15 crash days, Binance USD-M aggTrades. lambda 1 s, H 1 h: mean +1.64% per
fill at 1x, +1.22% at 2x, +0.80% at 3x; median -0.11% / -0.53% / -0.95%; 48% positive; worst -2.8%, best +22.2%.
lambda 5 s gives +1.70% and H 4 h +1.53%. Two Kraken-only wicks carry the mean (PF_BONKUSD 2024-01-11 +22.2% and
+15.4%, PF_ACEUSD 2026-06-04 +12.8% and +6.1%); without the single best fill the mean is +0.9%. The hedge captures
venue-specific dislocations, not the market-wide rebound: the one 2025-10-10 pair in the sample (BTC, 10% bid) moved
with Binance (Kraken +4.0%, Binance +3.3% in the hour after the fill; hedged +0.26% at 1x).

## Deviations and caveats
- Kraken funding in `allvenue_funding` starts 2025-12-17; earlier holds are charged zero funding (holds are 1-24 h,
  at most a few bp).
- The universe is today's 111 survivors; coins delisted after a crash (a dip buyer's worst cases) are missing, so the
  unhedged result is biased upward.
- Capital is charged per coin-day; a 24 h hold overlapping the next day's bid on the same coin needs more capital
  than charged.
- Fills on the 1h tier are full size (upper bound); the tape tier shows sizes of a few thousand USD.
- The hedge ignores Binance funding (holds of at most 4 h) and uses R701's 11 bp taker cost for Binance legs.
- Not checked: Hyperliquid's numeric oracle band, Binance's live PERCENT_PRICE, the fee schedule assigned to an EEA
  retail account, whether Kraken rolled back any of these crash prints.

## Forward proposal (owner decision; nothing runs)
No lane passes, so no forward test is proposed for the unhedged ladder. The hedged variant's mean comes from
Kraken-only wicks on thin coins; whether such wicks recur is a recording question. A Hyperliquid and Kraken recording
monitor (the existing `c_live` recorder pattern: Kraken executions plus Hyperliquid trades and l2Book for the 111
coins, kept only around flagged M1248 windows) would count venue-only wicks of 10% or more per month and the size
printed beyond them. Hyperliquid history before its last ~5,000 candles is not reachable here (S3 requester-pays 403).
