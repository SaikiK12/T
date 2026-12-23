# Allocator v2: the wave-5 hooks wired in, in EUR after tax (ALLOCATOR2, 2026-12-23)

## Résumé pour le propriétaire
- **Ce qui change pour vous : rien sur l'argent réel.** Il reste à 100 % sur le Livret A puis le LDDS tant que vos
  contrôles (accès Kraken EEA, etc.) ne sont pas faits. Ce document refait le calcul « papier » de l'allocateur avec
  tout ce que la vague 5 a mesuré, et le compte enfin **en euros, après la flat tax de 31,4 %**, contre votre vraie
  alternative : Livret A (1,70 % net, plafond 22 950 €), LDDS (1,70 %, 12 000 €), puis un fonds monétaire (1,61 % net).
- **Le seul placement retenu reste le carry Kraken long / Hyperliquid short, à 2x, pour environ 40 % de la mise.**
  Gain attendu au-dessus de l'échelle Livret A/LDDS, après impôt : **0 € à 2 000 €, +123 €/an à 10 000 €, +423 €/an
  à 25 000 €, +879 €/an à 50 000 €.** Une année sur 20, la perte dépasse environ 3 % de la mise (345 € à 10 000 €,
  1 561 € à 50 000 €). Probabilité de faire mieux que l'échelle sur un an : 73 % à 77 %.
