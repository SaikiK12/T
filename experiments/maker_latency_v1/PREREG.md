# PREREG: maker_latency_v1 (R543). Does R513's resting-order saving on Kraken's thin perps rest on fills in the first five minutes after the decision?

- **Registry id:** R543
- **Family:** carry (execution of the carry books; `registry/lane_families.csv`). A measurement lane on held data.
- **Origin:**
  - Open question MK1 (`docs/reviews/open_questions.md`), asked after the Lo-MacKinlay-Zhang reading
    (`docs/reviews/room_20261203/reader_limit_fills.md`).
  - A first design (a fill that needs δ bp more trade-through, at an unchanged price) was dropped before any run.
    The pre-freeze critic (`docs/reviews/room_20261203/critic_r543_prereg.md`, rows 1-2) showed that it was neither a
    queue nor a latency proxy. Under price-time priority, a print strictly through the limit means every order at
    the limit was filled. R513 decided on that strict rule, so queue position does not enter. The reader had said
    so already (`reader_limit_fills.md`, B2), and `fill_opt` equals `fill_cons` on all 72,072 R513 rows.
  - What can still mislead R513:
    - **Latency and the decision price.** R513 places the limit from the hourly mark's open at t0, and counts the
      candle that starts at t0. If the mark sits away from the traded price, or a real order arrives later, the
      fills of the first minutes are not available.
    - **The placement.** R513 placed at one half-spread only.
  - Why now: R514 (`passive_kraken_fwd`, sealed, read on its date) measures the same saving forward. A first-minute
    dependence would bias its read too.
- **Code:** `scripts/run_maker_latency.py`, which imports R513's loader, data check and daily test. Tests:
  `tests/test_maker_latency.py` (10 OK before the freeze). Two pre-freeze critics:
  `docs/reviews/room_20261203/critic_r543_prereg.md` (the first design) and `critic_r543_prereg_v2.md` (this one,
  17 rows; all applied except the one-minute candles, pre-mortem 1).
- **Run:** `python scripts/run_maker_latency.py`, once. It writes `results/started.json` before any statistic and
  refuses to start again.
- **Data:** R513's 68 thin coins, 2026-08-17..2026-11-15, 5-minute trade candles and hourly marks with receipts.
  **Seen data:** R513 read this window. This is a sensitivity of a measurement, not new evidence of a saving.

## What it measures
- **The cells.**
  - Latency lat ∈ {0, 5, 15} minutes: only 5-minute candles starting at t0 + lat or later count, and they must
    close inside (t0, t0 + H].
  - Placement k ∈ {0.5, 1, 1.5, 2} half-spreads: the limit sits at mark × (1 ∓ k × hs). A filled order is charged
    −k × hs + the 2 bp maker fee: the fill condition and the fill price move together.
  - Horizons H = 1 h and 6 h.
  - The unfilled cost is R513's: each order's own drift from the mark at t0 to the mark at t0 + H, plus the
    taker cost (walk at $1,000 + 5 bp fee).
- **Reproduction, row by row.** lat 0, k 1 must equal R513's `results/rows.parquet` (thin coins, H 1 and 6) on every
  (coin, day, side, horizon): the same fill and the same saving within 1e-9 bp. Otherwise the run stops.
- **Diagnostics** on R513's cell (lat 0, k 1, H 6):
  - the share of fills whose candle at t0 already went through the limit;
  - the gap between that candle's first trade (its open) and the mark at t0, in bp: mean, median, mean |gap|, and
    the share above the coin's half-spread;
  - the signed gap (positive when the first trade is on the side of the mark where the limit sits), for
    first-candle fills and for the other orders. Coin-days whose first candle has no trade are left out.

## Reading rule (frozen)
**The decision is the paired drop:** on the orders both cells hold, R513's cell (lat 0, k 1, H 6 h) minus the
decided cell (lat 5, k 1, H 6 h), as a daily mean per leg-side; SE from NW at lag 5 (as R513). Each coin-day gives
one buy and one sell, so the daily mean is balanced by side. Its 95% bounds are the mean ± 1.96 SE. The yardstick is
half of R513's saving, **2.46 bp**.

| Verdict | Condition |
|---|---|
| **ROBUST** | the drop's upper bound < 2.46 bp, and the decided cell's mean > 0: the saving keeps more than half without the first candle, shown |
| **FRAGILE** | the decided cell's mean ≤ 0, or the drop's lower bound > 2.46 bp: the saving loses more than half, shown |
| **UNSETTLED** | otherwise |
| **UNDEFINED** | the drop or its SE not finite |
| **UNREADABLE** | fewer than 30 days |
| **NOT_REPRODUCED** | lat 0, k 1 differs from R513's rows; the run stops and records it |

Reported, not decided:
- every cell's mean, NW t and fill rate (the decided cell's level among them);
- the drop by side;
- the diagnostics above.

**The benchmark.** The saving is measured against a taker order at t0 with no latency, as in R513. Only the maker
order is delayed here. So the verdict bounds what latency costs the resting order in fills; it is not a comparison of
two delayed orders.

**The bracket.** A candle set at lat 5 is a subset of the one at lat 0, so a fill at lat 5 is a fill at lat 0, and
a bot arriving within seconds keeps every fill of lat 5 and some of the first candle's. Its fill rate lies between
the two cells. Its saving lies between them too, unless the newly missed orders cost less than their fill, which the
cells show.

