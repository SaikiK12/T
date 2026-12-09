# PREREG: lst_discount_v1. The LST discount on Binance as a resting-quote overlay (GE1)

- **Registry id:** R553
- **Owner (single writer):** the GE1 lane worker (branch `claude/ge1-lst-r553`)
- **Date registered (UTC):** 2026-12-09

Freeze with `lab.prereg.freeze()` before any statistic. After that, this file is never edited.

## Question
When WBETH/ETH or BNSOL/SOL trades below its causal fair rate, does a post-only bid at the entry discount, closed
by a post-only ask near fair, add at least **0.39 bp a day of the stake, net of Binance's retail fee**, over the
idle capital's own return? With that much, cash (1.13 bp a day) plus the overlay clears the stake's break-even of
1.52 bp a day (`docs/reviews/yields_20261203.md:10`; F133).

## The one-page approach (CLAUDE.md)
0. **What the lab knows.** The pilot `docs/reviews/lst_discount_count_20261208.md` counted episodes on hourly closes
   and re-priced them at **taker** fills from aggTrades. It found +0.16 to +0.48 bp a day before fees and -0.78 to
   +0.11 at a 15-20 bp round trip. Half of the close-basis gross was the bid-ask bounce (L098). It named a maker
   replay as the next rung ("a fill only when an execution goes strictly through the resting quote, R545's method").
   It bounded the maker route at +0.27 bp a day for WBETH -15/-3 at 15 bp, an upper bound with every fill at the bid
   and the ask. The addendum read Binance's fee page: 0.100% maker and taker for a regular user, 0.075% with BNB, and
   no current promotion on either pair. The only past promotion, zero maker fee on WBETH/ETH, ran 2023-11-23 to
   2023-12-22. Since 2025-10-11 14:00 UTC, Binance Margin prices WBETH and BNSOL on the conversion ratio, not on the
   spot pair. `scripts/seen_rounds.py --pages WBETH,BNSOL,LST,maker` lists no other page with a replay of these pairs.
   stETH on its Curve pool never closed a day below a 25 bp discount in 3.3 years (`lst_queue_check_20261201.md`).
   The field: an LST's fair value is its redemption ratio. The causal envelope here is a proxy, the Gemini agent's
   rule (`scripts/five_family_extension_lab.py:131-145`).
1. **Economic question.** Is there a paid-for liquidity service in a pegged pair: buy the LST from impatient sellers
   below its redemption value and sell it back near par?
