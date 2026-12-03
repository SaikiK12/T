# PREREG: pick_costs_v1 (R542). What does a taker pay today, per leg-side, on the coins R541's picks and R275's best book traded, against the cost that would have zeroed their net?

- **Registry id:** R542
- **Family:** carry (`registry/lane_families.csv`). A measurement lane: **0 trials**.
- **Origin:**
  - R541's FINDINGS (`experiments/carry_reselect_v1/FINDINGS.md`): "Which coins the picks trade was not measured", and
    at 3x cost the pick's t is 1.89. The chain page names it the cheapest decisive observation for R541
    (`docs/reviews/reading_chain_20261203.md`, section 6, "Step 2, the scale").
  - The owner, 2026-12-03 12:07 UTC: "Continue tes lecture ou autre et fait tes suite si nécessaire tes obliger de
    taffer en parallèle et de faire ça bien".
- **Code:** `scripts/run_pick_costs.py`. Tests: `tests/test_pick_costs.py` (12 OK before the freeze).
- **Critic before the freeze:** `docs/reviews/room_20261203/critic_r542_prereg.md` (22 rows). Applied: 1-6, 8-22;
  row 7 in part (a coin bootstrap is reported; passes are spread over three hours, not over days).
- **Run:** `coins` (done before the freeze), then `fetch --pass 1`, `--pass 2`, `--pass 3`. The script refuses a pass
  under 90 minutes after another, or a third pass under 180 minutes after the first. Then `run`, once (it refuses a
  second run).

## What is already known (numbers quoted, not re-estimated)
- **The books' turnover and the cost that zeroes them.** They come from R541's engine daily rows at 1x
  (`experiments/carry_reselect_v1/cache/engine/daily.csv`; `net = (gross − cost × legs) / 2K`,
  `engine/src/spread.rs:415`). This is my arithmetic on those rows, the same day, before this PREREG, and the
  critic recomputed it to rounding:

  | Book | Hold years | Gross %/yr | Leg-sides a year per unit of capital | Break-even bp a leg-side | Cash level bp | Per year (break-even / cash) |
  |---|---|---|---|---|---|---|
  | NW picks on gate+hyperliquid (NW_GH) | 2024, 2025 | 16.08 | 52.1 | **30.9** | **23.0** | 2024 27.0 / 21.1; 2025 39.1 / 26.8 |
  | R275's best book, gate+hyperliquid L14d th5% K20 (R275_BEST) | 2024-2026 | 9.12 | 19.0 | 47.9 | 26.2 | 2024 73.4 / 46.1; 2025 31.6 / 11.5; 2026 44.5 / 26.0 |
  | NW pick 2026, binance+hyperliquid (reported only) | 2026 | 23.67 | 40.6 | 58.4 | 48.2 | — |

  - **Cash level.** The cost per leg-side that leaves the lab's 4.13%/yr USD bill hurdle (`scripts/run_carryhurdle.py:9,53`).
    It is a dollar rate; the owner's euro cash earns less.
  - **Check.** NW 2024's 1x net is 19.00 − 0.0007 × 70.47 = 14.07%/yr, as the engine's own net column gives; at 2x it
    is 9.13%, as R541's 2024 pick (+9.14).
- **Shrunk thresholds.** These apply R541's measured decay to the gross before dividing:

  | Book | Shrink | Break-even | Cash level |
  |---|---|---|---|
  | NW_GH | 0.556 | 17.2 | 9.2 |
  | R275_BEST | 0.48 (its own fixed rule) | 23.0 | **1.3** |

  - **Which set each book reads.** NW_GH's gross is already out of sample for the choice (each year's book was
    picked from earlier years), so its verdict reads the as-measured thresholds, and the shrunk set is a stress.
  - R275_BEST's gross is in sample for R275's choice, so its verdict reads the shrunk set.
  - **Written before any snapshot:** R275_BEST's shrunk cash level (1.3 bp) is below the taker fees alone (4.5-7.5
    bp). It cannot reach CLEARS_CASH. The measurement decides only between CLEARS_ZERO and FAILS.
- **The coins.**
  - NW_GH entered 190 trades on 56 coins (2024) and 50 coins (2025); 106 entries in 2024 with K = 3, at a median hold
    of 6 days.
  - R275_BEST entered 514 trades.
  - Most coins are mid- and small-cap alts, but large caps appear too: BTC, ETH, SOL, BNB, XRP and DOGE make 4
    NW_GH entries and 9 R275_BEST entries.
  - `coins.csv` (355 coin-venue legs: Gate 177, Hyperliquid 178) and `entries.csv` (with entry and exit dates and the
    forced flag) are written by the `coins` command before the freeze.
