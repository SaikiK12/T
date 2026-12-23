# FINDINGS: x_stakehedge_v1 (R893), H-STAKE: do stakers' hedges set Kraken's funding discount?

PREREG `PREREG.md` sha256 0b4b98f0... frozen in commit 01238f80b before any statistic relating gaps to staking.
One read (`scripts/run_x_stakehedge.py run`, `results/summary.json`, `coin_month.csv`, `events.csv`); post hoc
checks in `results/posthoc.json` (`scripts/x_stakehedge_posthoc.py`, not part of the PREREG). Rows before 2026-10-01
only, filtered at read time. Descriptive lane: power at full pass-through was 0.16 (MDE80 3.73), so no PASS was
possible.

**Verdict: NULL (P1), and H-STAKE fails its magnitude check.** Kraken's staking rate does not lower Kraken's funding
relative to Hyperliquid's. Even full pass-through could explain 2.2% of the discount the carry earns.

## Sample
107 coins on Kraken PF_ and Hyperliquid's main dex, 961 coin-months, 2026-01..09; 18 coins listed for staking by
Kraken in at least one month (ADA, ATOM, AVAX, BNB, BTC, DOT, ETH, HYPE, INJ, MON, NEAR, POL, SEI, SOL, SUI, TAO, TIA,
TRX). D = Kraken minus HL funding paid by longs (bp/day); s = Kraken's best posted staking rate (bp/day).

## Results
| Test | Estimate | Reading |
|---|---|---|
| **P1** pooled, month FE, coin-clustered (107 clusters) | **b = +0.59** (SE 0.61, t +0.97), one-sided p 0.83, CI95 -0.60..+1.78 | NULL, wrong sign; full pass-through (-1) rejected (t vs -1 = 2.62) |
| P1 coin-permutation (2,000 draws) | p 0.78 (permutation SD 1.27) | NULL |
| Flexible rate | +0.93 (t 0.92) | wrong sign |
| Stakeable dummy | +2.65 bp/day (t 2.01) | wrong sign: staked coins sit *above* HL more |
| No controls | -0.19 (t -0.38) | none |
| Without BTC and ETH | +0.68 (t 1.05) | wrong sign |
| Fama-MacBeth, 9 months | +0.48 (t 1.59), 6/9 months > 0 | wrong sign |
| Kraken's own level | -0.004 (t -0.01) | Kraken is not lower on staked coins |
| HL's own level | -0.59 (t -3.36) | HL is lower on staked coins; ATOM drives it (without ATOM t -1.10, post hoc) |
| P0 bound: 528 discount coin-months (D < -1.37) | mean discount 7.53 bp/day, mean s 0.165 | full pass-through explains **2.2%**; 9.8% of discount months are on staked coins |
| P2 native LST yield, coins Kraken did not stake | AVAX (5 months) excess D -3.38 at 1.32 bp/day native; HYPE (3) +0.07 at 0.50; LINK (9) -2.37 at 1.30 | 3 coins; frozen reading: **neither** channel (P1 not CONSISTENT) |
| P3 within-coin, coin and month FE | +2.52 (SE 1.71, t 1.48) | wrong sign |
| P3 events (13 in the panel window) | 4/13 with the predicted sign (binomial p 0.95); 4 with placebo share <= 0.10 (DOT 08 cut, INJ 02 cut, TAO 03 rise right; HYPE launch extreme vs its trend but raw sign wrong) | no support; DOT's 11.4% -> 5.4% cut (04) moved D -0.44 (placebo share 1.00) |
| P4 log(long/short accounts) on staked dummy | -0.068 (t -0.68); with D as control -0.052 (t -0.53); D coef -0.006 per bp (t -3.15) | staked coins do not have larger average shorts; accounts follow funding (KRAKENWHY §2) |
| P5 venue minus HL on s (Earn venues) | OKX +0.20 (t 1.63), KuCoin +0.25 (t 1.58), Gate +0.30 (t 2.83); Binance post hoc +0.17 (t 1.61); Bitget skipped (rows from 2026-09-22) | all positive, the HL-level effect again |
| P5 (no Earn product) | dYdX +0.03 (t 0.15), Lighter +0.20 (t 1.36) | same sign as Earn venues |

Event dates are the first day of the month whose snapshot shows the new rate; the true date lies up to about five
weeks earlier, which blurs P3.

## Checks
- Second source for D: the hourly-panel gap against KRAKENWHY's per-venue-file panel, 29,167 coin-days: coin-month
  median |diff| 0.013 bp/day, p99 0.89, correlation 0.99997 (`check_second_source.json`). Daily differences (median
  0.28 bp) come from day boundaries (settlement time vs covered hour).
- Kraken staking rates: monthly snapshots agree with Kraken's flexible = half of bonded pattern (e.g. ATOM 9.73% /
  20.38%, 2026-05). No second source was fetched for the rates (stakingrewards-type archives are not public here).
- Frozen spec bug (P5 Binance): the frozen filter `guard == "pass"` drops all Binance rows because Binance is the
  identity guard's reference venue (`guard == "ref"`). Post hoc rerun with pass or ref: +0.17 (t 1.61, 108
  clusters). No verdict depends on it.
- Repo checks on cbcb87a58: `tests.test_x_stakehedge` 8 KATs OK; frozen-inputs, append-only and precommit guards
  clean; `catalog.py --check` OK; `lab integrity` 1 error (baseline SIDECAR_INVALID parting_v1); fast suite 5,204
  run, 3 failures and 3 errors, all baseline classes untouched here: no openssl (test_m090_capture,
  test_record_m090_content), R579 without a lane family (test_carte x2; `carte.py --check` fails the same at BASE),
  `docs/archive/status_entries_202612.md` not indexed (test_doc_indexes), `registry/headline_t.csv` 151 vs 149 rows
  (test_rule_check).
- Not checked: Kraken's exact launch and rate-change dates (announcements were not fetched); staking demand outside
  Kraken Earn (on-chain stakers who hedge on Kraken Futures are in P1 only through Kraken's rate as a proxy).

## Costs, cash and the stake bar
No book was formed (a mechanism test). For scale: the most a staking selector could add at full pass-through is about
1.2 bp/day on staked coins (0.165 on the average discount month). A CARRY_KHL round trip costs 51/102/154 bp at 1x/2x/3x
measured costs (`docs/reviews/segment_20261223.md:105`); 1.2 bp/day needs 43/85/128 days to pay one round trip,
against cash 1.13 bp/day and the stake bar 1.52 bp/day.

## Multiplicity
33 frozen trials + 2 post hoc (Binance rerun, HL-level leave-one-out) = 35. Program trials before the lane 9,786,821.

## Implications
- **Coin choice for CARRY_KHL:** Kraken's staking rate is not a structural ex ante selector. Its sign is wrong and its
  ceiling is 2% of the discount. R275's trailing 14-day mean stays; no forward lane is proposed. EDGESURVIVAL's "money
  is lost at entry" needs a selector of the coins that are *not* stakeable (90% of discount months).
- **Decay:** the edge's halving (6.1 months) is not a staking flow drying up. Kraken's staking rates hardly moved,
  except DOT's cut, which did not move its gap. This agrees with KRAKENWHY H3: a broad convergence, consistent with
  arbitrage being competed away.
- **Owner:** no sign that stakers' hedges crowd Kraken. For a hedged staker (YIELDTRI's side), HL's funding is
  slightly lower on staked coins: a short there earns less. The effect is weak and ATOM-driven.