2. **Mechanism** (from primary records). WBETH and BNSOL accrue staking value against ETH and SOL, so the ratio drifts
   up slowly. A seller in a hurry (a margin call, a fund exit) sells into a thin book and pushes the pair below the
   ratio. Redeeming is slower, so an arbitrage desk with inventory buys the dip. The forced-selling channel on Margin
   was removed on 2025-10-11 (announcement quoted in the pilot's addendum).
3. **Barrier.** Binance's own market makers and VIP desks pay about 0 to 2 bp a side. A retail stake pays 7.5 bp a
   side. **The fee is the barrier, and it works against us.** The rule must clear it per trip.
4. **Fermi** (labelled assumed where it is). The overlay needs 0.39 × 365 = 142 bp a year. At the Gemini levels, the
   maker's margin per trip is X − E: 12 bp (WBETH -15/-3) or 20 bp (BNSOL -25/-5), against a 15 bp round trip. That
   is about -3 and +5 bp a trip, plus fair drift and less adverse selection. At the fee-fitted level -30/0, the margin
   is 30 − 15 = 15 bp, so it needs about 9.5 trips a year. The pilot's close-basis episodes at -30/-5 were 5.4 a year
   (WBETH) and 8.1 a year (BNSOL) (pilot Table 2). Intraminute lows touch more often than hourly closes, and an exit
   at fair waits longer than one at -5, so the maker count is **assumed 5-20 a year.** Capacity: the volume in the
   fill minutes is reported, not gated.
5. **What we see that others do not.** Nothing private. This is a public-data replay of a known peg trade, with a
   rung the lab has not climbed: maker fills.
6. **Cheapest decisive observation.** This replay: 1-minute candles held for both pairs over the whole history, and
   one run.

## Data
- `data/lst_1h/raw/`: Binance spot 1h klines, WBETHETH from 2023-05-12 and BNSOLSOL from 2024-10-10
  (`docs/provenance/lst_1h.json`). Refetched on 2026-12-09; all 103 files match that record's sha256.
- `data/lst_1m/raw/`: Binance spot 1m klines for the same pairs: monthly zips to 2026-10, daily zips
  2026-11-01..17 (`docs/provenance/lst_1m.json`, combined sha256 730f7790…).
- **Window: every candle before 2026-11-18 00:00 UTC.** The runner never reads the bytes of a file dated 2026-11-18 or
  later. The 1h folder holds the pilot's two 2026-11-18 daily files. The loader skips them, and the data check matches
  them by name only (`sealed`, tested). Rows at or after 2026-11-18 00:00 are also dropped by time.
- **The fields, checked against raw trades before this freeze** (L088). On WBETHETH 2024-08-05 and BNSOLSOL
  2025-04-07, the 1m open, high, low and close equal the first, highest, lowest and last aggTrade of the minute on
  every minute with a trade: 1,123 and 662 minutes, 0 mismatches. Minutes with no trade (317 and 778) are flat at the
  previous close with volume 0. So a minute counts only with volume > 0. Binance's candles do not open at the
  previous close the way Kraken's and MEXC's do.
- **Integrity (loader only, no statistic).** 1h: 30,856 and 18,448 hours, no gaps. 1m: 1,851,360 and 1,106,880
  minutes, no gaps. 54% and 49% of minutes have no trade.

## Feature lineage and point-in-time availability

| Feature / formula | Parent fields | Provider, venue, instrument, units | Window and close rule | Computed time | Available by decision time? | Coverage | Missing rule |
|---|---|---|---|---|---|---|---|
| fair_k | 1h close | Binance spot, WBETHETH / BNSOLSOL, ETH or SOL per LST | sorted(close[k-168..k-1])[151] | open of hour k | yes: only closed hours | single pair, whole listed life to the window end | hourly series must be gap-free, or the run stops |
| bid_k | fair_k, last trade | as above | min(fair_k·e^(E/1e4), last·(1 − 1 bp)) | hour open, or the minute after an exit fill | yes | as above | no quote before hour 168 or before the first trade |
| ask_k | fair_k, last trade | as above | max(fair_k·e^(X/1e4), last·(1 + 1 bp)) | hour open, or the minute after an entry fill | yes | as above | as above |
| fill | 1m low, high, volume | as above | low < bid (high > ask) strictly, volume > 0 | within the minute | the quote was live before the minute began | as above | volume 0: no fill |

All inputs are point-in-time. This is a single-venue lane, the venue's own pair, so there is no survivorship question.

## Rule
- **Rows (4 trials):** WBETH/ETH -15/-3 and BNSOL/SOL -25/-5 (the Gemini agent's levels, F4_T1/T2,
  `five_family_extension_lab.py:1341-1342`). WBETH/ETH -30/0 and BNSOL/SOL -30/0 (**fee-fitted**: X − E = 30 bp, twice
  the 15 bp round trip). The fitted level comes from the fee arithmetic, not from data. The pilot had seen episode
  counts at -30/-5 on closes, so it is not blind.
- **Fair window: full 168 hours only.** The Gemini code and the pilot used partial windows from hour 24
  (`five_family_extension_lab.py:137-139`). Here, no quote is placed before hour 168. This is a deviation: it drops
  the first week of each pair's history.
- **Quotes.** Each quote is re-priced at every hour open. A quote fills only at its own price. A new quote placed
  after a fill goes live in the next minute. There is one position at a time and no stop and no maximum hold, as in
  the Gemini rule. A position still open at the window's end is closed at the last trade and charged the exit fee.
- **Post-only guard.** The bid sits at least 1 bp under the last trade, and the ask at least 1 bp above it. A bid at
  the level while the market trades below it would cross the ask and fill as a taker, and a LIMIT_MAKER order would
  be rejected.
- **Gross per trip** = ln(exit / entry) × 10⁴, so the staking accrual over the hold is included.
- **The stake** is the whole stake in one pair, swapped ETH (or SOL) → LST and back. It is long the LST against the
  underlying it held. Its idle return (holding ETH or SOL, hedged or not) is the idle book's, not this test's.
- **The tail week**, trips that overlap 2025-10-09 00:00..2025-10-17 00:00 UTC, is reported apart and left out of
  the primary rows. Its eight days leave the denominator too. Reason: the forced selling of 2025-10-10 came from
  Margin's spot pricing, which Binance replaced on 2025-10-11.

## Cost
Binance's regular tier paying fees in BNB: **7.5 bp a side, maker or taker** (fee page, as quoted in the pilot's
addendum and `docs/reviews/room_20261208/reader_binance_lst_fees.md:17,20`). **1x = 7.5, 2x = 15, 3x = 22.5 bp a
side.** A row at 10 bp (no BNB) is also reported. Assumed: the account holds BNB. The 2023 zero-maker promotion on
WBETH/ETH is ignored, which is conservative for that month. No VIP tier.

