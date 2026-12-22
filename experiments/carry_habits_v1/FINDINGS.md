# R568 carry_habits_v1: NULL and NO. The habits that explained R565 do nothing on 659 other coins

Run once on 2026-12-22, 07:21 UTC (`results/`), frozen in commit 8f10e3847. Binance + Gate (659 coins), Binance + KuCoin and
Gate + KuCoin (454), 2,078 days, 69 months. F546 (PASS, 0.37) no; F547 (COUNTS, 0.40) no.

| bp of capital a day | mean | t by month (needs 2.00) | |
|---|---:|---:|---|
| **T1: habits minus fixed, 20 slots, 2x costs** | **−0.14** | **−0.24** | NULL |
| T1 without the four days below | +0.02 | 0.12 | |
| **T2: habits, 5 slots minus 20, 3x costs** | **+0.54** | **0.86** | NO, above 0 on two pairs of three |
| Reported: fixed rule, 5 slots minus 20, 3x | +1.24 | 3.48 | above 0 on all three pairs |

By year T1 is +0.3, −0.1, −0.1, +0.2, **−3.5 (2025), +3.3 (2026)**; one coin makes each of the last two.

## The yield (2x costs; the bill pays 1.21)
| Book | net | sd a day | skew | days above 0 | worst month | without the four days |
|---|---:|---:|---:|---:|---:|---:|
| Fixed, 20 slots | 2.58 | 17.3 | 22.3 | 62% | −90 | 2.15 |
| Fixed, 5 slots | 3.88 | 24.3 | 9.9 | 60% | −137 | 3.54 |
| Habits, 20 slots | 2.45 | 19.8 | 25.1 | 64% | −169 | 2.17 |
| Habits, 5 slots | 3.03 | 24.4 | 8.0 | 60% | −314 | not computed |

## Why (read after the verdict)
- **The saving was there and was eaten.** The habits trade a third less (1.3 legs a day against 2.0) and collect the same funding
  (3.20 against 3.22), but their price legs cost 0.34 more: held longer, a pair meets more breaks (39 blowouts against 30).
  Reasons 1 and 4 of the pre-mortem.
- **Four days are not money a holder would have had.** 30 April 2025, ALPACA: Binance's last hours before delisting ran from 0.20 to
  1.19, then printed 1.19 with no trade; Gate ended the day at 0.56. The engine books Binance's last print, not its settlement
  price: +72,000 bp of one leg for the fixed book, −25,000 for the habits. FUN: Gate printed nothing after 11 January 2026 and came
  back on the 15th 40 times higher while Binance had not moved, so another contract under the same name; the habits are
  credited +89,000 bp. 7 and 8 November 2025, AIA: not checked in the raw files. They cancel in T1, but they lift every level
  above: the fixed book's 2.58 is 2.15 without them.
- **Slots:** five beat twenty again under the fixed rule, on coins R565 did not hold; R275 had already seen it here.

## What it closes, and what it leaves
- Closed: one hand-set rule for every coin (0.3, 7, −3), on these three pairs. Not closed: the fast mean on Kraken, where all of R565's
  large gain sits (+1.86) and which no fresh coin can test. Only unread months can: R569.
- R565's PASS stands as recorded, but its general part (+0.23, t 2.1) now has a neighbour at zero. Nothing in the live or paper
  rules changes.

## What could invalidate it
- The same calendar as R565; three pairs that share venues, so 69 months are fewer than they look.
- The common engine books a settled or swapped contract at its last print (`lab/xfund_v2.py`, `interval`). Checked the same day on
  the lab's main coin list with the fixed rule at 2x: trades whose legs parted by more than half take 0.17 bp a day from Binance + Gate (LUNA,
  WAVES: losses) and there are none on Binance + Hyperliquid or Kraken + Hyperliquid. The fault lifts small-coin books only: this
  lane, and R275's Binance + Gate levels, which hold these coins.
- A critic reproduced T1, T2, the slots line and the figures without the four days; it corrected the ALPACA and FUN sentences.
- KuCoin has 420 coins with rows, not 454: 34 files are empty.
