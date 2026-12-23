# FINDINGS: x_vaultlvr_v1 (R891), HLP and LLP returns against realised variance and liquidations

Gate-0 on seen data (every row before 2026-10-01 00:00 UTC). PREREG frozen at commit 6725d8d15
(sha256 10a03d54...) before any outcome statistic; one run (`scripts/run_x_vaultlvr.py run`, verify() first).
Outputs: `results/summary.json`, `results/panel_llp.csv`, `results/panel_hlp.csv`, `results/deposit_*.csv`,
`results/second_source_liq.csv`, `results/run_log.txt`; post hoc (descriptive, no trial) `results/posthoc.json`
from `scripts/x_vaultlvr_posthoc.py`. Trials 22. Review: `docs/reviews/vault_lvr_20261223.md`.

## Verdict: NULL for both vaults; deposit rule NULL
None of the four primary tests is supported (Holm over four). LLP's slope on variance has the sign opposite to LVR in
every specification, and two robustness fits reach t 2.20 and 2.98. Neither is a decision: the PREREG fixed robustness
fits as non-deciding, and 2.98 is below the 22-trial Bonferroni bar (z 3.06).

| Test (primary, RV = BTC/ETH mean, period FE) | Coefficient | t (larger SE) | Holm p | Result |
|---|---|---|---|---|
| LLP H1: low-liquidation days, b_RV < 0 | +1.56 (coef CI95 -0.86..+3.97; CPMM multiple -12.4) | +1.26 | 0.82 | NOT SUPPORTED |
| LLP H2: b_L > 0 | -3.39 bp/day per sd of log L | -0.56 | 1.00 | NOT SUPPORTED |
| HLP H1: low-liquidation steps, b_RV < 0 | -2.98 (coef CI95 -10.5..+4.5; multiple +23.9) | -0.78 | 1.00 | NOT SUPPORTED |
| HLP H2: b_L > 0 | -0.12 bp/day per sd | -0.02 | 1.00 | NOT SUPPORTED |

LVR prediction for a constant-product pool of the vault's equity: slope -1/8 (multiple 1), about 1.09 bp/day at
LLP's mean BTC/ETH variance (sigma 2.95%/day) and 1.01 on HLP's steps (1.71 / 1.57 on the universe variance).

### All fits (`summary.json` regressions; t uses max(HC1, NW))
| Fit | LLP coef (t) | LLP CPMM multiple, CI95 | HLP coef (t) | HLP multiple, CI95 |
|---|---|---|---|---|
| M1 RV_mkt b_RV | +2.52 (1.81) | -20.1, [-42.0, +1.7] | +0.06 (0.10) | -0.5, [-9.3, +8.4] |
| M1 RV_mkt b_L, bp/day per sd | -3.39 (-0.56) | | -0.12 (-0.02) | |
| M2 RV_mkt low-L b_RV | +1.56 (1.26) | -12.4 | -2.98 (-0.78) | +23.9 |
| M1 RV_univ b_RV | +1.07 (0.75) | -8.6 | +0.79 (1.14) | -6.3 |
| M1 RV_univ b_L | +2.09 (0.27) | | -4.86 (-0.62) | |
| M2 RV_univ low-L b_RV | +1.81 (1.70) | -14.5 | -1.29 (-0.40) | +10.3 |
| No FE, b_RV | +3.15 (2.20) | -25.2 | -0.09 (-0.16) | +0.7 |
| No FE, b_L | -4.22 (-0.70) | | -7.28 (-1.14) | |
| Winsorised 1/99, b_RV | +1.85 (2.98) | -14.8 | +0.15 (0.28) | -1.2 |
| Winsorised, b_L | +0.60 (0.18) | | +0.54 (0.09) | |

- Samples: LLP 622 daily windows 2025-01-16..2026-09-30 (311 low-liquidation), mean 21.2 bp/day, sd 105 bp;
  HLP 97 steps 2023-05-10..2026-09-30 (49 low), mean 13.2 bp/day, sd of the per-day step return 39 bp. The PREREG
  counted 98 windows: the first (2023-05-10 22:45 to 23:45 UTC) starts from account value 0, so its return is
  undefined under `lab.vault_nav.pnl_step_returns` and the frozen runner drops it.
- **What the bounds say.** On LLP the M1 interval excludes a book scale above 1.7 CPMMs: LLP does not lose to variance
  like a large passive maker; net of everything that also scales with variance (spread and fee income, liquidation
  gains), it earns more on volatile days. HLP's interval is wide (-9 to +8 CPMMs). Pure LVR is not identified
  separately: the fee/spread leg that rises with volume and variance is not observed in public vault data.
- **Liquidation proxy.** Kraken's universe liquidation volume (USD) explains nothing in either vault once variance is
  in the fit. The proxy is loose: on 45 first-of-month days its log correlates 0.55 with Binance USD-M liquidations
  (Spearman 0.47; Binance about 8.2x Kraken), and it is not HL's or Lighter's own flow. HLP's liquidator sub-vault is
  not separated in the data held.

