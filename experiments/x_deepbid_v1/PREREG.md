# PREREG: x_deepbid_v1, deep resting bids on Kraken PF_ coins on crash days, unhedged and Binance-hedged

Freeze with `lab.prereg.freeze()` before running anything. After that this file is never edited.

- **Registry id:** R880
- **Owner (single writer):** Kiro unit DEEPBID, branch `kiro/w7-deepbid`
- **Date registered (UTC):** 2026-12-23

Method rows: M1246 (unhedged ladder), M1247 (Binance-hedged ladder), M1248 (crash-window rule), M1249 (venue
collar audit). Ids reserved for this lane: R880-R889, F450-F454. Gate-0 on seen data (rows < 2026-10-01 only).

## Question
Does a daily-refreshed resting bid at k% below the Kraken mark, on the 111 Kraken PF_ coins of CARRY_KHL's
universe, earn more per day on the capital it reserves than the owner's after-tax Livret A hurdle, net of maker and
taker costs at 2x, with fills only where the trade tape went strictly through the bid?

## What is already known (built on, not re-tested)
- M073 (old U4, no registry row): a resting bid ladder during cascades lost 0.84% per rung net; the only positive
  rung sat above Binance's 5% price cap.
- Venue rules fetched live 2026-12-23 01:59Z, before this freeze (`data/deepbid_20261223/rules/rules.json`, URL,
  time, sha256 per page): Kraken Futures limit price must be within 20% of the mark, and a spread-crossing limit
  outside the 20% collar is rejected (order-types page, sha256 dc8638f7); error `PRICE_COLLAR` "Taker order would
  fill 20% away from the mark price" (errors page, 473872a9); margin is required to place a limit order and the
  margin requirement covers open positions and open orders (margining page, 2ca1d2bf); Kraken reserves the right to
  roll back trades it deems erroneous (disclaimers page, 896d5fcc). Hyperliquid error `Oracle`: "Order price too far
  from oracle" (no threshold on the page, fa0e64fe). OKX price limits live (BTC-USDT-SWAP mark 47,222.3, buy limit
  47,460 = +0.50%, sell limit 46,987.5 = -0.50%; ATOM mark 0.955, 0.97 / 0.941 = +1.6% / -1.5%). Binance fapi
  exchangeInfo HTTP 451 from this host; its developer docs answered HTTP 202 with an empty body.
- So on Kraken a bid placed at k <= 20% below the mark is accepted, and any print is at most 20% below the mark of
  that moment. A bid deeper than the collar can fill only after the mark itself has fallen.

