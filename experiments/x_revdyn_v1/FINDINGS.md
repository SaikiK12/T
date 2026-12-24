# FINDINGS: x_revdyn_v1 (R933), a weekly switch to the decoded strategy that is currently working

- **Status: gate 0 done; T-FWD (decisive) PENDING**, read once on or after 2027-06-30T01:00Z by
  `scripts/rev3_fwd.py fetch`, then the frame check `scripts/rev3_fwd_check.py`, then `scripts/rev3_fwd.py read`.
  Gate 0 decides nothing alone.
- PREREG `f0b8d8c87ea4579adb59fca26aadd0a95d4dfa1dba13517a8b35aea66a2568c4`, frozen in `7b3e503d7` with F990-F994.
  Gate 0 ran once: `scripts/run_x_revdyn.py gate0`, marker `results/.gate0_started` (2026-12-24T05:16Z), outputs
  `results/gate0.json` and `results/gate0_weekly.csv`. Every number below is from `results/gate0.json`.
- **Frozen choice for the forward read:** `selected` = **TID13**, `best_static_forward` = **TSMOM_30d**.

## Résumé pour le propriétaire
- **L'idée testée :** chaque semaine, regarder quel style de stratégie suivent les comptes GMX qui sont en train de
  monter (le top 1 % sur 13 semaines), et mettre l'argent sur ce style. On compare avec des règles plus simples
  (suivre la stratégie qui a le plus gagné récemment, ou une règle d'apprentissage classique), avec la meilleure
  stratégie fixe, et avec le cash.
- **Sur le passé (2024-01..2026-09, 139 semaines, frais doublés) :** la version "regarder les grimpeurs" sur 13
  semaines (TID13) est la meilleure des 6 règles : Sharpe 1,0, environ +51 %/an avant impôt (+35 % après la flat
  tax). Suivre simplement la stratégie qui a le plus gagné ne rapporte rien (Sharpe 0,0). L'écart entre les deux
  est net (t 2,35). Regarder les grimpeurs semble donc dire quelque chose sur le régime de marché, au-delà des
  rendements des stratégies elles-mêmes.
- **Mais ce n'est pas encore une preuve.** Ces années ont déjà été vues, et le meilleur de 6 essais paraît toujours
  bon. Sur 2025-2026 seul, TID13 fait +30 %/an à frais doublés, mais l'écart avec le cash n'est pas sûr (t 0,55), et
  l'écart avec la meilleure stratégie fixe non plus (t 0,65). C'est trop variable pour conclure.
- **La vraie réponse viendra du test sur l'avenir**, sur 2026-10-01..2027-06-29, lu une seule fois à partir du
  30 juin 2027. Il faut alors battre la stratégie fixe TSMOM_30d et le cash avec un t d'au moins 2 chacun. Ce test
  ne verra qu'un avantage très grand (Sharpe annuel d'environ 3,3) ; un résultat nul sera donc peu informatif.
- **Ce que ça change pour vous :** rien pour l'instant. Pas d'argent réel avant le résultat de 2027, et seulement
  si les contrôles du propriétaire passent. Votre argent reste en cash.

## Inputs and checks
- PREREG verified (`lab.prereg.verify`), its 12 pinned files match, the 4 held files match
  `docs/provenance/rev3_gmx_20261224.json` (`rev3_fwd.check_held`).
- Expert costs are linear in the cost multiplier (largest |net_c - (net_1 - (c - 1) cost_1)| over c = 2, 3:
  4.4e-16), so the GMX-fee label uses net_1 - (c - 1) cost_1 with c = 6 / 4.5.
- Trader-informed detector: the cohort is the held trailing 13-week top 1% (`cohorts/top1pct_membership.parquet`,
  808 accounts); 152 of the 164 decision weeks have a cohort return for the last week.

## Gate 0 at 2x costs (the selection cost), net of the experts' costs and the switching costs

