# FINDINGS: x_dyn2_v1 (R941), a dynamic strategy against a well-executed fixed trend, and TID13 out of time

- **Status: backward read done, all five decisive hypotheses NULL; T-FWD (decisive) PENDING**, read once on or after
  2027-06-30T01:00Z (`scripts/kiro_forward_reads.py run --lane R941`: R933's `scripts/rev3_fwd.py fetch`, then
  `scripts/run_x_dyn2.py forward`).
- PREREG `d56c97e72cf29409411c916d0a8446f229910682419dfd1839443ee138cd330a`, frozen in `d280cf8f6` with F1020-F1026,
  before any policy statistic on real rows (`prefreeze.json` held only coverage counts, the cohort scale ratio and the
  power from R933's `power.json`). The backward read ran once: `scripts/run_x_dyn2.py backward`, marker
  `results/.read_started` (2026-12-24T15:22Z), outputs `results/backward.json` and `results/backward_weekly.csv`.
  Every number below is from `results/backward.json` unless a line says otherwise.
- **Frozen forward pick: TSMOM_30d** (EXEC). By the PREREG, T-FWD is then the contrast with CASH alone
  (PASS_VS_CASH_ONLY or NULL_VS_CASH_ONLY): the contrast with TSMOM_30d EXEC is identically 0.

## Inputs and checks
- PREREG verified, its 28 pinned files (code, provenance, 12 data files) match (`check_pins`).
- Bounds at read time: B rows with bar_open in [2021-02-02, 2023-08-01): no 2020 row (docs/GATES.md), first hour
  2021-02-02T00:00Z; S rows with bar_open < 2026-09-30T00:00Z. No row at or after 2026-10-01 was read.
- **Second-source check (window S):** TID13 RAW at 2x on R933's weeks 26-164 gives Sharpe 0.9971 and +50.77%/yr,
  against R933's gate 0 (0.997, +50.8%/yr); TID13 minus SM13 RAW +51.0%/yr, NW t 2.35 (R933: +51.0%/yr, t 2.35). The
  RAW mode is R933's accounting, and DYN2V1's cohort path (`cohort_from_panel`) gives R933's input on v2.
- NET minus RAW residual (gross and funding, linear in the weights): 0 to 3 decimals of %/yr in every cell.
- TID13's scored weeks B_tid = 43-129 (87 weeks, 2021-11-30..2023-07-31), from coverage counts; no later week falls
  below 7 valid cohort weeks. B_all = weeks 13-129 (117 weeks).

## Decisive tests (B at 2x; NW t lag 4; Holm over 5 at one-sided 5%)

| hypothesis | contrast | weeks | result | statistic | Holm | verdict |
|---|---|---|---|---|---|---|
| T1 (a) | TID13 - SM13, both RAW | 87 | -34.5%/yr | t -0.95 | no | NULL |
| T1 (b) | TID13 - TREND13, both NET | 87 | +0.5%/yr | t 0.01 | (T1 p 0.83) | |
| T2 TREND_ENS | net Sharpe EXEC - NET | 117 | 0.16 vs -0.03 (+0.20) | LW z 1.02 | no (p 0.15) | NULL |
| T2 TID13 | net Sharpe EXEC - NET | 87 | -0.74 vs -0.86 (+0.12) | LW z 0.53 | no (p 0.30) | NULL |
| T3 DMA | DMA - TREND_ENS, both EXEC | 117 | -21.3%/yr | t -1.01 | no | NULL |
| T3 TID13 | TID13 - TREND_ENS, both EXEC | 87 | -18.0%/yr | t -1.23 | no | NULL |

- **T1: the climber detector does not survive out of time.** On GMX v1 traders of 2021-11..2023-07, TID13 loses at
  every cost and in every mode: RAW 2x -50.9%/yr (Sharpe -0.90), NET -47.9%/yr, EXEC -16.6%/yr (-0.73). It is worse
  than strategy momentum (SM13 RAW -26.3%/yr) and no better than a 13-week trend. Its losses sit in its first five
  weeks (December 2021: -31.5% of capital at 2x RAW) and in 2022 (-53.7%/yr); 2023 is flat (-0.1%/yr).
- **The scale label does not change it.** TID13_SCALED (v1 cohort x 0.3191): RAW 2x -51.2%/yr, EXEC -22.0%/yr; T1 (a)
  -34.8%/yr (t -1.59), T1 (b) +2.6%/yr (t 0.05), T3 -23.4%/yr (t -1.53). The inferred meaning of v1's capital fields
  is not what decides the result.
- **Mechanism (label):** fed by the v1 cohort, TID13's one-side turnover is 649 a year in RAW (157 on S): the style
  weights jump between experts, including the cost-heavy ones. In EXEC it is 277 (66 on S).
- **T2: execution helps a little, not provably.** EXEC raises the net Sharpe of most policies by 0.1-0.2 (TSMOM_30d
  +0.15, z 1.17; TREND_ENS +0.20, z 1.02; DMA -0.12) and divides the drawdowns of the summed path by about 3
  (TREND_ENS 65.5% -> 19.1%, TSMOM_30d 53.0% -> 15.5%, TID13 86.9% -> 30.6%). Because the 20% target is below
  BTC/ETH's volatility, it also shrinks the returns (TSMOM_30d +29.2 -> +12.5%/yr at 2x).
- **T3: no dynamic rule beats the well-executed fixed trend** (DMA -21.3%/yr, TID13 -18.0%/yr against TREND_ENS EXEC).

## NET minus RAW (accounting, B at 2x, %/yr: netting saving + cash on unused capacity)
- TREND_ENS 0.33 + 1.16; SM13 1.07 + 1.67; FS_Q 4.08 + 2.04; TID13 2.46 + 0.63; one-expert policies (BETA_LONG,
  TSMOM_30d, TREND13, DMA) 0 + 0. The saving scales with costs: TID13 1.23 (1x), 3.69 (3x), 0.85 (maker); TREND_ENS
  0.16, 0.49, 0.11. S (2x): TID13 0.91 + 0.46, FS_Q 3.91 + 2.11, TREND_ENS 0.29 + 1.20.

## Labels: every policy on B (2x; B_all, TID13 rows on B_tid)

| policy | mode | Sharpe | %/yr | after tax | max DD % | worst 4 wk % | skew | turnover/yr | BTC beta | vs BETA_LONG EXEC %/yr (t) |
|---|---|---|---|---|---|---|---|---|---|---|
| CASH | all | | +4.1 | +2.8 | 0 | +0.3 | | 0 | 0 | +2.9 (0.21) |
| BETA_LONG | NET | -0.11 | -7.7 | -7.7 | 118.9 | -42.3 | -0.58 | 0 | +1.01 | -8.9 (-0.27) |
| BETA_LONG | EXEC | 0.06 | +1.2 | +0.8 | 36.2 | -13.0 | -0.29 | 1 | +0.29 | 0 |
| TSMOM_30d | NET | 0.45 | +29.2 | +20.1 | 53.0 | -34.2 | +0.51 | 260 | -0.04 | +28.0 (0.71) |
| TSMOM_30d | EXEC | 0.60 | +12.5 | +8.6 | 15.5 | -9.5 | +0.71 | 92 | +0.01 | +11.3 (0.65) |
| TREND_ENS | RAW | -0.06 | -3.3 | -3.3 | 67.3 | -23.5 | +1.57 | 320 | -0.12 | -4.5 (-0.13) |
| TREND_ENS | NET | -0.03 | -1.8 | -1.8 | 65.5 | -23.3 | +1.57 | 316 | -0.12 | -3.0 (-0.09) |
| TREND_ENS | EXEC | 0.16 | +3.3 | +2.2 | 19.1 | -8.9 | +1.74 | 119 | -0.01 | +2.1 (0.11) |
| TREND13 | NET | -0.92 | -66.1 | -66.1 | 187.9 | -49.2 | +0.12 | 9 | -0.03 | -67.3 (-1.41) |
| TREND13 | EXEC | -0.71 | -15.0 | -15.0 | 49.4 | -13.0 | +0.03 | 4 | -0.01 | -16.2 (-0.83) |
| SM13 | RAW | -0.72 | -26.3 | -26.3 | 75.5 | -23.9 | +0.12 | 202 | -0.04 | -27.5 (-1.20) |
| SM13 | EXEC | -0.63 | -10.1 | -10.1 | 33.5 | -13.8 | +0.23 | 98 | -0.01 | -11.3 (-0.72) |
| FS_Q | RAW | -1.62 | -48.9 | -48.9 | 115.2 | -21.0 | +0.32 | 332 | -0.03 | -50.1 (-2.14) |
| FS_Q | EXEC | -1.01 | -18.5 | -18.5 | 43.7 | -14.7 | +0.40 | 136 | -0.01 | -19.8 (-1.03) |
| TID13 | RAW | -0.90 | -50.9 | -50.9 | 90.2 | -32.7 | +0.38 | 649 | -0.07 | -47.0 (-0.98) |
| TID13 | EXEC | -0.73 | -16.6 | -16.6 | 30.6 | -16.3 | +0.56 | 277 | +0.01 | -12.7 (-0.55) |
| DMA | NET | -0.75 | -53.7 | -53.7 | 156.6 | -39.5 | -0.06 | 20 | +0.34 | -54.9 (-1.30) |
| DMA | EXEC | -0.86 | -18.0 | -18.0 | 53.8 | -15.6 | -0.39 | 7 | +0.10 | -19.2 (-1.09) |

- RAW equals NET for one-expert policies (no netting, no idle capital); all 120 cells per window are in the JSON.
- **Costs (Sharpe / %/yr at 1x, 2x, 3x, maker 3.10 bp):** TSMOM_30d EXEC 0.80/+16.8, 0.60/+12.5, 0.40/+8.5,
  0.87/+18.2; TREND_ENS EXEC 0.43/+8.9, 0.16/+3.3, -0.09/-1.9, 0.52/+10.8; TID13 EXEC -0.18/-4.1, -0.73/-16.6,
  -1.19/-28.4, 0.00/+0.1; DMA EXEC about -18%/yr at every cost. T1 (a) stays negative at every cost (-18.7, -34.5,
  -52.0, -6.2%/yr); T3 likewise.
- **Against cash and the Livret A (2x EXEC, B_all):** TSMOM_30d +8.4%/yr above cash (t 0.69, post hoc label, not in
  the PREREG's list), +8.6%/yr after tax against the Livret A's 1.70%; TREND_ENS -0.8%/yr (t -0.06); BETA_LONG
  -2.9%/yr. TSMOM_30d EXEC earns 3.4 bp/day before tax, above the stake bar of 1.52 bp/day, without significance.
- **The pick (frozen rule, B_tid, 2x EXEC net Sharpe):** TSMOM_30d 0.64, TREND_ENS 0.07, BETA_LONG -0.18, SM13 -0.42,
  TREND13 -0.57, FS_Q -0.70, TID13 -0.73, DMA -0.90.

## Window S (R933's weeks 26-164, 2x; labels, contaminated: TID13 was selected there)
- Sharpe and %/yr in RAW / NET / EXEC: TID13 1.00/+50.8, 1.02/+52.1, 1.12/+26.8; TSMOM_30d 0.73/+38.9 (RAW = NET),
  1.03/+25.1 (EXEC); TREND_ENS 0.14/+6.2, 0.17/+7.7, 0.53/+13.0; SM13 -0.01/-0.3, 0.05/+1.7, 0.25/+5.0; DMA -0.27/-15.3
  (RAW = NET), -0.03/-0.6; BETA_LONG 0.43/+24.5, 0.50/+11.9 (EXEC). TID13 EXEC minus BETA_LONG EXEC +14.9%/yr (t 0.79).
- So the detector's edge lives on the window that selected it and is absent on 2021-2023.

## Power (from `prefreeze.json`, dispersion only)
- MDE80 of the annual Sharpe of a difference: 1.88 (117 weeks), 2.19 (87), 3.32 (39). T1 and T3 can see only very
  large edges. The observed T1 and T3 contrasts are negative, so the NULLs do not come from low power alone.

## Forecasts (resolve rows in `registry/forecasts.csv`)
- F1027 resolves F1020 (T1 PASS, p 0.07): 0. F1028 resolves F1021 (T2 TREND_ENS, p 0.12): 0. F1029 resolves F1022
  (T2 TID13, p 0.08): 0. F1030 resolves F1023 (T3 any, p 0.06): 0. F1031 resolves F1025 (pick dynamic, p 0.45): 0,
  TSMOM_30d. F1032 resolves F1026 (T1 (a) sign, p 0.55): 0.
- F1024 (T-FWD PASS, p 0.04) is kept for the forward read; its resolve row is F1033. F1034 is unused and returned.

## First-principles card: did the answers hold?
1. Source: only the slow trend (TSMOM_30d) earns on 2021-2023, and not significantly. Held, weakly.
2. Weak card: confirmed. No dynamic rule adds anything over the plainest trend.
3. Killers: the cohort information did change (v1 traders, 2021-2023): TID13 died out of time. The whipsaw killer
   shows in TREND13 (-66%/yr NET). Held.
4. Capacity: not binding; the binding constraint is cost (TREND_ENS NET goes from +12.5%/yr at 1x to -16.0%/yr at 3x).
5. Worst case: EXEC bounds it (max drawdown of the summed path 15-54% in EXEC against 53-188% in NET). Held.

## Trials
- 257, as frozen (B 108 + 12 scaled, S 108, F 29 still to run). Program trials before this lane: 9,789,401.

## Disclosures
- Summed (not compounded) returns, as R933: drawdowns of the summed path overstate a compounded loss in big moves
  (BETA_LONG NET 118.9%; the dates of its peak and trough were not printed).
- The volatility target levers low-volatility netted mixes up to the 1x-per-leg cap; BASIS holds 0 in 4,284 of
  21,840 backward hours (14 missing spot hours and R933's 720-hour rule).
- DYN2V1 inferred v2's maxCapital and netCapital semantics (net deposits minus withdrawals; the within-week maximum,
  start included) rather than reading GMX's indexer source; the scale label bounds the effect (above).
- DMA's kappa 0.94 is not checked against Koop and Korobilis (2012): no primary copy was readable here.
- The band constant matches Gerhold, Guasoni, Muhle-Karbe and Schachermayer (2014) eq. (2.9) with eps = 2 lambda.
- The B_all comparison of TSMOM_30d against cash is a post hoc label (the PREREG lists the BETA_LONG EXEC contrast).
- Not checked: other cohort definitions, other volatility targets, lags other than 0 hours.
