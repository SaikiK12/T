# PREREG: mechanism_placebo_v1 (R533). Is the funding floor what makes cross-venue carry pay?

Freeze with `lab.prereg.freeze()` before `scripts/run_mechanism_placebo.py run`. Never edited afterwards.

- **Registry id:** R533. **Method:** M566.
- **Family:** carry (attribution; on seen data, so no money rides on it).
- **Owner (single writer):** the Claude session that froze it. `scripts/run_mechanism_placebo.py` is the only writer
  of `experiments/mechanism_placebo_v1/results/`.
- **Date registered (UTC):** 2026-11-30.

## Why
- **The owner, 2026-11-30:** "quand ta un breakthrough tu te poses pas la question sur des anciennes runs". The plan
  is `/root/.claude/plans/snug-hugging-kurzweil.md`, step 1.
- **The lab's story** (`experiments/gap_breadth_v1/FINDINGS.md:47`; `docs/strategies/STRATEGY_BOOK.md` A): "The faille
  is a property of venue design". Floorless venues (Kraken, Bitfinex, Deribit) charge no interest term, so a long
  there against a short on a floor venue (Binance, Gate, Hyperliquid, KuCoin) collects the floor.
- **The record that doubts it** (`experiments/carry_v2_audit_v1/FINDINGS.md:33-39`, v2 engine): books between two
  floor venues survive too:
  - binance+gate +13.42%/yr (t 3.48);
  - gate+hyperliquid +12.09 (t 8.05).

  They used other parameters and windows, so they are not a like-for-like comparison. This round makes one.

## Design (no new data; R525's frozen loader, spec, engine, book and costs)
- **All 21 pairs** of R525's seven venues, with R275's book (L14d, th 5%, K20; the correlation guard) on
  `lab.xfund_v2` at 7 bp a leg (1x):
  - 12 floorless × floor (R525, reproduced: the baseline);
  - 6 floor × floor;
  - 3 floorless × floorless.
- **Common window:** 2025-12-01..2026-09-30. Kraken's books start on 2025-12-01, so every pair is live then. Each
  pair's annual 1x net over that window comes from its daily net series. A pair needs at least 200 days there.
- **Decided statistic, the within-venue contrast C:** for each floorless venue X, take the mean annual net of X's
  pairs with the four floor venues minus the mean of X's pairs with the two other floorless venues. C is the mean of
  the three. This holds X fixed, so "Kraken's thin coins pay" cannot pass for a floor effect.
- **Placebo:** C computed for all 35 ways to label 3 of the 7 venues "floorless". p is the share of labelings with
  C at or above the true C.
- **Verdict:**
  - **PASS (the floor drives it):** C > 0 and p ≤ 2/35, i.e. the true labeling ranks first or second of 35.
  - **Otherwise NULL:** the floor is not what separates paying pairs; the carry is cross-venue funding dispersion.
- **Reported, not decided:**
  - each pair's full-window and common-window statistics;
  - each group's mean on the common window;
  - the reproduction of R525's twelve full-window annual nets, which must match its `results/report.json` within
    0.01 points, or the run is flagged before any reading;
  - the placebo distribution;
  - 2x and 3x.

## Samples counted before the freeze (`run_mechanism_placebo.py check`, no return statistic)
| Pair | Kind | Days | First | Trades |
|---|---|---|---|---|
| kraken+bitfinex | floorless × floorless | 304 | 2025-12-01 | 345 |
| kraken+deribit | floorless × floorless | 304 | 2025-12-01 | 143 |
| bitfinex+deribit | floorless × floorless | 1646 | 2022-03-30 | 604 |
| kraken+{binance, gate, hyperliquid, kucoin} | floorless × floor | 304 each | 2025-12-01 | 212, 210, 206, 212 |
| bitfinex+{binance, gate, hyperliquid, kucoin} | floorless × floor | 2078, 2078, 1225, 2078 | 2021-01-22 / 2023-05-25 | 977, 831, 500, 992 |
| deribit+{binance, gate, hyperliquid, kucoin} | floorless × floor | 1646, 1646, 1225, 1646 | 2022-03-30 / 2023-05-25 | 665, 684, 519, 752 |
| binance+gate, binance+kucoin, gate+kucoin | floor × floor | 2078 each | 2021-01-22 | 1316, 1175, 1136 |
| binance+hyperliquid, gate+hyperliquid, hyperliquid+kucoin | floor × floor | 1225 each | 2023-05-25 | 587, 590, 583 |