| variant | pooled 26-164 Sharpe | pooled %/yr | pre 26-60 %/yr (Sharpe) | formation 61-112 %/yr (Sharpe) | evaluation 113-164 %/yr (Sharpe) |
|---|---|---|---|---|---|
| SM4 | -0.17 | -7.1 | -23.7 (-0.54) | -8.2 (-0.20) | +5.2 (0.13) |
| SM13 | -0.01 | -0.3 | -24.2 (-0.56) | +1.7 (0.05) | +13.8 (0.44) |
| FS_Q | -0.91 | -26.0 | -20.6 (-0.59) | -31.5 (-1.09) | -24.1 (-1.02) |
| FS_M | -1.75 | -41.5 | -47.1 (-1.67) | -41.5 (-1.79) | -37.7 (-1.78) |
| **TID13** | **1.00** | **+50.8** | +72.2 (1.29) | +57.1 (1.15) | +30.0 (0.60) |
| TID26 | 0.85 | +44.3 | +89.1 (1.54) | +56.4 (1.12) | +1.9 (0.04) |
| EW (benchmark) | -5.70 | -68.5 | -55.1 | -69.9 | -76.2 |
| CASH | | +4.1 | +4.1 | +4.1 | +4.1 |
| BEST_STATIC (chosen before the window) | | | none | BETA_LONG +63.5 (1.13) | BETA_LONG -26.3 (-0.49) |

- **Selection (frozen rule):** the highest pooled 2x Sharpe is TID13 (0.997), then TID26 (0.848); no tie. The best
  static non-cash expert on weeks 26-164 at 2x is TSMOM_30d (Sharpe 0.73, +38.9%/yr); BETA_LONG 0.43, BREAKOUT_20d
  0.40. `gate0.json` holds `selected: TID13` and `best_static_forward: TSMOM_30d`.
- **Differences of the selected variant, 2x, NW t (lag 4):**
  - pre: vs CASH +68.1%/yr (t 1.01), vs EW t 2.03; BTC beta 0.01.
  - formation: vs BEST_STATIC (BETA_LONG) -6.4%/yr (t -0.09), vs CASH +53.0%/yr (t 1.10), vs EW t 2.95.
  - evaluation: vs BEST_STATIC (BETA_LONG) **+56.3%/yr (t 0.65)**, vs CASH +25.9%/yr (t 0.55), vs EW t 2.43; BTC beta
    -0.27; switching turnover 23 a year, switching cost 2.1%/yr.
- After tax (x 0.686 on a positive year): TID13 pooled +34.8%/yr, evaluation +20.6%/yr, against Livret A's 1.70%/yr.
  No difference with cash or the best static expert reaches t 2 inside a single window.
- **Key contrast (label): best TID (TID13) minus best SM (SM13), pooled weeks 26-164 at 2x: +51.0%/yr, NW t 2.35**
  (139 weeks). The style mix of the cohort in expansion carried information about which experts would pay next
  week that the experts' own trailing returns (strategy momentum) did not. This is the best of 2 TID against the
  best of 2 SM variants, on seen windows, and is exploratory: no across-family selection control.
- **Cost sensitivity of TID13** (evaluation %/yr; pooled Sharpe at 2x is the selection score): 1x +35.7 (Sharpe
  0.72), 2x +30.0 (0.60), 3x +24.3 (0.49), GMX 6 bp +33.8 (0.68). Pre: 1x +80.6, 2x +72.2, 3x +63.8. Formation: 1x
  +64.5, 2x +57.1, 3x +49.7. The detector turns over 18-29 times a year, so costs move it less than the
  higher-turnover SM4 (34-38).
- **Fixed-Share loses in every window and at every cost** (pooled 2x -26.0%/yr and -41.5%/yr): its theory rates
  spread weight over all 12 experts, including the cost-heavy ones (BASIS -487%/yr, TSMOM_1d -182%/yr, MR_1h -75%/yr
  pooled at 2x), close to EW (-68.5%/yr).