**What a verdict allows.** Neither verdict measures real fills; real fills are N2 (the owner's act). The maker route
is **not adopted** in any cost model by this lane.
- **ROBUST.** The saving does not rest on the first five minutes at R513's placement. R514's forward saving can be
  read without a first-minute caveat. The maker route stays an upside, to be confirmed by R514 and by real fills.
- **UNSETTLED.** The drop cannot be placed on either side of half the saving. Same use as ROBUST, with the drop's
  interval quoted beside any maker saving.
- **FRAGILE** ("at a five-minute lag that drops a whole candle"). The saving rests on fills in the first candle. The
  diagnostics then say whether that is the decision price (a large signed gap on first-candle fills) or real early
  dips. R514's read must report its own first-minute fills before its saving is used.
- **For the carry books.** R513 put passive Kraken legs at about R508's 2x cost line instead of its 3x
  (`experiments/passive_kraken_v1/FINDINGS.md:55-58`). ROBUST keeps that reading as an upside; FRAGILE sends it back
  to the 3x line until R514 reads.
- **Costs at 1x/2x/3x** (CLAUDE.md step 4) do not apply as multiples: this lane measures a cost (bp per leg-side)
  against a taker cost measured at $1,000. Its effect on R508 is the line above.

## Forecast and power (written before the run)
- **Base rate.** The carry family passes 55% of its decided tests (`scripts/base_rates.py`: 16 of 29). That is a rate
  for edges, not for measurements of a cost; the prior below comes from the mechanism instead.
- **The size.** The decided cell differs from R513's only by the orders that filled in the first candle and never
  again within 6 h. Priors (all assumed, uniform):
  - f1, the share of fills that came in the first candle: 10-30%. Thin orders fill 63.6% within 1 h and 85.2% within
    6 h (`docs/reviews/room_20261203/reader_limit_fills.md:105-106`).
  - r, the share of those that go through the limit again later: 50-95%. A price that has just crossed a level
    usually crosses it again within hours.
  - M_new, the miss cost of the newly missed orders: 20-155 bp. R513's mean unfilled cost is 155.4 bp
    (`reader_limit_fills.md:110`); these orders touched the limit first, so their drift may be smaller.
  - The drop is 0.852 × f1 × (1 − r) × (M_new + 9.29) bp, where 9.29 bp is the mean filled cost's absolute value
    (hs − 2 over filled orders, `reader_limit_fills.md:109`).
  - The drop's SE: 0.3-0.8 bp (assumed; the cells share almost all fills).
- **Derived by simulation** (200,000 draws, seed 543): the drop's median 3.6 bp (10-90%: 1.1-9.3).
  **P(ROBUST) = 0.14, P(UNSETTLED) = 0.35, P(FRAGILE) = 0.51.** Written to `registry/forecasts.csv` the same hour.
  My first draft said 0.35 / 0.40 / 0.25 without a derivation; the critic showed it did not follow
  (`docs/reviews/room_20261203/critic_r543_prereg_v2.md`, row 2).
- **Power.** With an SE of 0.3-0.8 bp, a drop below about 0.9-1.9 bp reads ROBUST and one above about 3.0-4.0 bp
  reads FRAGILE. The level's own SE is about 1.6 bp (R513: 4.91 / 3.03), too wide to decide on, which is why the
  drop decides.

## Pre-mortem ("it misled because…")
1. **Five minutes is coarser than a real order's latency** (seconds). The candle resolution forces it. FRAGILE
   overstates a bot's loss; the bracket above holds the true cost between the cells. One-minute candles would
   narrow it; they are not fetched for this run.
2. **A stale limit can already be marketable.** When the price is through the limit before the order arrives, a
   real limit order executes at once as a taker, at a better price. The rule counts that order only if a later
   candle also goes through, and then charges the maker fill. That is about right for the price and 3 bp generous
   on the fee.
3. **The window.** Prices fell over most of it; buys saved more than sells in R513 (+8.05 against +1.77 bp). The
   drop is reported by side.
4. **The offsets use one half-spread per coin** (R513's snapshot), not the spread at t0.
5. **Seen data.** R513 read this window, and its result is known. Only the latency and placement cells are new.

## Room rules, recorded
The second pre-freeze critic made one call to a messaging tool its prompt forbade. The call was denied and nothing
was sent (its own report).

## Trials
One decided cell: **1 trial.** Program trials 9,785,835 before, 9,785,836 after (`lab/registry.py`,
`program_trials`).

## Inputs (sha256)
```inputs
e39bb7725393a927757119dac488d0c9d420f245205a0aac4f407fc140733920 scripts/run_maker_latency.py
9ef7004b25b1292bc26d2dbea2250fb4dab0f216455a745d361d14d4dc437624 tests/test_maker_latency.py
b86298ff0b2fc4623113f341d6dd6c10ea3236b853a2a4bc69a8c341a595f0b3 scripts/run_passive_kraken.py
521b99044361d6a1e7ce8ac96932999c16777ba10d3d5dc79881e3012049f34b experiments/passive_kraken_v1/PREREG.md
6b70459e27dbea7b67c18bb192c0cc61e967830dd013543666a9e4942ef5089b experiments/passive_kraken_v1/results/report.json
f112acb984dca0fdd03797f435115cfd7f9cc32b93d52fd60573b68e30083e8b experiments/passive_kraken_v1/results/rows.parquet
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
