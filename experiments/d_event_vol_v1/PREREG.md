# PREREG: d_event_vol_v1. The Deribit one-day straddle on US CPI, payrolls and FOMC days (M1051)

- **Registry id:** R751
- **Owner (single writer):** the Track D worker of campaign edge-xasset-1 (branch `kiro/edge-xasset-1`)
- **Date registered (UTC):** 2026-12-21
- **Code:** `scripts/run_d_event_vol.py`, tests `tests/test_run_d_event_vol.py`
- **Queue:** M1051, the event-day split of O3b (`docs/reviews/o3b_daily_vrp.md`). Family: options.
- **Gate:** 0 (exploratory screen with a contrast design). The window overlaps O3b's read; see Sample limits.

Freeze with `lab.prereg.freeze()` before any statistic on implied vols, prices, moves or spreads. After that, this file
is never edited.

## Question
On a UTC date D whose one-day option life (D 10:00 to D+1 08:00) holds a scheduled US CPI, payrolls (NFP) or FOMC
statement release, is the Deribit at-the-money straddle that expires at D+1 08:00 priced above its realized move
(T1, sell it) or below it (T2, buy it), for BTC and ETH, net of the measured spread and Deribit fees at 1x, 2x and 3x,
and by more than the same straddle earns on matched non-event days of the same weekday?

## The one-page approach (CLAUDE.md)
0. **What the lab knows.**
   - O3b (`docs/reviews/o3b_daily_vrp.md`) and O7 (`docs/reviews/o7_eth_daily_vrp.md`): one-day BTC and ETH straddles
     by weekday, 2022-01..2026-10, from hourly trade flow. Saturday is rich (move/premium 0.62 BTC, 0.76 ETH), Sunday
     cheap (1.13, 1.26), weekdays close to fair (0.88-1.08). Aggregates only; **no event-day split was computed.**
   - Options family 0 of 14 decided (`scripts/base_rates.py --family options`): R209 vrp_v1, R307 rrskew_v1, R385
     dvolbeta, R409 vrpsell_v2 (delta-hedged weekly short straddle), R410 vrpexec_v1 (maker legs), R416 gexfilter,
     R539/R540 gex lanes, all NULL; R411 dvolvrp_v1 found the DVOL premium real but not tradable.
   - R750 d_macro_release_v1 (this campaign): the direction of the first 15 minutes after the same releases carries
     no edge (PARTIAL, sign flips between samples). That lane asked about direction; this one asks about size.
1. **Economic question.** Does the option market charge enough, too much, or too little for the jump a scheduled US
   release adds to a 22-hour crypto option?
2. **Who pays, and the primary records** (abstracts read through `api.openalex.org` on 2026-12-21; full texts not
   read):
   - Dubinsky, Johannes, Kaeck and Seeger, "Option Pricing of Earnings Announcement Risks", Review of Financial
     Studies 32(2) 646-687 (2019): in equity options the anticipated price uncertainty of an announcement "is
     quantitatively large, varies across time, and is informative about the future return volatility". Scheduled
     jumps are priced, and the price is informative; this is the null that event straddles are fair.
   - Lee and Ryu, "The impacts of public news announcements on intraday implied volatility dynamics", Journal of
     Futures Markets 39(6) 656-685 (2019): implied volatility rises around scheduled macro announcements, more for
     puts, and "monetary policy announcements have a more substantial impact on volatility than other
     announcements". Hedgers pay up before the release; dealers who sell them gamma ask a premium. That is T1's
     payer.
   - Lyócsa, Molnár, Plíhal and Širaňová, "Impact of macroeconomic news, regulation and hacking exchange markets on
     the volatility of bitcoin", Journal of Economic Dynamics and Control 119, 103980 (2020): Bitcoin's realized
     variance "is not influenced by most scheduled US macroeconomic news announcements". If buyers still pay up for
     event days, the short side earns (T1). Yang and Wang (SSRN 6299551, cited in R750) find the opposite for FOMC
     in 2021-2026: the first-hour absolute BTC return roughly doubles. If option sellers ignore the calendar, the
     long side earns (T2).
   - So both directions have a payer: event hedgers and dealers short gamma into the release (T1), or a market that
     prices crypto days off the weekday and misses the US clock (T2).
3. **Barrier.** Deribit's one-day ATM book is liquid; the cost is the spread (measured here) plus 6 bp of fees per
   straddle. A mispricing has to exceed about 2 × 16 bp a straddle to pass at 2x.