- **Mise à jour du 2026-12-23, après REBALANCE** (`research/allocator/2026-12-23.md`, même graine) : avec la règle de
  bande de REBALANCE au lieu de 2 $ par semaine, les virements coûtent 0,03 à 0,11 pb/jour à 2 000 €. Le gain
  au-dessus de l'échelle devient **+36 €/an à 2 000 €, +201 €/an à 10 000 €, +502 €/an à 25 000 €, +956 €/an à
  50 000 €** (carry environ 41-42 % de la mise à 2x ; perte 1 année sur 20 environ 3 % ; P(battre l'échelle) 77-79 %).
  Les deux paragraphes suivants décrivent le premier calcul, avec le défaut de 2 $ par semaine.
- **À 2 000 €, mieux vaut ne rien faire.** Les virements entre Kraken et Hyperliquid coûtent environ 2 $ par semaine
  (frais de retrait publiés), soit près de 100 €/an : sur 2 000 € cela mange tout le gain. Le calcul de l'unité
  REBALANCE (virements seulement quand il le faut) pourra réduire ce coût ; il se branchera sans toucher au code.
- **Le risque de queue était mal mesuré, dans les deux sens.** L'ancien modèle sous-estimait les journées à −10/−15 %
  (2 à 4 fois trop rares) mais surestimait 7 fois la hausse de +29 % qui liquide la jambe courte Hyperliquid à 2x.
  Corrigé, la perte « 1 an sur 20 » du carry seul à 2x passe de 17,4 % à 7,1 % de son capital.
- **Les rendez-vous qui peuvent changer la décision :** R509 (vers le 17 février 2027). S'il passe, le carry monte à
  43 % (+220 €/an sur 10 000 €) ; s'il échoue, 35 % (+22 €/an). Les lectures des coffres (R446/R447, 8 février) et
  d'Orderly (R620, 23 mars) ne changent rien à 10 000 €. R754 (8 janvier) n'a aucun effet ici.
- **Ce que le calcul suppose et qui peut le casser :** le carry garde son niveau actuel pendant un an. S'il continuait
  de baisser comme la part Kraken l'a fait en 2026 (demi-vie 3,9 mois), le gain tomberait sous le Livret A et
  l'allocateur repasserait à 100 % cash. Rien ici ne passe d'ordre ni ne touche à vos clés.

## What was done
`lab/allocator.py` and `scripts/allocate.py run` take the five wave-5 hooks and a transfer-cost input as explicit
options, each with known-answer tests (`tests/test_allocator.py`, classes `V2Hooks` and `LegacyAndV2Runs`, 17 new
tests), and use them by default. `run --legacy` runs the v1 allocator of 2026-12-22 unchanged. No round, lane or
forecast id; information, not orders.

| Hook | Option (default on) | What the allocator now does | Source |
|---|---|---|---|
| 1 TAILEVT | `--tail evt` (`evt1`, `current`) | basket tail fitted to the conditional-EVT daily exceedance frequencies, **one tail index per side** (`al.side_tail`): Kraken long α 3.36, x0 34.4%; HL short α 7.62, x0 19.5%; crash-day floor kept | `docs/reviews/tail_evt_20261222/summary.json` `hook.grid_freq` |
| 2 CAPACITY | `--no-capacity` | CARRY_KHL mean m(S, L) = m + 1.06 − drag(S, L)/L, drag from the calibrated table, S = the carry's own capital (fixed point on w × stake) | `kraken_capacity_20261223/summary.json` `capacity_calibrated` |
| transfers | `--transfer-costs PATH`, `--no-transfer-costs` | m − transfer_cost_bp_day(S, L)/L, from `research/allocator/transfer_costs.json` when present, else 2 USD a week | see below |
| 3 EURBASE | `--usd-base`, `--lep` | Kelly on EUR returns after the 31.4% PFU (no loss refund), unhedged (h* = 0), USD shares from `population.csv`; cash = the French ladder with caps | `lab/eur_base.py`, `eur_base_20261223.md` §6 |
| 4 EDGESURVIVAL | `--block N` | episode life used where the allocator needs it: the bootstrap block of CARRY_KHL's daily series, 13 d (Weibull mean of design-class episodes) instead of 10 | `edge_survival_20261222/halflife_by_class.csv:2` |
| 5 ANNOUNCE | `--no-radar` | `al.radar_caps`: cap 0 on a book (and its attached yield rows) while its radar level is KILL or ALARM; a stale (> 10 d), missing or malformed `alarms.json` changes nothing | `research/discovery/radar/README.md` "Proposed allocator hook" |

- **Transfer-cost default** (REBALANCE's table replaces it): one Hyperliquid withdrawal (1 USDC, assumed: not stated
  on the two Hyperliquid docs pages read, `for-developers/api/bridge2` sha256 ef632603…, `trading/fees` sha256 b086a412…)
  plus one Kraken USDC withdrawal on Arbitrum One (1.00 USDC, minimum 4.00,
  https://support.kraken.com/articles/360000767986-cryptocurrency-withdrawal-fees-and-minimums, fetched
  2026-12-23T02:54:00Z, sha256 45a31070…f56346eb6) a week, at any leverage: 104 USD = 97 EUR a year. The file format is
  `{"rows": [{"stake_eur", "leverage", "bp_day"}]}` (bp/day of the carry's capital; 1/stake below the smallest row) or
  `{"usd_per_week": x}`.
- **EDGESURVIVAL, which quantity is which.** `half_life_months` 3.9 in `population.csv` is the half-life of the Kraken
  part of the held gap's *level* (12.2 → 2.9 bp/day, January → September 2026, `dynamic_strategy_20261222.md:17`): a
  mechanism decay. Episode life (median 5-7 d) is how long one funding-gap opportunity lasts. The allocator uses the
  episode life only as the bootstrap block. It does not apply the decay: the posterior's level comes from the latest
  forward read, and the reads in the calendar track decay. The decay is a sensitivity row below.

## Hook 1 first: why the v1 tail was too thin at 1 day and too heavy at one year
`scripts/allocate.py tails` (offline; `allocator_v2_20261223/tails.json`). Basket rows of
`data/tail_evt_20261222/derived/forecasts_k1.parquet`, 2024-06-01..2026-09-30 (852 days, filtered at read time).

**Short horizons, 99% VaR violations (TAILEVT `backtest.csv`, basket):**

| Leg | k = 1 (852) EVT / v1 | k = 3 (283) EVT / v1 | k = 7 (121) EVT / v1 |
|---|---|---|---|
| Kraken long | 0.70% (p 0.36) / 2.70% (p 4e-5) | 1.41% (p 0.51) / 4.95% (p 2e-6) | 1.65% (p 0.51) / 8.26% (p 5e-7) |
| HL short | 1.53% (p 0.15) / 3.76% (p 6e-10) | 2.12% (p 0.10) / 6.71% (p 2e-10) | 2.48% (p 0.17) / 11.6% (p 3e-11) |

**Large daily moves, observed against expected days in 852:**

| Leg | Move ≥ | Observed | v1 Pareto (α 2.99) | evt1 (TAILEVT, one α 3.36) | evt (α per side) | Conditional EVT |
|---|---|---|---|---|---|---|
| Kraken long (down) | 10 / 15 / 20 / 30% | 46 / 10 / 4 / 1 | 14.1 / 4.2 / 1.8 / 0.53 | 63.6 / 16.3 / 6.2 / 1.6 | same as evt1 | 52.9 / 16.0 / 6.3 / 1.6 |
| HL short (up) | 10 / 15 / 20 / 30% | 34 / 8 / 0 / 0 | 9.1 / 2.7 / 1.15 / 0.34 | 0.65 / 0.17 / 0.06 / 0.016 | 162 / 7.4 / 0.82 / 0.037 | 45.3 / 6.3 / 0.96 / 0.041 |
| HL short (up) | 28.6% (2x liquidation) | 0 | 0.40 | 0.019 | 0.054 | ≈ 0.06 (log-log between 20 and 30%) |

**One year, CARRY_KHL alone in the allocator's scenarios** (S 20,000, seed 20261222, venue shocks and crash days on):

| Tail | 1-in-20 loss at 1 / 1.5 / 2x | P(short liquidated) | P(long liquidated) |
|---|---|---|---|
| v1 Pareto | 3.7 / 9.0 / 17.4% | 1.1 / 4.8 / 14.8% | 0.6 / 2.1 / 5.4% |
| v1, no venue shocks | 0.9 / 4.2 / 13.2% | 1.0 / 5.0 / 14.6% | |
| v1, no bootstrap noise | 4.9 / 9.3 / 15.3% | 1.2 / 4.9 / 15.1% | |
| v1, no crash floor | 3.7 / 9.0 / 17.4% (identical) | | |
| v1, p0 fixed at its mean | 3.5 / 8.9 / 17.7% | 1.0 / 4.8 / 15.7% | |
| evt1 | 2.6 / 3.5 / 5.2% | 0.03 / 0.15 / 0.77% | 1.1 / 4.7 / 13.4% |
| **evt (default)** | **2.6 / 3.5 / 7.1%** | 0.0 / 0.08 / 2.3% | 1.1 / 4.7 / 13.4% |

- **The two horizons test different parts of one mis-sloped line.** The v1 tail is a single Pareto, α 2.99, fitted to
  R602's single-coin liquidation counts and used for both sides. A 1-day 99% VaR sits at 10-18% moves, where v1
  predicts 2-4 times too few days on both legs. The one-year loss sits at the liquidation distances (28.6% up for the
  HL short at 2x, 47.4% down for the Kraken long), where v1's low α gives the up side 7 times the conditional EVT's
  frequency (0.40 against about 0.06 days in 852): the up side's own index is 7.62.
- **The leverage-to-liquidation mapping makes the year binary.** A short liquidation costs 0.5 × L × (mm (1 + x) +
  0.175%) of the carry's capital, 21.6% at 2x (mm 16.7%), while a long liquidation costs 2.8% (mm 5%). Once P(short
  liquidated) passes 5% (v1: 14.8% at 2x), the 95% quantile lands on that loss: hence 17.4%.
- **Jumps and bootstrap.** Venue failures (Hyperliquid and Kraken shocks) add 2.8, 4.8 and 4.2 points to the 1-in-20 loss at 1, 1.5 and 2x.
  The crash-day floor adds nothing at ≤ 2x: its 43.8% wick is below the long's 47.4% distance. The block bootstrap and
  the p0 uncertainty move the 2x figure by 2.1 points or less, within the random stream.
- **Choice: `evt`, one index per side.** It backtests better at 1, 3 and 7 days, and at the moves that liquidate
  (HL ≥ 15/20/30%: 7.4/0.8/0.04 expected against 8/0/0 seen). One year cannot be backtested on 852 days: the decisive
  ≥ 28.6% up-days number 0 seen against 0.02 to 0.40 expected under every tail. TAILEVT's own hook (`evt1`, one α)
  is 38 times too thin at 15% and 2.6 times too thin at 30% on the HL side against its conditional model. `evt` is too
  heavy below 15% on the HL side (162 against 34 at 10%), which matters only at 3x (14.3% distance): conservative there.
- Against TAILEVT's numbers (4.8/10.5/18.5% v1, 3.0/4.0/5.9% evt1): the same model on a different random stream (one
  book here, four there), within about 1 point.

## Owner table (`research/allocator/2026-12-23.md`, `allocation.json`; S 20,000, seed 20261222)
EUR after the PFU, full Kelly under CVaR95 ≤ 10% and P(loss ≥ 20%) ≤ 5%, venue caps as v1. (a) today's owner checks,
ungated paper (real money: 100% cash). (b) all owner checks pass, gated: only `go_real` passes may hold (CARRY_KHL), the
yields switch on, the leverage cap is 10x. Losses are signed (negative = a gain).

| Stake | Case | Weights, leverage | €/yr after tax | Ladder alone | Over ladder | 1-in-20 loss | P(beat ladder) |
|---|---|---|---|---|---|---|---|
| 2k | a | cash 100% | 34 | 34 | 0 | −1.7% (a gain) | 0% (ties) |
| 2k | b | cash 100% | 34 | 34 | 0 | −1.7% | 0% |
| 10k | a | CARRY_KHL 39% @2x | 293 | 170 | +123 | 3.4% (345 €) | 73% |
| 10k | b | CARRY_KHL 40% @2x | 316 | 170 | +146 | 3.3% (330 €) | 75% |
| 25k | a | CARRY_KHL 41% @2x | 848 | 425 | +423 | 3.2% (789 €) | 76% |
| 25k | b | CARRY_KHL 42% @2x | 908 | 425 | +483 | 3.0% (752 €) | 78% |
| 50k | a | CARRY_KHL 41% @2x | 1,715 | 836 | +879 | 3.1% (1,561 €) | 77% |
| 50k | b | CARRY_KHL 44% @2x | 2,097 | 836 | +1,261 | 2.6% (1,324 €) | 82% |

- The carry mean at 1x after the size and transfer hooks, at the fixed point: 1.15 bp/day at 10k (carry capital
  3,911 €), 1.55 at 25k, 1.66 at 50k, against the posterior 1.69. At 2k the transfers alone cost 97 € a year, 4.9% of
  the stake, and the fixed point goes to 0. Half Kelly halves the excess (+62 € at 10k, +442 € at 50k).
- (b) at 50k adds the Hyperliquid portfolio-margin yield (the HL account passes $10k). The Kraken USDC Auto Earn
  counts on the USDC buffer only (30% of the Kraken account), since the rest is EUR margin.
- No vault or Orderly weight in (a) either: after tax in EUR their posteriors (LLP 0.56, HLP 0.53, Orderly 0.14 bp/day) stay below the
  ladder.

## Decision calendar (10k, case a; what each outcome changes)
| Date | Read | Outcome (P) | Posterior | Allocation after | Over ladder |
|---|---|---|---|---|---|
| 2027-01-08 | R754 first event | any | — | no change (a macro monitor, no row here) | +123 |
| 2027-02-08 | R446/R447 gate 1, LLP | FAIL 0.72 / NOT YET 0.27 / PASS 0.01 | 0.47 / 0.77 / 1.05 | no change | +123 |
| 2027-02-08 | R446 gate 1, HLP | FAIL 0.55 / NOT YET 0.43 / PASS 0.02 | 0.48 / 0.59 / 0.70 | no change | +123 |
| ≈ 2027-02-17 | R509 look 1 (90 d) | FAIL 0.04 | 1.26 ± 0.67 | CARRY_KHL 35% @2x | +22 |
| | | NOT YET 0.84 | 1.66 ± 0.67 | 39% @2x | +118 |
| | | PASS 0.11 | 2.02 ± 0.67 | 43% @2x | +220 |
| 2027-03-23 | R620 look 90 | NULL 0.89 / PASS 0.11 | 0.11 / 0.33 | no change | +123 |

## Sensitivity (10k, case a, one change at a time)
| Change | Weights | Over ladder €/yr | 1-in-20 loss | P(beat ladder) |
|---|---|---|---|---|
| none (v2 default) | CARRY_KHL 39% @2x | +123 | 3.4% | 73% |
| v1 tail | 32% @2x | +21 | 5.5% | 63% |
| no capacity drag | 38% @2x | +90 | 3.6% | 69% |
| no transfer costs | 42% @2x | +211 | 2.9% | 79% |
| bootstrap block 10 d | 39% @2x | +120 | 3.5% | 72% |
| USD before tax, T-bill cash (€ over the bill) | 46% @2x | +178 | 1.8% | 71% |
| carry mean decays, half-life 3.9 months (× 0.41) | cash 100% | 0 | — | — |

The capacity hook raises the mean at these sizes (legs below R510's $1,000 walk cost less than the 1.06 bp/day R510
netted). The transfer default is the largest single cost at 10k (−88 € a year).

## Legacy, workflow, files changed
- `run --legacy` = the v1 code path: at S 20,000 it is identical to the base code (ebd122196) on this machine, and
  differs from the committed `allocation.json` (7384be605) in 104 floats by at most 4.4e-15 relative (BLAS summation
  order). `tests/fixtures/allocator_legacy_s800.json` (v1 code, S 800) is the test's reference.
- `kiro-radar.yml` still calls `scripts/allocate.py run`, now the v2 default; unchanged; actionlint 1.7.7 clean
  (tarball sha256 023070a2…). The v2 run took 34 s here at S 20,000 (v1: 21 s), well within the step's 900 s. It reads
  only committed files (`alarms.json` is written by the announce step before it).
- `population.csv`: five columns appended, `usd_share`, `usd_share_source`, `episode_life_days`,
  `episode_life_source`, `half_life_meaning`; values on CARRY_KHL (0.65; 12.93 d; the meaning note), VAULT_LLP (1),
  VAULT_HLP (1), ORDERLY_CLAMP (1); every existing field unchanged (checked field by field). No row added.
- `lab/allocator.py`: `allocate()` takes `mean_fn` and `transform` (None = v1); `scenario_base()` reads optional
  `alpha_down`/`alpha_up`; new pure functions `size_adjusted_mean`, `grid_cost`, `fixed_transfer_bp_day`,
  `transfer_cost_fn`, `weibull_mean_life`, `decay_factor`, `radar_caps`, `eur_after_tax`, `beat_probability`,
  `side_tail`. `scripts/allocate.py`: `run` (v2), `run --legacy`, `tails`; `calendar()` takes an optional runner.

## Not checked
- REBALANCE's transfer table (not yet written); the Hyperliquid withdrawal fee (1 USDC assumed, not on the pages read).
- The carry's own impact on Kraken funding (CAPACITY's caveat); the capacity drag beyond 2x is extrapolated linearly.
- French tax treatment of perp P&L (150 VH bis, 150 ter or BNC): 31.4% on each book's annual gain, no loss refund.
- Owner facts: room left on the Livret A and LDDS, LEP eligibility (`--lep`).
- The fixed point on the carry's capital is an approximation of a fixed-cost problem (at most 4 passes).
- No venue rows at or after 2026-10-01 were read; nothing places orders.