- **Measured costs held:**
  - R498, thin Gate contracts hedged on Binance at $5k: 141.8 bp a pair by taker (one crossing per venue, about 71 a
    leg-side) and 34.9 by resting the Gate leg (`experiments/gatefill_fwd/FINDINGS.md:18-19,27-28`). R498's contracts
    were chosen thinner by another rule (R390's C14).
  - Kraken thin buckets: about 15-20 bp a leg-side with fees at a $1,000 order, the lab's usual book-walk size
    (`docs/reviews/recost_20261130.md:8`).
  - Gate, Hyperliquid and Binance alt books for these coins are not measured in any held file (`recost_20261130.md`).
- **Binance.** Its futures API answers HTTP 451 from this host (checked 2026-12-03). NW_2026_HL's cost is its
  Hyperliquid leg only: a one-leg figure, not a lower bound of the pair.

## Design (frozen)
- **Snapshot.** For every coin-venue leg in `coins.csv`, take Gate's USDT-perp order book (50 levels; sizes × the
  contract's `quanto_multiplier`) and Hyperliquid's `l2Book`.
  - A leg whose contract is gone or delisting today is recorded as missing.
  - The pass is refused, with nothing saved, if a venue's contract list fails, or if more than 5% of book calls fail.
- **Leg cost per pass.** The mean of the buy and sell walk costs of one order of $N against the mid, plus the taker
  fee.
  - Fees: Gate 7.5 bp (the contract field; its 5 bp announcement figure is reported), Hyperliquid 4.5 bp (tier 0,
    `research/intake/fee_map_20261116_venues.csv:7,14`).
  - Past the shown depth, the remainder is priced at the worst shown price plus 50 bp.
- **Coin cost.** The median of its valid passes. A leg valid in fewer than two passes counts as missing.
- **Entry cost.** The mean of the entry's two legs' costs; an entry trades four equal leg-sides.
  - An entry with a missing leg is imputed at the 90th percentile of that venue's measured leg costs. This number
    decides.
  - The survivors-only mean is also reported.
  - Book cost: the mean over the book's entries in its hold years.
  - The 90% interval comes from resampling coins (2,000 draws, seed 542).
- **Primary size: $250 per order.** A €2,000 stake (about $2,300 at an assumed 1.15) at leverage 1 puts
  stake / (2K) on each leg: about $380 at K = 3, $230 at K = 5, $58 at K = 20. $1,000 and $5,000 are reported as
  capacity.

## Reading rule (frozen)
At $250, with the threshold set named above (NW_GH: as measured; R275_BEST: shrunk):

| Verdict | Condition |
|---|---|
| **CLEARS_CASH** | imputed book cost < the cash level |
| **CLEARS_ZERO** | between the cash level and the break-even |
| **FAILS** | imputed book cost ≥ the break-even |
| **UNMEASURABLE** | more than half the book's entries have a missing leg |

Reported, not decided:
- the other threshold set;
- each year's cost against that year's thresholds;
- $1,000 and $5,000;
- Gate at 5 bp;
- the survivors-only mean and the coin-bootstrap interval;
- NW_2026_HL.

**What a verdict allows.**
- **CLEARS_CASH for NW_GH.** The yearly re-choice's out-of-sample gross, paid at today's taker cost for these coins at
  the stake's leg size, beats the bill.
  - It does not say the rule will pay forward: the menu was chosen with hindsight, the data are seen, and 2026 carries
    43%.
  - It does not cover Binance legs, sizes above the stake, costs at forced exits in a stress, or what 2024-25 books
    cost.
  - It allows registering a forward paper lane of the re-choice rule. It allows nothing with money.
- **FAILS.** The re-choice cannot be traded by taker on today's books. Only a resting Gate leg could rescue it, and
  that route's margin is the fill-rate question MK1 (`docs/reviews/open_questions.md`).

## Forecast (Ioannidis), written before any snapshot
- **Prior from the data in hand.** No base rate fits a cost measurement. R498's thin Gate legs ran about 71 bp a
  leg-side at $5k, but those contracts were chosen thin. At $250 on these coins I expect half-spreads of 2-12 bp,
  little walk, and fees averaging 6 bp: 8-20 bp a leg-side (assumed range).
- **Forecasts:**
  - P(NW_GH CLEARS_CASH) = 0.55;
  - P(NW_GH FAILS) = 0.15;
  - P(R275_BEST CLEARS_ZERO) = 0.75; P(R275_BEST FAILS) = 0.25 (CLEARS_CASH is impossible).
- **Noise.** There is no sampling test. The noise is snapshot to snapshot, taken down by the median of three passes.
  The effective sample is the coins (96 for NW_GH, 173 for R275_BEST, not the entries), and the coin bootstrap
  reports it.

## Pre-mortem ("it misled because…")
1. **Today's books are not 2024's.** Coins that were hot then are quiet now, or the reverse. The verdict is about
   trading these coins today. The 2024-25 costs stay unmeasured.
2. **Survivors.** Delisted coins were likely the thinnest. Imputing their legs at the venue's 90th percentile is the
   decision. The survivors-only mean shows the flattery.
3. **The hour.** Three passes over three hours of one day cover one part of the trading day. The FINDINGS gives their
   hours.
4. **Size.** $250 suits the €2,000 stake. A larger stake pays more, and $1,000 and $5,000 show how much.
5. **Fees.** Gate decides at 7.5 bp; 5 bp is reported.

## What could invalidate it
- A coin mapped to the wrong contract (the same ticker is not proof of the same coin). `lab.venues` maps names. The
  FINDINGS lists every coin whose Gate and Hyperliquid mids, in Binance units, differ by more than 5%.

## Inputs (sha256)
```inputs
c700c14250d315eb45620013fd7ea314665e632a04100cf8fd1fa3f43fc1f7c7 scripts/run_pick_costs.py
3b2d6d450d4deb921c6b5938e8c65e803103ea5549f957ba2c229c321928a95f tests/test_pick_costs.py
588ec505e6d0748cbb06967e21d41e60acdb9f50595d22e133dc6f4defc4b643 experiments/pick_costs_v1/coins.csv
a0d70bcba8dfa10f9a5363ebb58ab02e14ef50e63c0ba5c78f66b80b1aca4159 experiments/pick_costs_v1/entries.csv
ff6d80e23b337ee3c26ae44c718ba5893fb8e988fd23753631ddedd28b03e820 lab/venues.py
3eb47ec2ae78a6531a71f4f564ceac71987d1616097c50cdd8d2913009bd5dba scripts/run_clockflow.py
3574d23d3218e86f32305e670c492091bc2d6aa65d2e8a72675be3971b66c508 lab/prereg.py
```