## Break-even (before the freeze)
Expected edge per trip against cost per trip. Gemini WBETH: about 12 − 15 = -3 bp, **thin to negative by
construction**. Kept as the register's question: F133 names these levels. Gemini BNSOL: about +5 bp. Fitted: about
+15 bp. Per-trip cost is 15 bp at 1x.

## Gates (written as numbers)
- A row **passes** at 1x if all four hold:
  - net per day ≥ **0.39 bp** of the stake;
  - one-sided t of the per-trip net (sum / (sd·√n)) ≥ **2.50**. This is a choice, stricter than a Bonferroni over 4
    rows at one-sided α 0.05 (z 2.24);
  - the best calendar year's share of the net sum ≤ **0.60** (L077);
  - at least **10 trips**.
- **Verdict:** **PASS** if any row passes, else **FAIL**. There is no holdout. The data is in-sample and was seen by
  the pilot at the taker rung, so a PASS buys a paper lane, not money (Harvey block rule).
- Net per day = sum of trip nets / window days (UTC days from the day of the first fair hour to 2026-11-17, tail week out).
  SE = sd·√n / days.

## Power (the runner's own decision code, `run_lst_discount.py power`, normal trips over 3 years, sd 13 bp unless
noted)
The sd comes from the pilot's taker SE: 0.09 × 1,285 / √74 = 13.4 bp a trip, on taker trips at -15/-3. Maker trips
at -30/0 may spread differently (assumed).

| Trips (3 y) | Mean net/trip | bp/day | P(PASS) |
|---|---|---|---|
| 15 | 15 | 0.21 | 0.00 |
| 30 | 15 | 0.41 | 0.63 |
| 45 | 10 | 0.41 | 0.60 |
| 60 | 8 (sd 15) | 0.44 | 0.66 |
| 30 | 5 | 0.14 | 0.00 |
| 100 | 3 | 0.27 | 0.16 |

At the bar the power is about 60%. The 0.39 level binds, not the t. A true 0.27 passes 16% of the time.

## Blind zones (L104)
- **Cannot see:**
  - queue position at the touch: a fill needs a trade strictly through, so fills at the quote's own price are missed;
  - partial fills against our size;
  - the post-only guard's 1 bp when the ask is under the last trade;
  - latency: a quote is live the instant the hour opens;
  - adverse selection inside a minute;
  - the true redemption ratio, since fair is the envelope;
  - the idle book's carry;
  - the 2023 promotion.
- **False alarms it can raise:**
  - a pass carried by a few deep trips (the best-year guard and t limit it);
  - a fitted level that the pilot's counts informed.
- **Results it can never return:**
  - the tail's value (excluded);
  - a maker rebate (none at retail);
  - a pass at the Gemini WBETH level, unless the fair drift or post-only re-pricing adds about 3 bp a trip and
    roughly 40 trips a year occur.