4. **Fermi** (assumed where marked). The ATM one-day premium is about 200 bp for BTC (O3b, about 48% IV) and 250 bp
   for ETH. A 30% event mispricing is 60 bp. 62 event days in 739 calendar days (0.084 a day): lifting cash (1.13
   bp/day) to the bar (1.52) needs 0.39 bp a day, about 4.6 bp net per event at 1x.
5. **What we see that others do not.** Nothing private: Deribit's public trade history with signed taker sides and
   IVs, a dated release calendar.
6. **Cheapest decisive observation.** One run on data already on disk (FEAT-002 of this campaign).

## Data
- **Options:** `data/deribit_windows/<BTC|ETH>/<YYYY-MM>.parquet`, every BTC and ETH option trade with timestamp in
  [D 07:00, D 11:00) UTC for every day 2024-11-21..2026-12-20, from
  `https://history.deribit.com/api/v2/public/get_last_trades_by_currency_and_time` (the history server serves no
  trade before 2024-11-21). Fields used: timestamp, instrument_name, iv, index_price, amount, direction (taker side),
  price, mark_price, block_trade_id, combo_id, liquidation. Record `docs/provenance/deribit_windows.json`.
- **Prices:** `data/klines_1h/{BTCUSDT,ETHUSDT}.parquet`, Binance USD-M hourly klines (data.binance.vision) to
  2026-11-30 23:00. Record `docs/provenance/klines_1h_xasset.json`.
- **Calendar:** `data/macro_calendar/releases.csv` (CPI and NFP from ALFRED first vintages at 08:30 ET, FOMC from
  federalreserve.gov at 14:00 ET), record `docs/provenance/macro_calendar.json`.
- **Fees and margin:** `research/intake/deribit_fees_20261221/` (receipt, plain-text article bodies).
- Each data folder is checked file by file against its provenance record before and after the run.
- **Window: D from 2024-11-21 to 2026-11-29** (739 days). The last D is 2026-11-29 because its expiry 2026-11-30
  08:00 is the last with a Binance close on disk. December 2026 is left to the forward lane (FEAT-006); I did not
  extend the klines.
- **Reserved samples:** `docs/GATES.md:34-72` reserves Binance perps 2020, MEXC-only coins, the Gate, KuCoin and
  dYdX long tails. No Deribit sample and no 2024-2026 Binance BTC/ETH sample is reserved. Nothing here touches a
  reserved sample.

## Rule
For coin C in {BTC, ETH} and each D in the window:
- **Implied IV:** amount-weighted `iv` of C's option trades with timestamp in [D 08:00, D 10:00), expiry D+1 08:00
  UTC (parsed from the instrument name; Deribit options expire at 08:00 UTC) and |strike / index_price − 1| ≤ 2%
  (index of the trade itself), iv > 0. All trades count here, block and combo legs included, as in O3b. D is
  skipped for C if under 5 BTC or 100 ETH traded (O3b's and O7's minimums).
- **Entry at D 10:00. Deviation from the plan, stated before the freeze:** the plan priced from D 09:00 (O3b's
  convention) with trades up to 10:00. O3b itself pooled the hours starting 08:00 and 09:00 and priced from 09:00, so
  half its IV sample came after its entry price. Here every IV input is before the entry: P0 = Binance close of the
  hourly bar opening D 09:00 (that is, the price at 10:00), and the option life is 22 hours.
- **Premium** = 0.7979 × IV × √(22/8760), in bp of spot (the ATM straddle; 0.7979 = √(2/π)).
- **Move** = |ln(P1 / P0)| in bp, P1 = close of the bar opening D+1 07:00 (the price at the 08:00 expiry). Deribit
  settles on a 30-minute index average before 08:00; the Binance close stands in for it (O3b convention).
- **Event day:** a CPI, NFP or FOMC row with release_ts_utc in **(D 10:00, D+1 08:00]**: a release exactly at entry
  is excluded, one exactly at expiry is included. A day with several releases is one event. From the calendar
  alone: **62 event days** (23 CPI, 23 NFP, 16 FOMC; 2024: 3, 2025: 30, 2026: 29; 26 Wednesdays, 22 Fridays, 8
  Tuesdays, 6 Thursdays). All 62 have both coins above the minimum amount (BTC 739 of 739 days qualify, ETH 734).
