# FINDINGS: x_hedgemap_v1 (R868), the hedge-venue map out of time

PREREG `PREREG.md` sha256 5988da5aa0d90cf6e26a406e083ba93e17dd2b10a1f7532968a676cf814306b9, frozen in commit
e0152b43d after power and before any out-of-time funding statistic; one read (`results/.read_started`), outputs in
`results/decision.json`, `results/offsets_daily.csv.gz`, `results/t2_daily.csv.gz`, `results/t2_trades.csv.gz`,
`results/t2_inputs.csv` (sha256 of every per-symbol file read). Out of time (OOS) = 2023-06-01..2025-11-30;
2026-01..09 is in-sample and shown apart. All rows before 2026-10-01, filtered at read time. Trials 35.

**Verdict: the hedge-venue reading is falsified, and the fixed direction loses money.** The raw staked-minus-unstaked
offset replicates on Hyperliquid (T1 `REPLICATED`), but it is just as negative on every large CEX. That makes it a
composition effect: Kraken stakes large caps, and large caps pay less funding than the median coin. Once each coin's
cross-venue median is removed (T1b), HL's funding on staked coins sits *above* the other venues (+0.81 bp/day,
t +3.65), so HL is not where hedgers push funding down. The long-HL / short-X book on staked coins loses against
R275 (T2 `HARM0`) and loses on its own (M1262's falsifier is met).

## T1, the map (decisive): staked minus unstaked same-day funding, bp/day, month-clustered t

| Venue | OOS mean (t, months) | 2026 in-sample | T1b venue-relative OOS (t) | T1b 2026 |
|---|---|---|---|---|
| Lighter | -2.72 (-3.35, 11) | -1.61 | -1.96 (-2.26) | +0.15 |
| Binance | -2.42 (-6.67, 30) | -3.64 | -0.40 (-4.91) | +0.44 |
| Gate | -1.61 (-4.25, 30) | -4.33 | +0.37 (+4.01) | +0.10 |
| KuCoin | -1.50 (-4.98, 30) | -3.59 | -0.12 (-0.82) | -0.57 |
| OKX | -1.29 (-10.40, 30) | -3.84 | -0.21 (-3.21) | -0.73 |
| **Hyperliquid** | **-0.95 (-2.76, 30)** | -2.11 | **+0.81 (+3.65)** | +0.03 |
| dYdX | +1.69 (+3.33, 26) | +0.20 | +2.23 (+5.98) | +1.24 |
| Deribit | +1.78 (+1.65, 15) | +0.35 | +1.16 (+1.43) | +0.93 |
| MEXC (5 months, not ranked) | -2.89 (-1.98) | -3.58 | +0.08 (+0.16) | +0.52 |
| Kraken (no OOS rows) | – | -0.52 (-0.64) | – | +1.30 (+2.27) |

- T1 decision on HL: mean -0.95 bp/day, t -2.76, so `REPLICATED`. But HL ranks 6th of 8, not first; Lighter and
  Binance are the most negative.
- **T1b, the specificity test:** HL +0.81 (t +3.65), so not `HL_SPECIFIC`; it has the wrong sign for the reading.
  The venues where staked coins are cheapest relative to the same coin elsewhere are Lighter (11 months, few coins),
  Binance (-0.40) and OKX (-0.21).
- T1c, on-chain proof-of-stake proxy in place of Kraken's list: the same pattern. HL -0.92 (t -2.00), Binance -2.14,
  Gate -1.46, OKX -1.12, KuCoin -0.82, Lighter -1.61, dYdX +2.46.
- T1d, slope of staked coin-month offsets on Kraken's posted flexible rate (OOS): HL -0.02 (SE 0.44, t -0.04;
  R872 found -0.69 in 2026). OKX -0.57 (t -3.31), KuCoin -0.47 (t -2.54), dYdX -0.46 (t -1.83), Binance +0.02,
  Gate +0.10, MEXC +1.24 (t +3.65). There is no consistent yield dose-response.

## T3, did the hedge venue migrate? (descriptive; `decision.json` T3)
The most negative venue by half-year, on the T1b (venue-relative) offsets:
- 2023H1 Binance, 2023H2 Deribit (sparse), 2024H1 Binance, 2024H2 Binance, 2025H1 Lighter (its first months),
  2025H2 Binance;
- in-sample: 2026H1 OKX, 2026H2 Binance.

