# Kraken carry cost: 7 bp a leg-side against the measured book, 2027-01-02

The carry engine still charges a flat **7 bp per leg-side** at 1x (`lab/carrylane.py:46`, `lab/carry_sizing.py:26`, `scripts/run_x_sizing.py:44`, `scripts/run_x_sizing_v2.py:55`, `scripts/run_x_shortsel.py:54`, `scripts/post_stress.py:37`). The live Kraken + Hyperliquid journal measured **23 bp on Kraken and 12 bp on Hyperliquid**, fees included (`experiments/xfund_eea_fast/FINDINGS.md:45-46`). Stake stays cash. No order.

## Constants left unchanged

| File | Why it stays |
|---|---|
| `lab/carrylane.py` | Frozen: `scripts/frozen_inputs_check.py --list lab/carrylane.py` holds `12efdca302df` in 22 PREREGs and `fe24ae2a6a21` in 1. |
| `scripts/run_x_shortsel.py` | Frozen: the same check holds `0a655185dd98` in 4 PREREGs. |
| `lab/carry_sizing.py`, `scripts/run_x_sizing.py`, `scripts/run_x_sizing_v2.py`, `scripts/post_stress.py` | Not hashed by a frozen PREREG. Left as they are: 7 bp is R275's shared charge for every venue pair, and 23 bp is Kraken only. One constant cannot hold Kraken 23 and Hyperliquid 12. Tests still pin `7e-4`. |

No constant was changed.

## How a Kraken + Hyperliquid book can be recosted

`lab.xfund.net` is `(gross - cost × legs) / (2 × 20)` (`lab/xfund.py:266-267`). On these books every change of a pair adds two legs, one on each venue, and `results/daily.csv` has even `legs`. Charging 23 bp on half the legs and 12 bp on the other half is the same as a uniform **17.5 bp**. That uses the journal's average, not each coin's book. Gross and legs come from the committed daily files; `data/` was not opened.

The published 1x / 2x / 3x rows (7 / 14 / 21 bp on both legs) were recomputed first and match the FINDINGS.

## Lanes that used 7 bp on a Kraken leg

### R508 `xfund_eea_v1` (Kraken + Hyperliquid)

- Published (`FINDINGS.md:19-21`, `results/report.json`): **+24.28%/yr** at 1x, +22.50 at 2x, +20.73 at 3x; 343 days, 2025-12-08..2026-11-15.
- Recosted from `results/daily.csv` at 17.5 bp: **+21.62%/yr**, 5.92 bp/day. Same window, same 343 days.
- The pass at 7 bp is not the figure at the measured book.

### R511 `xfund_kaster_v1` (Kraken + Aster)

- Published (`FINDINGS.md:16-19`): **+13.46%/yr** at 1x, +11.86 at 2x, +10.25 at 3x; 320 days.
- `results/daily.csv` has gross and legs, so a uniform 7 / 14 / 21 bp replay matches those rows.
- **Not recosted at the measured book.** Aster's leg-side cost is not in `xfund_eea_fast/FINDINGS.md:45-46`. Putting 12 bp on Aster would invent a Hyperliquid measurement.

### R630 `x_dynscreen_v1` (includes Kraken pairs K4)

- PREREG costs 7 / 14 / 21 bp (`PREREG.md:61-62`, `:103`). FINDINGS report K4 at 2x (`FINDINGS.md:46-48`): BAND +1.56, C2 +0.53, C1 −1.89, C3 −3.31, C4 −2.83.
- `results/daily.csv.gz` has 16,129 rows and 2,008 dates and **no pair column**, so a Kraken leg cannot be split from the other venue. **Not recosted.**

### R516 `xfund_listing_v1`

- The decided book is Binance + Hyperliquid at 7 bp a leg (`FINDINGS.md:19-21`: +3.89%/yr on book days). That row has no Kraken leg.
- The Kraken addendum (`FINDINGS.md:86-93`) counts listings and opens no Kraken P&L. **No Kraken figure to recost.**

### R920 `x_krakenhist_v1` (Kraken + Hyperliquid, liquid coins, rebuilt funding)

- Published T1 (`FINDINGS.md:16-20`): +1.09 bp/day / **+4.0%/yr** at 7 bp; +0.62 / +2.2 at 14 bp; +0.14 / +0.5 at 21 bp; 695 days, 2024-01-22..2025-12-16.
- Recosted from `results/daily.csv` on that window at 17.5 bp: **+1.37%/yr**, 0.38 bp/day. Still below cash (FINDINGS: cash 1.13 bp/day).

### R535 `gap_breadth_ext_v1` (four Kraken pairs in the twelve)

- Published Kraken sleeves (`FINDINGS.md:33-36`), 2026-10-01..11-16: kraken+binance +11.4 / +9.1 / +6.8 %/yr at 1x/2x/3x; kraken+gate +14.8 / +13.4 / +12.0; kraken+hyperliquid +7.5 / +5.5 / +3.5; kraken+kucoin +10.1 / +8.4 / +6.8. Sleeve Kraken +10.9%/yr (`FINDINGS.md:24`).
- `results/pair_daily_net_1x.csv` stores only the 1x net. Without daily gross and legs, 23 bp on the Kraken half cannot be applied. Other venues' measured costs are not in the cited FINDINGS. **Not recosted.**

## What this does not say

A recost at the journal average is not a new read and not a stake. Thin Kraken coins in R508 can cost more than 23 bp (`experiments/xfund_eea_v1/FINDINGS.md:84-89`). Frozen PREREGs and their result files stay as they were read.