- **Controls:** for each event day and coin, the non-event qualifying days of the same weekday at D ± 7, 14 and
  21 days inside the window (up to six; later days are allowed: the controls are a contrast, not a trade).

## Trials (two)
- **T1, short straddle on event days:** per coin, net = premium − move − m × cost.
- **T2, long straddle on event days:** per coin, net = move − premium − m × cost.
- **Event value** = mean over the coins that qualify that day, so each event day is one observation; option notional
  = stake, split equally across the coins.
- T1 and T2 gross are exact negatives on every event. At most one can pass; the NULL test is shared. Two trials.

## Cost (per straddle, held to expiry, bp of spot; m = 1, 2, 3)
- **Half-spread, measured:** for each coin and calendar year, over the days that have both, the mean over days of
  [amount-weighted IV of taker buys − amount-weighted IV of taker sells] among the selected trades, screen trades
  only (no block, combo or liquidation trades), halved; priced with the premium formula (vol points × 0.7979 ×
  √(22/8760)); floored at 0. One side is paid: the straddle is opened once and settles at expiry. Taking the
  difference within each day keeps day-to-day IV changes out of it. Descriptive only: the amount-weighted signed
  (price − mark_price) per leg.
- **Taker fee at entry, both legs:** 3 bp of the underlying per leg, capped at 12.5% of the leg's price (leg price
  taken as premium / 2). Source: Deribit, "Fees",
  [support.deribit.com/hc/en-us/articles/25944746248989-Fees](https://support.deribit.com/hc/en-us/articles/25944746248989-Fees)
  (the page that [deribit.com/kb/fees](https://www.deribit.com/kb/fees) opens), updated 2026-12-16T21:29:36Z, read
  2026-12-21 through the help-center API (`research/intake/deribit_fees_20261221/receipt.json`): fee table row
  "Standard None 1.5 / 3.5 3 / 3 12.5" (perpetuals 1.5/3.5, options 3/3 bp maker/taker, options fee cap 12.5% of
  premium) and "Options 12.5% Fee Cap The Cap: Fees on options trades or deliveries, cannot exceed 12.5% of the
  option's value." The lab recorded the same rule in `experiments/vrpsell_v2/PREREG.md:56-59` and
  `scripts/vrpexec_rule.py:28-30`. Assumed unchanged over 2024-11..2026-11 (the page's November 2026 change only
  removes maker fees on USDC linear daily options; these are inverse options and the rule takes liquidity).
- **Delivery fee at expiry:** the page says "Delivery fees at expiry vary by product, with BTC/ETH Daily Options ...
  exempt", table "BTC/ETH Daily Options 0% BTC/ETH Options 0.015% - this fee can never be higher than 12.5% of the
  option's value", and "Daily expiry is any option that doesn't expire on a Friday". So: 0 when D+1 is not a Friday;
  on a Friday expiry (D a Thursday; 6 event days) 1.5 bp of the underlying on the leg that finishes in the money,
  capped at 12.5% of its payoff (payoff = |P1/P0 − 1| in bp). Reading the Friday expiry as a non-daily option
  follows the footnote; it moves at most 1.5 bp on 6 days.
- **1x cost = half-spread + entry fees + delivery; 2x and 3x scale all of it.** The fee and cap are paid by both
  trials.
- **Margin (short trial):** Deribit standard margin for a short inverse option ("Inverse Options",
  `research/intake/deribit_fees_20261221/inverse_options.txt`, updated 2026-11-16): "Short Call: MAX(0.15 -
  MAX((Strike - Index)/Index, 0), 0.1) + Mark Price of the Option" and the mirror for the put. A short ATM straddle
  needs about 0.15 + 0.15 of the underlying plus the premium, about 32% of notional; a long one pays the premium
  (about 2%) in full. With option notional = stake both fit. The margin is held in the coin (inverse options); the
  yield line ignores that exposure (a USDC-margined or perp-hedged account would remove it).

## Contrast (decides with each trial)
Per event and coin: c = (move − premium) on the event day minus the mean (move − premium) of its controls; the
event's c is the mean over coins with at least one control. T1 uses −c, T2 uses +c, so a positive contrast always
favours the trial. Costs cancel. A generic weekday premium (O3b: Wednesday and Friday sell rich in BTC) cannot pass.

## Verdict rule (each trial, whole window)
- **PASS** if all hold:
  - mean event net at **2x** > 0 with plain event-level t ≥ **2.0** (sd with ddof 1);
  - and mean over the sd of 10,000 Politis-Romano stationary-bootstrap means over events in time order
    (`lab/inference.boot_means`, mean block 3 events, seed 751) ≥ **2.0**;
  - the signed contrast has t ≥ **1.5**;
  - the mean net at **1x** without the single event with the largest net at 1x stays > 0.
- **NULL** if not PASS and the gross mean (m = 0) has |t| < **1.0** (a t that cannot be computed counts as NULL).
- **PARTIAL** otherwise.
- **Yield line:** net bp per day of stake = sum of event nets at m / 739 calendar days, an overlay on a stake that
  holds cash on every other day, against cash 1.13 and the bar 1.52 bp a day; 1x, 2x, 3x.

## Reported, not decided on
- Per coin and year, event and non-event days: count, IV, premium, move, move/premium, move − premium (t), half
  spread, fees, delivery, 1x cost.
- By event type (an event counts in each type it holds), by coin, leave one coin out, by year with the best year's
  share of the net sum, largest event's share and the mean without it, skew, worst event, share of events with net >
  0, the mark-price half-spread.
- **Not available:** a gamma-scalping-free version (exit the long straddle at D 18:00 at the mid mark instead of
  holding to expiry) needs quotes or marks at 18:00. The trades on disk cover 07:00-11:00 only, so it is skipped.

## Sample limits (stated honestly)
- O3b and O7 read 2022-01..2026-10 weekday aggregates of the same one-day straddle on the lab's older trade folder.
  This window overlaps theirs from 2024-11 to 2026-10. They never split by event, so the event-day statistic is
  unread, but the aggregate level (weekday straddles roughly fair) is known. Only 2026-11 (three event days) is after
  O3b's window. **This is gate 0, exploratory, with a contrast design.** Gate 1 is the forward lane in FEAT-006 (the
  2027 releases), if anything here earns it.
- Before the freeze I read: the calendar (event counts above), the traded amounts per day (qualifying-day counts:
  BTC 739, ETH 734), the parquet schema and its first three raw rows (one month, unfiltered; two IVs printed, no
  ATM selection, no price, no move). No implied vol of the rule, no spread, no price and no move was computed.

## Feature lineage and point-in-time availability

| Feature / formula | Parent fields | Provider, venue, instrument, units | Window and close rule | Computed time | Available by decision time? | Coverage | Missing rule |
|---|---|---|---|---|---|---|---|
| implied IV | iv, amount, instrument_name, index_price, timestamp | Deribit trade history, BTC/ETH inverse options, % | trades in [D 08:00, D 10:00), expiry D+1 08:00, ±2% strike | D 10:00 | yes: all trades before entry | 2024-11-21..2026-11-29 | under 5 BTC / 100 ETH: day skipped for the coin |
| premium | implied IV | formula, bp of spot | 22 h | D 10:00 | yes | as above | as above |
| P0 | close | Binance USD-M BTCUSDT/ETHUSDT 1h | bar opening D 09:00, closes 10:00 | D 10:00 | it is the entry price | to 2026-11-30 23:00 | missing: day skipped |
| move | P0, P1 | Binance 1h, bp | P1 = close of bar opening D+1 07:00 | D+1 08:00 | outcome, after entry | as above | missing: day skipped |
| event flag | release_ts_utc | ALFRED / federalreserve.gov | release in (D 10:00, D+1 08:00] | before D | yes: schedules are public weeks ahead | 2024-12..2026-11 | scheduled row without a clock stops the run |
| half-spread | iv, amount, direction, block/combo/liquidation ids | Deribit trades, vol points | coin-year mean of daily buy − sell IV | year end | **no**: uses the whole year, a cost estimate, not a signal | per coin-year | coin-year with no two-sided day: day skipped |
| fees, delivery | premium, P1 | Deribit fee page | per straddle | entry / expiry | fee yes; delivery is charged at expiry | all | none |
| controls | event flags, qualifying days | calendar | D ± 7, 14, 21, same weekday, non-event | after the window | not a trading input; contrast only | in window | none: the event leaves the contrast |

The half-spread uses a whole year's trades, so a day's cost uses later days of its year. It is a cost estimate; it
cannot select or size a trade.

## Power (before the freeze; `python scripts/run_d_event_vol.py power`, no outcome read)
The sd is from O3b's and O7's published weekday rows (`docs/reviews/o3b_daily_vrp.md:7-11`,
`docs/reviews/o7_eth_daily_vrp.md:7-11`): sd = |mean| × √n / |t| per weekday, Monday to Friday, averaged. BTC
**182.3 bp**, ETH **240.5 bp**. The two-coin event mean, at an assumed correlation 0.8: **200.8 bp**. n = 62
events. Cost for power: O3b's reference round trip of 16 bp at 1x (assumed; the measured cost is not read before the
freeze), so 32 bp at 2x. Event days are more volatile (Yang and Wang), so a 1.5x sd row is shown.