## Power and forecast (written before the run)
- **Expected size if the floor drives it:**
  - the floor is about 10.95%/yr on the short leg when premiums are near 0;
  - the rule picks the widest gaps, so a mixed pair should earn several points more than a same-design pair on the
    same venue;
  - C of +5 to +15 points is the design-gap prediction.
- **Expected size if dispersion drives it:** C near 0; the true labeling ranks anywhere.
- **Resolution:** 35 labelings, so the smallest p is 1/35 ≈ 0.029. The test can only flag an effect that beats
  33 of 34 alternative labelings.
- **Weak points:** only three floorless × floorless pairs, and the common window is ten months.
- **Base rate:** carry 62% of decided (`scripts/base_rates.py`). This is attribution, not a pass/fail on money.
- **My prior that the floor is the main driver, π = 0.4:**
  - for it: the mechanism is simple;
  - against it: floor × floor books earn +12-18%/yr in R437.
- **Power at the design-gap size:** about 0.6, given the coarse placebo and three same-design pairs per venue.
- **P(PASS) ≈ 0.4 × 0.6 + 0.6 × 0.06 ≈ 0.28.**

## Pre-mortem ("it failed because…")
1. The floorless × floorless pairs share few coins, so they trade rarely and their means are noisy. Accepted:
   report trades and days per pair.
2. Ten months is short. Accepted: the full windows are reported too.
3. Kraken's coins are thin, so its pairs with Bitfinex and Deribit may hold few names. That makes "same design" a
   test of overlap, not of design. Accepted, and reported.
4. Thirty-five labelings give coarse p-values. That is a fixed property of seven venues.
5. R525's reproduction fails under the pinned pandas 2.2.3 stack (the venv drifted, L068). The run then stops
   before any reading.

## Input hashes (checked at run)
| path | sha256 |
|---|---|
| `scripts/run_mechanism_placebo.py` | 533071ef001d0e35e9ffde606e89ad528ce187a5194660aeff75312d5913f78a |
| `tests/test_mechanism_placebo.py` | 099d076fa1abe31b6c4f013c7b84d92e09377c0afeb59fa9d45e13dcdb836e6d |
| `scripts/run_gap_breadth.py` | 501c0286dbb28bd0adc519c3c9e953c68d1cdd872d7a34c001a9dcc83494b27b |
| `scripts/run_carry_v2_audit.py` | 1ba92fe3df40a0eac920e47c69ac4b7b9024750d4ba13f94edcfbe8f4550b7e5 |
| `scripts/run_xfund_bfx.py` | 62c1c214856c80b5006527824778815069cf341b740bb5d48c4d646364d30b79 |
| `lab/xfund.py` | d34e99a05241899543feacc4f443a0115dfd779c61f134b9880e241101dafe1d |
| `lab/xfund_v2.py` | fa85ef56885a1d6736dd92e73f8bce44e97ce9ee001739526caef86ae1ba62cd |
| `lab/stats.py` | bc323ae56d57077dcace41ea9e0af02dfc03c0d954cf7eb736979350a537ca34 |
| `experiments/gap_breadth_v1/spec.toml` | fec0e888ef64efa4547fade7f5b2015f5503f708687ad83d9ba818b3ad6617a6 |
| `experiments/gap_breadth_v1/symbols.csv` | 74494ecaa77f7aa5db6b63afa562e3c044a7388cc74d8c8c47c547d3dbd1f9d9 |
| `experiments/gap_breadth_v1/results/report.json` | 53d6223728e5f4ae75e8e46f5bb0bb42b5968dcd27d7fc66e9e9d3fc5a911123 |