- **+POLICY label (evaluation; R932's T4 policy, sha256 f97affe4..., as a 13th expert, 0 before week 113):** the
  policy alone makes -1.8%/yr (1x), -9.6%/yr (2x), -17.3%/yr (3x). TID13 gives it 0 weight and is unchanged at
  +30.0%/yr (2x). SM13 +13.5%/yr, FS_M -35.7%/yr. Adding the learned climber policy does not help any variant.
- Earlier dynamic results in the lab (`docs/methods/adaptive_policy.md`): R233 regime switching NULL, R600 weekly
  best-pair choice NULL on its sealed quarter, R810 timing gauges NULL0. This gate 0 is the first dynamic rule here
  with a large in-sample edge; it needs the forward read before it counts.

## Forecasts (resolve rows in `registry/forecasts.csv`)
- F996 resolves F991 (the selection picks a TID variant, p 0.30): **1**, TID13.
- F997 resolves F992 (best TID beats best SM on pooled 2x Sharpe, p 0.45): **1**, 0.997 against -0.008.
- F999 resolves F994 (selected beats evaluation's BEST_STATIC at 2x, mean difference > 0, p 0.45): **1**, +56.3%/yr
  (t 0.65), sign only.
- F995 (for F990, T-FWD PASS) and F998 (for F993, forward mean above cash) are kept for the forward read.

## Trials
- Gate 0 ran 6 variants x 3 windows x 3 costs = 54, +POLICY 6 x 3 = 18, and the GMX-fee label 6 x 3 = 18 (listed in
  the PREREG, not in its count). With the 18 forward trials still to come, the lane's total is 108. REV3-FIX
  corrected the R933 row from the registered 90 to 108 (REV3-REVIEW finding 6; the row is new on this unmerged
  branch). The row stays REGISTERED / PENDING until the forward read.

## What the forward read must reproduce
- `scripts/rev3_fwd.py read` recomputes the choice with `lab/revdyn.decide` on the held inputs and stops with
  `STOPPED_MISMATCH` unless it equals `results/gate0.json` (`selected` TID13, `best_static_forward` TSMOM_30d).
  `scripts/run_x_revdyn.py selection()` uses the same weeks (26-164), the same 2x runs over the full history and the
  same functions (`rd.run_variants`, `rd.sharpe`, `rd.select_variant`, `rd.best_static`).
- Pass rule (frozen): over the 39 forward weeks at 2x, mean(TID13 - TSMOM_30d) > 0 with NW t >= 2 and mean(TID13 -
  CASH) > 0 with NW t >= 2. Power: MDE80 is an annual Sharpe of 3.3 for the difference.
- **Forward-frame check before the read (REV3-FIX, REV3-REVIEW finding 5).**
  - Why: the frozen `rev3_fwd.py read` claims its one-shot marker before it parses the GMX frames. Empty
    `periodAccountStats` lists would raise `KeyError: 'from'` after the marker, and missing or thin weeks would leave
    TID13 in CASH and give NULL or REVERSAL instead of DATA_GAP.
  - The check: `scripts/rev3_fwd_check.py`, outside the frozen files. `scripts/kiro_forward_reads.py` runs it in its
    preflight before R933's read step; by hand on the lab host, run it after `fetch` and before `read`. It parses
    every forward frame and requires each of the 39 weekly windows to hold at least half the held evaluation weekly
    median of accounts (0.5 x 2,996 = 1,498; `panel/weekly_accounts.parquet` weeks 113-164) and the end-state
    window a non-empty list. It counts accounts only. It refuses to run before 2027-06-30T01:00Z.
  - On failure the wrapper exits 3 (PREFLIGHT), no marker is written and the read stays available. If the gap
    cannot be closed (the indexer is gone, and the raw Arbitrum-log fallback, which is not written, cannot reproduce
    the evaluation frames within 1%), this lane records **DATA_GAP** here (PREREG Stop rules: never PASS).
  - A real fall of GMX activity below half the evaluation median would also stop the read; the check prints each
    failing window's count, so the 2027 operator can tell a thin market from a broken response.
  - Known-answer tests: `tests/test_rev3_fwd_check.py` (empty, thin, missing, error and unreadable frames; the
    wrapper's `run` stops before the read on empty frames; the held median 2,996).

## Disclosures
- **Seen windows:** formation and evaluation were read by R930 as yearly aggregates of trader pnl; pre is fresh but
  the selection used all three windows (the PREREG's choice: pooled weeks 26-164). The selected variant's gate-0
  numbers include its selection: expect them to shrink forward.
- **+POLICY cold start:** the policy column is 0 before week 113 (the window after its training data), so SM and FS
  treat it as a zero-return expert there and TID as a zero factor; this was chosen at the read (the PREREG gives
  only "its evaluation weekly returns").
- Regime: formation rose (BETA_LONG +63.5%/yr at 2x) and evaluation fell (BETA_LONG -26.3%/yr); TID13's BTC beta is
  0.01 on pre and -0.27 on evaluation.
- Costs at 1x/2x/3x and 6 bp per side are in `gate0.json` (`windows.<cost>`); switching is charged on every weight
  change with no netting across experts.
- Not checked: TID13's sensitivity to the cohort definition (top 1%, 13 weeks) or to the ridge; none is
  pre-registered.