## Pre-mortem: "it failed because…"
1. The fee: 15 bp a round trip eats the margin; Gemini WBETH is negative by arithmetic. (Expected; that row is the
   register's question, kept.)
2. Too few trips at -30: the discount thinned from 2023 to 2026 (pilot Table 1: 37 episodes in 7.5 months of 2023, 8 in
   10.5 months of 2026, on WBETH -15/-3).
3. Fair falls after entry: a lasting shift down leaves the ask at the old envelope for days, then exits near the entry
   price, at -15 bp net.
4. Adverse selection: the bid fills when the price runs through it, in the episodes that go deepest and last longest.
5. One year carries it: 2023's thick discounts on WBETH. The best-year guard catches this and fails the row.

None changes the design. Reason 3 is part of the strategy's real risk and is measured.

## Multiplicity
4 rows, one decision family (GE1). Program trials before this round: 9,785,841; after: 9,785,845. The pilot looked at
8 taker rows (unregistered). Read against `registry.program_trials()`. The result is exploratory beyond its four-row
threshold.

## Forecast (outside view, before the freeze)
- **Family: micro** (`registry/lane_families.csv`). Base rate 0 of 6 decided passes (`scripts/base_rates.py`,
  Laplace 0.12).
- **π = 0.25** that some fitted row truly adds ≥ 0.39. This is above the family's rate. The one piece of evidence
  that lifts it: the fitted margin is +15 bp a trip by construction, and 9.5 trips a year suffice. The pilot counted
  5.4-8.1 close-based episodes a year at -30/-5, near that.
- **Power** 0.6 at the bar. **α** about 0.05 (a true 0.27 passes 16%; a true 0 never).
- **P(PASS) = 0.25 × 0.6 + 0.75 × 0.05 ≈ 0.19.** PPV ≈ 0.80. Written as F140 (0.19). F141: the Gemini WBETH row
  nets below zero at 1x (0.85). F133 (0.10) resolves with this run.

## Stop rules
- One run. `results/.read_started` blocks a second.
- No new levels, fees or windows after the run; a changed idea is a new lane.
- A FAIL closes this rung: maker fills at retail fee on the envelope fair. Rungs left open, written beside it:
  - the redemption ratio as fair;
  - a VIP or rebate fee;
  - a deep resting ladder for the tail (M073).

## Critic before the freeze
A Haiku critic read this draft, the runner and the tests (`docs/reviews/room_20261210/critic_r553_prereg.md`). It
raised 2 blocking findings and 12 minor ones.
- **Blocking, both fixed:**
  - the data check hashed the sealed 2026-11-18 files; it now matches them by name;
  - the Inputs table was empty; it is filled below.
- **Minor, fixed:**
  - the fair-window deviation is now named;
  - "37 → 8 a year" now counts partial years;
  - the 2.50 is labelled a choice;
  - an empty trip list no longer burns the run;
  - tests now cover sealed names, microseconds and the data check;
  - the first fair day is now in the denominator and the daily marks.
- **No look-ahead found.**

## Inputs
The runner refuses to run if any of these changed (`check_hashes`). Each data folder is also checked file by file
against its provenance record before and after the run (`check_data`).

| File | sha256 |
|---|---|
| `scripts/run_lst_discount.py` | 533002e87632d888bb4b3ee8f30e107976f132ce643a80d6e7cdc147ae5afbb7 |
| `tests/test_run_lst_discount.py` | 6217bc8df943839418df53e6fc346f5ae9660e6496d82a47161ccf583efc2d39 |
| `lab/prereg.py` | 3574d23d3218e86f32305e670c492091bc2d6aa65d2e8a72675be3971b66c508 |
| `docs/provenance/lst_1h.json` | 69af6d3aadff30df0848b87f72b803e859f9d561bc2dc4340b6ea39bb4e1c7e8 |
| `docs/provenance/lst_1m.json` | b102d55e34a2d6dd2c442b93eb91870c39430a20c6a7c269bf0e9385bb385e3c |