| True gross per event (in the trial's favour) | Net at 2x | Expected t (sd 201) | P(t ≥ 2) | Expected t (sd × 1.5) | P(t ≥ 2) |
|---|---|---|---|---|---|
| 20 bp | -12 bp | -0.47 | 0.007 | -0.31 | 0.010 |
| 40 bp | +8 bp | 0.31 | 0.046 | 0.21 | 0.037 |
| 60 bp | +28 bp | 1.10 | 0.184 | 0.73 | 0.102 |

The 80%-power effect is about 104 bp gross per event (sd 201) or 141 bp (sd × 1.5), half the premium. **This is a
futility screen:** it can find a very large event mispricing, or put the gross |t| < 1 region on record; it cannot
confirm a 20-40 bp effect.

## Pre-mortem: "it failed because..."
1. Event days are priced fairly: the market already marks up the IV of days that hold a US release (Dubinsky et al.,
   Lee and Ryu), so move − premium on event days looks like the weekday average, and both trials are NULL or a weak
   PARTIAL. (Most likely.)
2. The cost: a real 20-30 bp mispricing exists but the measured half-spread on event mornings (when buyers arrive)
   plus 6 bp of fees eats it at 2x.
3. One event carries it (a 2025 tariff-era CPI or an FOMC surprise with a 10% day), and the without-largest
   condition fails, or the year share is near one.
4. FOMC (evening UTC, 16 events) and CPI/NFP (12:30-13:30 UTC) behave differently and cancel in the pool. The
   by-type table shows it but cannot decide.
5. The controls carry the same sign (Wednesday and Friday straddles are rich in BTC, O3b), so the net passes but the
   contrast t stays under 1.5.

None changes the design.

## Look-ahead audit (written by me; no critic available)
- Every IV input is a trade before 10:00; the entry price is the close at 10:00. Tested (`Select`, `Prices`).
- The expiry filter keeps D+1 08:00 only (tested on D and D+2 expiries). The strike band uses each trade's own index.
- The event flag comes from the published schedule; the window boundaries are tested (release exactly at 10:00
  excluded, exactly at D+1 08:00 included).
- The half-spread is a coin-year average that includes later days. It sets a cost, never a position; disclosed in
  the lineage table.
- Controls include later weeks. They are a contrast, not a tradable rule.
- The delivery fee uses P1 because Deribit charges it at expiry on the payoff; it is a cost, not a signal.
- The power sd comes from published O3b/O7 numbers; no event-day outcome was read before the freeze (see Sample
  limits for what was).

## Self-check (no Haiku critic was available)
No critic model was available to this campaign. In its place: the pre-mortem and look-ahead audit above, and six
mutations of the runner on a scratch copy outside the repo (`/projects/sandbox/.uv/mut_r751`, removed after), each
caught by the tests: premium horizon 23 h instead of 22 h (1 failure), event window closed at entry (`lo <= t`, 1),
fee cap dropped (2), T1 sign flipped (2), cost multiple ignored (2), expiry filter `>=` instead of `==` (1).

## Multiplicity
Two trials (T1, T2), one decision family (the event-day straddle). The by-type, by-coin, by-year and mark-spread
numbers are reported, never decided on. Program trials before this round
(`lab.registry.program_trials('registry/rounds.csv')`): **9,785,966**; after: 9,785,968. The raw sum is bookkeeping,
not an independent-test count. No other variant was run. This result is exploratory beyond its own two-trial
threshold.

## Forecast (outside view, written before the freeze)
- **Family: options.** `python scripts/base_rates.py --family options`: 0 passes in 14 decided (Laplace 0.06,
  implied prior 0.12).
- **π = 0.08** that event days carry a mispricing of 60 bp or more per straddle in either direction, net of what
  matched weekdays carry. Below the family's implied prior: the equity literature says scheduled jumps are priced.
- **Power** about 0.25 averaged over the effects that would count (0.10-0.18 at 60 bp, higher above). **α** about
  0.001 (with zero gross, the 2x mean is about -32 bp, expected t about -1.3).
- **P(PASS of either trial) = 0.08 × 0.25 + 0.92 × 0.001 ≈ 0.02.** PPV ≈ 0.96.
- **P(both trials NULL) = 0.55** (under no effect |t| < 1 has probability 0.68; a generic weekday premium on
  Wednesday and Friday lowers it).
- **Under 10% P(PASS):** worth one cycle because it costs one run on data already on disk, it is the first test in
  the lab of the event clock in options (O3b's open split), and it prices Deribit's real cost of a one-day straddle
  from signed trades for the first time, which every later options lane can reuse. A NULL closes the event-day
  straddle at 22 hours for BTC and ETH.

## Evidence lineage and admission
- Canonical method id: M1051. Parent reads: O3b, O7 (weekday aggregates). No round has split the one-day straddle by
  release days.
- Decision group: options; the event clock is shared with R750 (direction, events family), a different question on
  different instruments.
- `docs/GATES.md` sha256 e7dd02fa… (hashed below). Gate 1 needs on-time forward days or an unread archive; this lane
  has neither and is gate 0. The dependent null is a stationary bootstrap over events; no across-family selection
  control; the result stays exploratory.
- A PASS earns a forward paper lane (FEAT-006, 2027 releases), not money.

## Stop rules
- One run. `results/.read_started` blocks a second.
- No new hours, bands, horizons, coins, costs or controls after the run; a changed idea is a new lane id.
- A NULL on both trials closes the hold-to-expiry event-day straddle for BTC and ETH. Rungs left open: an intraday
  exit before the release (needs marks), an entry right before the release (needs the 12:00-19:00 trades), ETH-BTC
  relative event vol, and SOL or USDC linear dailies.

## Inputs
The runner refuses to run if any of these changed (`check_hashes`).

| File | sha256 |
|---|---|
| `scripts/run_d_event_vol.py` | 6a003deb1c621e555c4be5db87def6820dce5f9e302bdde3b76579d272f6f3ad |
| `tests/test_run_d_event_vol.py` | 902c9bc62fa86a1f769225095053232d4920857e8646ab8170a7e10afda0b084 |
| `lab/prereg.py` | 3574d23d3218e86f32305e670c492091bc2d6aa65d2e8a72675be3971b66c508 |
| `lab/inference.py` | 96053b6a8ba4e22469acfa4da4fb59f1d56e610e5b18460a50e40e82da8d4a6f |
| `docs/provenance/deribit_windows.json` | 8e6691a10eaf74c3d88aea21cf163a0d08dfd513069c140f6f378f68296fe36f |
| `docs/provenance/klines_1h_xasset.json` | aa0ea9ff8abdb099608cbe955ea76e079dbed8cd89bce922602db4cf6a47abbd |
| `docs/provenance/macro_calendar.json` | d88788949872847e1aea96fc9cf77d0c4991f5ec8d9ace6620432c8c08311996 |
| `data/macro_calendar/releases.csv` | 57cc1ffcea3abb609e9edd1f164eb135bc7280812ae6050b5a3496e84019a4c5 |
| `docs/GATES.md` | e7dd02fa43747598959838677cb413578ce8f7cfee59704bd20e4fdfca15a926 |
| `research/intake/deribit_fees_20261221/receipt.json` | df173f9910be569e9f43b5d2332070d7f6c3824513b682bdf345dbe400deff84 |
| `research/intake/deribit_fees_20261221/fees.txt` | 2df8ee92ebbfcb79a39f7567aab52d517561e5aa45b4cbbcfc97041a80344107 |
| `research/intake/deribit_fees_20261221/inverse_options.txt` | fbe4807c489720a5dd30e0599adcb9cd14c1af291840117df7f723d7442fca4d |
| `docs/reviews/o3b_daily_vrp.md` | aa8f5fdced2eb4a60667aea63e95381ea75ba9c77022a8efbf7f06b6431455f4 |
| `docs/reviews/o7_eth_daily_vrp.md` | 5063abfe6120d80571f15bb7385f544ac98781ef1fa4a8c100385a2a12a0a94a |