## Deposit rule (M1110), real time, 1x, after the 31.4% tax, the 1.00 bp/day drain hazard, against Livret A
Deposit iff the expanding-OLS prediction of next period's return beats 1.679 bp/day pre-tax.

| Vault | Scored periods | Share deposited | Switches | Cost per switch 1x / 2x / 3x | Rule bp/day | Always bp/day (t) | Rule minus always (t) |
|---|---|---|---|---|---|---|---|
| LLP (7-day blocks from 2025-07-24) | 61 | 98% | 2 | 6 / 12 / 18 bp | 1.97 / 1.95 / 1.93 | 2.07 (1.70) | -0.11 (-1.06) / -0.13 (-1.07) / -0.15 (-1.07) |
| HLP (steps from 2023-10-04) | 83 | 89% | 14 | 6 / 12 / 18 bp | 4.08 / 4.03 / 3.97 | 4.71 (2.85) | -0.63 (-1.15) / -0.68 (-1.24) / -0.73 (-1.32) |

- The rule loses to staying in at every cost level: the periods it skipped paid more than the hurdle on average.
  The vault's next-period return is not predictable from this period's variance, liquidations and return.
- Always-deposited, after tax and the expected drain loss, beat Livret A by 2.07 bp/day on LLP (t 1.70) and 4.71 on HLP
  (t 2.85) in these seen windows; HLP's figure carries 2023-2024's large steps. Not a forecast: the vaults review puts
  2026's excess at 1.8-2.0 bp/day before the hazard, and the hazard's sign is not decided (VAULTHAZARD section 4).
- In USD the raw means (LLP 21.2, HLP 13.2 bp/day) are far above the T-bill (1.13) and the stake bar (1.52), and are
  dominated by 2024-2025.

## Post hoc, descriptive (no trial; `results/posthoc.json`): level and tail by BTC/ETH variance tercile
| Vault | Tercile (sigma %/day) | Mean bp/day | sd | 1st percentile | Share of total return |
|---|---|---|---|---|---|
| LLP 2025-26 | low (1.43) / mid (2.43) / high (4.27) | 5.0 / 21.6 / 37.0 | 27 / 70 / 165 | -44 / -126 / -526 | 8% / 34% / 58% |
| LLP 2026 only | low (1.22) / mid (2.18) / high (3.86) | 1.74 / 2.09 / 5.14 | 4.5 / 6.7 / 11.8 | -6.6 / -15.1 / -14.6 | 19% / 23% / 57% |
| HLP 2023-26 steps | low (1.90) / mid (2.64) / high (3.68) | 19.8 / 2.4 / 16.8 | 56 / 20 / 30 | -26 / -31 / -9 | 50% / 6% / 44% |

- **When the premium compresses and reopens (LLP).** LLP's premium compresses on calm days (2026: 1.74 bp/day in the
  low-variance third, about the 1.68 pre-tax hurdle) and reopens on volatile days (5.14). This is the opposite of the
  LVR story. Its dispersion grows with variance (sd ratio 6.0 for a sigma ratio of 3.0 over 2025-26), so the tail is
  a function of market variance: the 1st percentile is -526 bp in the high third against -44 in the low third.
- HLP shows no pattern: its extremes are 2023 steps when it held $1-13M (+3,578 bp, -442 bp) on calm markets.

## Costs, cash and what was not checked
- Costs 1x/2x/3x apply to the deposit rule only (the vault series are the depositor's returns). Always-deposited pays
  no switching cost.
- Not checked: HL's and Lighter's own liquidation flows; HLP's liquidator child vault (seven children in `hlp_meta.json`,
  no history fetched); HLP inside its 14-day steps; LLP's LIT staking cost (R447); the EUR hedge cost; anything at or
  after 2026-10-01. The 2026 tercile pattern is post hoc on 273 days.
- Forecasts: F402 (LLP H1) 0, F403 (H2 any vault) 0, F404 (deposit PASS0) 0; resolved by F405-F407.

## Checks run (on 5a2d0b01c)
- `python -m unittest tests.test_vault_lvr tests.test_doc_indexes tests.test_vault_nav`: 27 OK (15 new KATs: LVR 3.125
  bp/day at sigma 5%/day, slope -1/8 and CPMM multiple, Livret A after-tax hurdle 0.679 and 1.679 with the hazard, HC1
  and Newey-West hand case, overlap weights, Holm, deposit score hand case, real-time predictions, cut-at-read reader).
- Guards: frozen_inputs_check (BASE..HEAD and tree), append_only_check, precommit_guard, catalog/carte `--check`: clean.
- `lab integrity`: 1 error, the baseline SIDECAR_INVALID on `experiments/parting_v1/PREREG.sha256`; 33 warnings, none
  on this lane.
- Fast suite once: 5,093 tests, 3 failures (test_websearch, test_repo_audit_and_five_families, test_100_enhancements)
  and 7 errors (no pytest: test_big_trend, test_big_trend_fwd, test_noise_area, test_squeeze_up, test_rulebook; no
  openssl: test_m090_capture, test_record_m090_content); all baseline classes, none in this diff.
