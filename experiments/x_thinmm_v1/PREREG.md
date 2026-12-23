# x_thinmm_v1 PREREG: passive quotes on Kraken's thin perps, hedged on a deep venue (R865; M1227-M1229)

Unit THINMM, wave 11, 2026-12-23. Frozen with `lab.prereg.freeze` after the power step (`power.json`) and before
any fill or P&L statistic. At freeze time no Kraken print had been compared with a world price by this lane, and the
sample's new Kraken coin-days had not been fetched.

## Hypothesis
INDEXGAP (R894) and SHORTCON (R895) read CARRY_KHL's payer as local order flow that pushes Kraken's thin perp books
away from world prices, in both directions. If so, a patient liquidity provider quoting near the world price on
Kraken's thin books, and hedging each fill on a deep venue, earns that dislocation per fill (M1227). The carry and the
per-fill harvest would then be two forms of the same premium (M1228). The risk is adverse selection: fills that come
from world moves the quote has not followed yet (M1229; the micro family's latency nulls R700-R702, R522).

## Data (seen rows only: every request ends before 2026-10-01, R569; no Kraken book is read, R514)
- Universe: CARRY_KHL's 111 contracts (`experiments/xfund_eea_v1/symbols.csv`). Terciles of the median daily USD
  volume of the Kraken perp, 2026-01-01..2026-09-30, from CAPACITY's 1d trade candles
  (`data/kraken_impact_20261223/candles`): thin < 54,810 USD/day <= mid < 371,898 <= liquid (`design.json`,
  `universe.csv`). Thin and liquid each have 37 coins, all on Binance USD-M (none excluded; Hyperliquid 1h would be
  too coarse, so a coin without a Binance USD-M daily file would have been excluded).
- Coin-days (`sample.csv`, fixed here): thin coins get CAPACITY's 5 seeded days (seed 20261223, already on disk in
  `data/kraken_impact_20261223/executions`) plus 7 new seeded days each (seed `THINMM-R865:<key>`, drawn from
  2026-01-01..2026-09-30 minus CAPACITY's days): 444 coin-days on 214 distinct days. Liquid coins (the control) get
  CAPACITY's 5 days: 185 coin-days on 131 days. CAPACITY capped its fetch at 2,000 executions from 00:00 UTC; on
  capped coin-days the tape is complete only up to its last print, and that is the coverage used (median 6.3 h for
  the 141 capped liquid coin-days; the 185 thin CAPACITY coin-days are uncapped, median 65 prints a day). New
  coin-days are fetched with up to 20 pages (20,000 executions); a capped new day is treated the same way.
- Kraken tape: Futures public executions `api/history/v3/market/<PF_>/executions?since&before` (CAPACITY's
  `scripts/kraken_impact.py` pager, at most 2 requests a second): time, price, quantity, taker direction.
- World mid W_t: Binance USD-M 1m kline open (data.binance.vision daily zips, sha256 per file in
  `data/thinmm_20261223/fetch_log.jsonl`), divided by the contract multiplier (1000BONK-style symbols), times USDT in
  USD = Kraken spot USDTZUSD daily close of the previous day (`data/allvenue_funding/kraken_spot/bars`). A 10^n unit
  factor is aligned per coin-day from the median ln(Kraken print / W) (as INDEXGAP's `pow10_factor`), then a coin-day
  whose median |ln(print / W)| exceeds 300 bp is dropped (identity guard).
- Fees, read live on 2026-12-23: Kraken Futures fee-schedule API
  (`https://futures.kraken.com/derivatives/api/v3/feeschedules`, sha256 fb027e00...68a80): first tier
  (usdVolume 0) maker 0.02%, taker 0.05% on the linear (PF_) schedules; the EEA derivatives fee page (sha256
  53887e5a...cce6) is also saved. Hyperliquid taker 0.045% (tier 0, the owner's venue); Binance USD-M 0.05% shown as a
  reference.
- Cross-checks (`scripts/thinmm.py check`): Kraken charts v1 1m trade candles vs the executions tape on 8 new thin
  coin-days; the world mid vs Kraken's own index (charts v1 spot 1h, `data/index_gap_20261223`) at each hour.
- Not available: historical Kraken books. This prevents queue position (we may be behind other orders at our price,
  so a print beyond our quote is required) and quote depth (we do not know whether our quote would have been the best
  price, or whether it would have crossed the book; the no-cross filter below only uses prints).

## The rule (`lab/thinmm.py simulate`, KATs in `tests/test_thinmm.py`)
- Quotes: each minute t of a coin-day, a bid at W_t(1 - k) and an ask at W_t(1 + k) rest on the Kraken perp, size
  q = 1,000 USD, k in {10, 20, 40} bp (3 trials). Quotes rest from 00:00 UTC to the coverage end minus H minus 90
  minutes (unwind room). Net inventory is capped at one size per coin (|inv| <= q).
- Fills: a bid fills only if a Kraken taker-sell execution prints strictly below it within (t, t + 1m]; the filled
  size is min(q, room under the inventory cap, USD printed strictly below the bid in that minute). Asks fill
  symmetrically (taker-buy prints strictly above the ask). Post-only, no-cross filter: the bid is void in minute t if
  a taker-buy print at or below it occurred in [t - 10m, t + 1m] (an ask sat at or below it); the ask is void if a
  taker-sell print at or above it occurred in that window. Fill time = the first qualifying print.
- Hedge: at once on the deep venue at the next minute's world open W_{t+1}, plus a half-spread proxy of 3.0 bp
  (R510's measured Hyperliquid cost of 7.6 bp per leg-side minus its 4.5 bp fee), plus the hedge taker fee.
- Unwind: inventory nets FIFO against opposite fills (both legs close at no extra cost). A lot not netted H = 60
  minutes after its fill is closed on both legs as a taker: Kraken at the first print of the closing taker side
  (taker sell to close a long) at or after the deadline, within coverage, plus the Kraken taker fee 0.05%; world at
  the open of the minute after that print, plus the half-spread proxy and the hedge fee. If no such print exists before
  coverage ends, the last print of the coin-day is used and the unwind is flagged stale (share reported).
- P&L per fill (bp of the fill's notional): side x (W_{t+1} - fill price) / fill price - Kraken maker 2 - hedge taker
  4.5 - half-spread 3, plus for force-unwound parts side x (Kraken unwind price - world unwind mid) / fill price -
  Kraken taker 5 - hedge taker 4.5 - half-spread 3. Costs at 2x and 3x multiply every fee and the half-spread proxy,
  not prices. Binance-hedge reference: hedge taker 5.0.
- Markouts: side x (W at 1, 5 and 30 minutes after the hedge minute - fill price) / fill price, gross, per fill.

## Tests (one registry row R865; T2 and T3 are labels inside it; 9 trials = 3 k x 3 tests)
- T1, decisive (thin coins): notional-weighted mean net bp per fill at 2x costs, standard error clustered by calendar
  day (CR1), one-sided p from t with (days - 1) df, Holm step-down across the 3 k at alpha 0.05. A k passes if Holm
  rejects, the mean is > 0, t >= 2 and its fills fall on at least 20 distinct days (fewer = UNDERPOWERED, no pass).
- T2 (label): per thin coin-day, the MM book's net USD / (2 q) (capital = both legs at 1x) in bp per capital-day,
  minus CARRY_KHL's gross funding per capital-day on the same coin-day (sum of hourly Hyperliquid minus Kraken rates,
  `allvenue_funding` rows < 2026-10-01 with guard pass and >= 20 hours per venue-day, signed by the prior 7 days' mean
  gap, halved for two legs). Mean difference, day-clustered t, at 1x/2x/3x. The carry is taken gross of its costs,
  so this comparison favours the carry.
- T3 (label): thin minus liquid mean net bp per fill at 2x costs, weighted least squares with a thin dummy,
  day-clustered (CR1) t.
- Reported for every k and group: fills a coin-day, notional a coin-day, share of coin-days with a fill, Kraken printed
  USD a coin-day, net USD a coin-day at 1x/2x, worst and 5th-percentile fill, share netted / force-unwound / stale,
  median unwind delay, mean unwind basis, side mix, costs at 1x/2x/3x, cash (1.13 bp/day) and the stake bar
  (1.52 bp/day).

## Verdict
- PASS if at least one k passes T1. FAIL if every k with fills has a mean net at 1x costs < 0 with t <= -2.
  NULL otherwise. T2 and T3 are reported with the verdict but do not change it.
- PASS here is not a money decision: a pass would only justify a forward paper lane with live books (queue position
  and quote depth) before any owner check.

## Power (`scripts/thinmm.py power` -> `power.json`, world 1m noise and the design only)
- Thin: 214 distinct days, 444 coin-days; median world 1m sd 11.9 bp (liquid 10.5).
- 80% power at Holm's first step (one-sided alpha 0.0167): MDE 3.6 bp per fill with 2 fills a coin-day and a per-fill
  sd of 3 world-1m sds (35.8 bp); 7.2 bp at 0.5 fills a coin-day (or 2 fills and 6 sds); 14.4 bp at 0.5 fills and
  6 sds. The 2x cost load is 19 bp per fill before any forced unwind, so the test can tell an edge of the size of the
  costs from zero unless fills are rarer than one every two coin-days and very noisy. With fewer than 20 fill days
  for a k, that k is UNDERPOWERED.

## Forecasts (written at freeze; resolved by F487-F489)
- F484: T1 passes for at least one k (PASS verdict): p = 0.10.
- F485: T3 at k = 20: thin minus liquid at 2x > 0 with t >= 2: p = 0.25.
- F486: T2 at k = 20: MM net per capital-day at 1x minus CARRY_KHL gross per capital-day > 0 (point estimate): p = 0.15.

## Read protocol
- `scripts/thinmm.py run` verifies this file's sha256 first and writes `results/.read_started`; a second read needs
  `--reason`, which is logged there and reported.
- Input sha256 at freeze: `lab/thinmm.py` c2f354b43be446be94142e68552ea458667e375226ef6ddb3a4ae3e7f6b1fca1,
  `scripts/thinmm.py`
  14f164fbda335d1b5af25a7b7dbb79aae41995b49d3cf10fd129983dec827f55, `scripts/kraken_impact.py`
  f51d5218fa7d31f0a151f15d45272e421ca59d5e78113c54059fa45c7e3f92c6, `lab/prereg.py`
  3574d23d3218e86f32305e670c492091bc2d6aa65d2e8a72675be3971b66c508, `sample.csv`
  0f6caf5de38c5359db064c458c169929dafa22fca78456b79469512c5f782933, `universe.csv`
  731e7652fd1b03158d393e06b2eb5f0ab41c2f02febf9b068e99f995803999c4, `power.json`
  5493f8fd5fded009860499d2dfbfb5ed6d0354211c57f891305a0036c43ff813, `design.json`
  3b29889c511aec3279018040f482995c4d5703542050d69915a7a29ab610b703.