HL's relative offset went +1.32 (2023H2), +0.82, +0.81, +0.05 (2025H1), +0.50 (2025H2), then -0.13 and +0.35 in
2026. That is a convergence toward the other venues, not a migration of hedgers onto HL. On the raw offsets, Binance
is the most negative in four of six OOS half-years.

## T2, the structural direction rule (money): FIX long HL / short X vs R275 on the same staked coins

Costs 7/14/21 bp per leg side; per unit of capital at K 20 (R275's normalization). FIX "deployed" is per capital
actually held (2 legs x held pairs). DTB3 T-bill mean over the OOS days: 1.33 bp/day.

| Pair (OOS) | FIX - R275 1x / 2x / 3x (t at 2x) | FIX deployed 2x (t) | FIX funding deployed | R275 own 2x | Pairs held FIX / R275 |
|---|---|---|---|---|---|
| **Binance + HL (decides)** | -1.60 / **-1.48** / -1.36 (-4.23) | **-1.90 (-3.58)** | -1.85 | +0.49 (t +3.13) | 10.1 / 6.9 |
| OKX + HL | -1.39 / -1.28 / -1.18 (-4.36) | -2.08 (-4.27) | -2.05 | +0.40 | 8.2 / 5.7 |
| Gate + HL | -1.54 / -1.40 / -1.26 (-3.36) | -1.80 (-3.01) | -1.75 | +0.49 | 10.1 / 6.5 |

- Decision: `HARM0` (FIX - R275 at 2x -1.48 bp/day, t -4.23). By year at 2x: 2023 -1.59, 2024 -2.00, 2025 -0.85.
- M1262's falsifier is met: FIX's own net at 2x is -1.90 per deployed capital. The loss is the funding itself
  (-1.85): on staked coins, HL funding sat *above* Binance/OKX/Gate out of time. That matches T1b.
- FIX trades little (0.04 legs a day against R275's 0.73; exits: 20 end, 2 unstaked, 1 dead). So the rule does avoid
  entry costs, but it holds the wrong side.
- In-sample 2026 at 2x: Binance -0.31 (t -1.67), OKX -0.10, Gate -0.24. Kraken + HL (the briefed pair, 2026 only):
  FIX - R275 -0.30 (t -1.95), FIX deployed -0.44 (t -3.07), FIX funding -0.37. Long HL / short Kraken on staked
  coins also lost in 2026, the very period that suggested it.
- R275 on staked coins made +0.49 bp/day of capital at 2x OOS on Binance + HL (t 3.13). That is below the T-bill
  (1.33) and below the stake bar (1.52).

## Data checks
- Treatment seam: 2025-09-01 (CMS records) vs 2025-10-05 (STAKEHEDGE's Earn state): 20 coins in both, BTC and BNB
  added (`treatment_seam_check.json`).
- Second source (`check_second_source.json`): SOL 2024-07, panel vs Hyperliquid fundingHistory (21 days, corr 0.944,
  means 3.96 vs 3.72 bp/day) and vs Binance's data.binance.vision archive (31 days, corr 0.908, 1.91 vs 1.88).
  Not checked: other coins, venues or months.

## Limits (say plainly)
- **No Kraken leg out of time.** The pool's Kraken funding starts 2025-12-17 (API limit; BLOCK on the board), so the
  briefed long-HL / short-Kraken book is in-sample only. Charts v1 1h mark and spot candles do go back to 2024, so a
  reconstruction calibrated on the 2025-12..2026-09 overlap is possible (not done).
- Venue listings are current survivors. No yields for the on-chain proxy. No Bybit in the panel.
- The PREREG discloses what was seen before the freeze: 2026 dry-run numbers, and pre-2025-12 rows loaded and
  discarded by the engine in the power step.
- No forecast was written before the read, so F498-F499 (and F392-F395) are returned unused. A probability written
  after the outcome would bias the Brier record.

Read against `registry.program_trials()` = 9,787,194 (after R868): no edge is claimed here. Every t above that
is large either falsifies the reading or measures a loss.

## What it changes
- R872 T3's "HL hedgers eat the yield" is the large-cap composition effect seen on every CEX, not HL-specific.
- For the carry: do not fix the direction long HL / short CEX on staked coins. The trailing-mean rule stays the
  better of the two, and on these coins it is still below cash.