## Universe
`experiments/xfund_eea_v1/symbols.csv` (111 Kraken PF_ contracts; today's survivors, so coins delisted before
2026-12 are missing: a dip buyer's worst cases, a known upward bias that the FINDINGS must state). A coin enters on
the first day it has a Kraken daily mark candle (`data/tail_evt_20261222/kraken_mark_1d`) and a 1h trade candle.

## Data (all rows < 2026-10-01, filtered at read time)
- Kraken Futures public 1h trade candles (`data/deepbid_20261223/kraken_trade_1h`, charts v1, fetched 2026-12-23,
  listing to 2026-09-30T23:00Z, request end dates before the cut).
- Kraken daily mark candles (TAILEVT's `kraken_mark_1d`): the open is the mark at 00:00 UTC, the ladder reference.
- Kraken hourly funding (`data/allvenue_funding/panel_funding_hourly.parquet`, venue kraken): the long pays
  `rate_per_hour` (positive = longs pay) for every hour held.
- Binance USD-M BTCUSDT 1m (`data/klines_1m`) for the BTC event rule.
- Tape tier (fetched after this freeze by the frozen plan rule below): Kraken executions and 1m trade candles;
  Binance USD-M aggTrades (data.binance.vision) for the hedge. Binance is a price reference, not an access claim.

## Feature lineage and point-in-time availability
| Feature / formula | Parent fields | Provider, venue, instrument, units | Window and close rule | Available at decision? | Vintage |
|---|---|---|---|---|---|
| Reference M_d | mark daily open | Kraken Futures charts v1 mark, USD | 00:00 UTC of day d | yes, at placement | point-in-time |
| Rung price P_k = M_d (1 - k) | M_d | same | fixed for day d | yes | point-in-time |
| Fill | 1h trade low < P_k (strict) | Kraken trade candles | hours of day d, after placement | after the fact (outcome) | point-in-time |
| Event flag | BTC 1m, Kraken 1h lows | Binance USD-M, Kraken | see rule | descriptive label only, never a trading input | point-in-time |
The universe list is current-survivor-only (stated above). The event flag uses future prices by construction and only
labels days for the report; no strategy decision uses it.

## Crash-window rule (M1248, defined before any outcome)
- E1: hour h is flagged when the Binance USD-M BTCUSDT low over hours h..h+23 is at least 8% below the open of h
  (1m klines aggregated to UTC hours).
- E2: hour h is flagged when, across the PF_ coins listed at h (at least 20), the median of
  min(low over h..h+3) / open(h) - 1 is at most -15% (Kraken 1h trade candles).
- Flagged hours (E1 or E2) closer than 24 h are merged into one window; a window spans its first flagged hour to its
  last flagged hour + 24 h; it is named by the UTC date of its first flagged hour. Crash days are UTC days that
  intersect a window; every other day is ordinary. The sample runs 2022-03-22 (first PF_ mark candle) to
  2026-09-30. E1 windows before 2022-03-22 are listed for context only.

## Strategies (closed list)
(a) Unhedged ladder (M1246). Each UTC day d, for each listed coin, one resting post-only bid at P_k = M_d (1 - k),
k in {5, 10, 15, 20}%, live 00:00-24:00, cancelled at the next refresh; at most one fill per coin, rung and day.
- 1h tier (all days): the bid fills in the first hour of day d whose trade low is strictly below P_k, at P_k
  (maker), full size (an upper bound on size; the tape tier measures the size).
- Exits: time exits H in {1, 4, 24} h, at the close of hour (fill hour + H); target: a resting sell at
  T_k = M_d (1 - k/2), filled at T_k in the first hour after the fill hour whose high is strictly above T_k, else
  the 24 h time exit.
- Leverage L in {1, 2}, isolated: liquidation when the low from the hour after the fill to the exit hour reaches
  P_k (1 - d_L), d_L = (1/L - mm)/(1 - mm), mm = 0.05 (Kraken EEA, TAILEVT `MM_KRAKEN`); L = 1 gives d = 1
  (no liquidation). A liquidated rung loses 1/L of its notional plus `LIQ_EXTRA` 0.00175.
- Grid: 4 k x 4 exits x 2 L = 32 variants.
(b) Hedged ladder (M1247), tape tier only. When a rung fills (first Kraken print strictly below P_k), sell the same
coin's Binance USD-M perp at the first aggTrade at or after fill + lambda, lambda in {1, 5} s; close both legs at
fill + H, H in {1, 4} h (Kraken: 1m trade close of the minute containing fill + H; Binance: first aggTrade at or
after fill + H). PnL = Kraken return - Binance return - costs. Grid: 2 lambda x 2 H = 4 variants.

## Costs (1x; 2x and 3x multiply every fee and cost line)
- Kraken maker 2 bp per side (entries and target exits); Kraken taker exits 18 bp all-in (R510's measured Kraken
  leg-side cost incl. the 5 bp fee, `experiments/xfund_eea_fast/FINDINGS.md:45`); Binance hedge 11 bp per leg-side
  (R701's taker cost, campaign-1 summary in UNIT_RULES section 5); Kraken funding paid by the long over the hours
  held; Binance funding is ignored for holds of at most 4 h (stated, at most one settlement).
- Capital reserved: notional / L per coin-day for (a) (the bid reserves margin while it rests, and the owner funds it
  to run at L); (b) reserves the same again on Binance. Charged at Livret A 1.70%/yr (EURBASE).

## Statistics and decision
- Daily book per variant: sum over coins of rung PnL (units of rung notional) on the fill day divided by the capital
  reserved that day (listed coins x 1/L, x 2 for b); bp per calendar day on reserved capital. Fills belong to their
  fill day.
- Hurdles: cash 1.13 bp/day (3-month T-bill, USD); owner after the 31.4% flat tax: Livret A 1.70%/yr tax-free =
  0.466 bp/day, equal to a taxed gross of 0.679 bp/day. Stake bar 1.52 bp/day reported.
- **Primary:** (a) k = 15%, 4 h exit, L = 1, costs at 2x. PASS (to a forward proposal) only if (i) its mean daily
  net minus 0.679 bp/day is > 0 with t >= 2.0 over calendar days (one observation per day, so day-clustered by
  construction), and (ii) it has at least 30 distinct fill days (power floor). Otherwise NULL, or DESCRIPTIVE when
  (ii) fails.
- Secondaries, descriptive: the other 31 (a) variants and the 4 (b) variants at 1x/2x/3x; per window and per year
  PnL, skewness of the daily series, worst day and worst window, share of gross PnL from crash days, opportunity
  cost; 1h-tier versus tape-tier PnL on the same fills; size printed beyond each rung.
- Trials: 36 (32 + 4). The result is also read against `registry.program_trials()`.

## Power (before any outcome)
The crash-window component has a handful of events (the brief's list has six in 2022-2026). With N windows the
per-event minimum detectable effect at one-sided 5% and 80% power is 2.49 / sqrt(N) event standard deviations, 1.02
at N = 6 and 0.79 at N = 10: the crash component is descriptive and cannot pass on its own. The all-days book has
about 1,650 calendar days; its power depends on fill days, hence floor (ii).

## Tape tier plan (frozen; fetched after the freeze)
- Pairs: (coin, crash day) with a 1h-tier fill at k = 10% on a crash day. Order by sha256 of
  "20261223:<symbol>:<day>" and take the first 48 (all if fewer).
- For each pair: Kraken 1m trade candles from the fill hour to + 25 h (one request), and Kraken executions from the
  first minute whose 1m low is below P_10 for 10 minutes (at most 10 pages). For each k with a print strictly below
  P_k in that span: fill time = first such print, size beyond = sum of USD value of prints below P_k in the span
  (lower bound). Exits as (a) at 1m resolution from the fill time.
- Hedge: the first 24 pairs in the same order; Binance USD-M aggTrades daily zips for the fill day and the next day
  when fill + 4 h crosses midnight. Binance symbol from `allvenue_funding` (venue binance, same asset).
- If the 75-minute unit limit stops the tape tier, the unfetched pairs are reported as not run, never imputed.

## Not in scope
Placing orders, keys, Hyperliquid history (S3 requester-pays 403: forward monitor only), reserved rows.
