# After a crash: is there a days-to-weeks limits-to-arbitrage premium in perp carry? (R861, 2026-12-22)

**Résumé (français).** La théorie des limites à l'arbitrage (Shleifer et Vishny 1997, Brunnermeier et Pedersen 2009,
Duffie 2010) prédit qu'après un choc qui détruit le capital des arbitragistes, les écarts s'élargissent puis se
referment lentement, et qu'un acteur patient est le mieux payé juste après le choc. Test sur 18 jours de stress datés
(chute de 10 % ou plus en 24 h de l'indice BTC/ETH, 2021-01..2026-01) avec les données du labo, lignes avant le
2026-10-01. Résultat : **non**, pas à l'horizon de jours à semaines. Les écarts de funding entre venues montent
seulement autour du krach (+1,8 bp/jour la veille du jour de stress), puis repassent *sous* leur niveau d'avant
(demi-vie d'environ 1 jour). La base perp-spot d'OKX s'élargit de 4 bp le lendemain et se referme en 1,2 jour. Le
livre de carry R275 ouvert seulement 30 jours après un stress gagne 4,0 bp/jour à 2x les coûts, soit autant que le
livre permanent en temps normal (+0,13 bp/jour d'écart, p 0,53) : **gate 0 NULL0**. Et ce 4,0 tient à une seule
paire sortie en « blowout » (ALPACA, squeeze de délistage d'avril 2025) ; sans elle le mois d'après-stress rapporte
2,1 bp/jour de *moins* que la normale. Le capital d'arbitrage revient en un à deux jours ; il n'y a pas de prime
lente à collecter. Le risque, lui, est réel : 56 % des chocs sont suivis d'un second dans les 30 jours. Aucune voie
forward n'est proposée (puissance <= 0,09 en 2 ans).

## 0. Design, frozen before any outcome
- PREREG `experiments/ps_poststress_v1/PREREG.md`, sha256 `e03dbfe5...`, frozen and pushed in `c8a01161b` before
  any outcome was read. Registry R861 (6 trials), method M1181. Program trials 9,786,585 after this row.
- Stress day: the equal-weight BTC/ETH hourly log-return index (`data/klines_1h`, Binance) falls 10% or more over a
  24-hour window ending in that UTC day. Event = a stress day with none in the 30 days before. Normal day = outside
  [s - 10, s + 60] of every stress day s (939 days). Every read is filtered to 2021-01-01 <= t < 2026-10-01; 2020 is
  never read; vault rows stop at 2026-11-10 (`docs/reviews/vaults_repro_20261222.md` section 0).
- Inference: whole events resampled with replacement (event-cluster bootstrap, 2,000 replicas, seed 20261222);
  intervals are 90% percentile intervals. Prior work this does not repeat: R303 (long basket 2-5 days after
  cascades), R308 (1-day reversal after stress), R650-R652 (seconds-to-minutes liquidation bursts), R567 (crash price
  partings), R487 (ADL bound).

## 1. The stress list
Rule events (59 stress days, 18 events, 24 h fall in brackets): 2021-01-11 (-23%), 2021-02-22 (-12%), 2021-04-18
(-14%), 2021-09-07 (-13%), 2021-12-04 (-17%), 2022-01-06 (-11%), 2022-02-24 (-12%), 2022-05-09 (-12%, LUNA),
2022-06-12 (-11%), 2022-08-19 (-12%), 2022-11-08 (-16%, FTX), 2024-08-05 (-21%), 2024-12-20 (-13%), 2025-02-03
(-15%), 2025-04-07 (-15%), 2025-10-11 (-12%), 2025-11-21 (-11%), 2026-01-31 (-10%). About 3.1 a year. At 8% / 12% /
15% the rule gives 16 / 14 / 9 events (`summary.json` `stress.lists`).

| Named day | 24 h fall (rule) | Published liquidations | In the rule list |
|---|---|---|---|
| 2021-04-17/18 | -14% | more than $10bn in 24 h, Bybt ([Forbes, 2021-04-18](https://www.forbes.com/sites/jonathanponciano/2021/04/18/crypto-flash-crash-wiped-out-300-billion-in-less-than-24-hours-spurring-massive-bitcoin-liquidations/)) | yes, 2021-04-18 |
| 2021-05-19 | -26% | over $8bn, Bybt ([BeInCrypto, 2021-05-19](https://beincrypto.com/thousands-of-crypto-traders-liquidated/)) | inside the 2021-04-18 cluster |
| 2022-05-09 LUNA | -12% | not found in this pass | yes |
| 2022-11-08 FTX | -16% | FTX saw $6bn withdrawn in 72 h ([CBC](https://www.cbc.ca/news/business/ftx-crypto-1.6649765)); liquidation total not found | yes |
| 2024-08-05 | -21% | not checked | yes |
| 2025-03-26 Hyperliquid JELLY | -3% | venue-specific, not market-wide | no |
| 2025-10-10/11 | -10% on the 10th, -12% on the 11th | over $19bn in 24 h, the record, about double the April 2021 high ([Galaxy Research](https://www.galaxy.com/insights/research/10-10-anniversary-crypto-liquidation-19-billion-bitcoin-binance-hyperliquid-2026); FTI Consulting via `registry/methods.csv:296`); Hyperliquid ADL $2.047bn in 5 minutes (`experiments/adlstress_v1/FINDINGS.md:19`) | yes, 2025-10-11 |

Venue failures in `docs/reviews/vault_hazard_20261222/events.csv` (group "bad debt / liquidation cascade"):
Drift 2022-05-11 ($14.5M, in the LUNA event), Mango v3 2022-10-11 ($115M), Lighter LLP 2025-02-26, 2025-03-05 and
2025-10-11. Tardis first-of-month liquidations (Binance USD-M + Bybit, `liquidations_fom.csv`, 69 days): median
$64M a day, 90th percentile $340M, maximum $575M (2025-08-01). The published 10 October total (all venues) is
about 33 times the largest Binance + Bybit first-of-month day. No first-of-month day is a stress day, so these
samples cannot define one.

## 2. Event study: spreads widen for a day, then compress below the old level
Excess over each event's own pre-window (k = -10..-1), mean over events, 90% interval. Day k = 0 is the stress day.

| Metric (normal-day mean) | k = -1 | k = 0 | k = 1..5 | Half-life, days |
|---|---|---|---|---|
| Mean cross-venue \|funding gap\|, bp/day (5.72) | +1.84 (0.05, 4.48) | +0.53 (-1.88, 2.82) | -1.26 (-3.87, 1.14) | 0.98 (0.39, 24.9) |
| Dispersion across venues, bp/day (4.68) | +2.15 (0.44, 5.00) | +0.48 (-1.62, 2.46) | -0.68 (-2.89, 1.20) | 1.34 (0.47, 45.3) |
| Share of pairs above 2x cost, 4 bp/day (32.3%) | +5.4 pp (2.1, 9.4) | +9.1 pp (0.8, 16.8) | -3.1 pp (-13.9, 6.9) | 0.49 (0.29, 62.6) |
| OKX \|perp - spot basis\|, bp (7.65) | +0.58 (-0.90, 2.37) | +2.23 (0.92, 3.68) | +1.52 (0.70, 2.53); k = 1: +3.99 (2.10, 6.33) | 1.16 (0.37, 3.27) |
| Binance \|perp - spot basis\|, bp (17.78) | +0.66 | +0.20 | -1.14 (-3.49, 1.23) | no decay to fit |
| Binance signed basis, bp (0.45) | -1.91 | -5.66 (-9.27, -1.60) | -3.32 (-7.69, 1.61) | 4.7 (0.6, 27.6) |
| Lighter LLP, bp/day (5 events from 2025) | +123 (3, 312) | +49 (-217, 316) | -26 (-105, 29); k = 1: -82 (-224, -1) | none |

At 1x and 3x cost the share of pairs above cost moves the same way: +9.7 pp and +5.9 pp at k = 0, then below zero.
The gap spike sits on the crash itself (on 2025-10-10 the tariff post came at 20:50 UTC per Galaxy Research, so the
rule's day is the 11th and the crash is k = -1). After it, the cross-venue gaps are *narrower* than before the crash for about a month (k = 10:
-3.06, CI -6.63..0.24): the crash flushes the leveraged longs whose funding made the gaps. Re-compression of the
excess takes about one day, with a wide upper bound (the fits on bootstrap replicas are finite in 80% of cases). HLP's
14-day steps that overlap a post-stress month earned 8.06 bp/day against 10.58 on other steps (21 and 74 steps).
**Read:** arbitrage capital is back within one or two days; nothing in these data looks like slow-moving capital at
days-to-weeks.

## 3. The R275 carry book around stress
R275's rule (L 14, threshold 5%/yr, K 20, corr guard 30/0.9/20) on `lab.xfund_v3` (stale exit after 3 untraded days,
identity check after gaps), venues binance, gate, hyperliquid and mexc joined on the `asset` key: 862 assets with at
least two venues. Daily net per unit of two-leg capital, bp/day.

| Book, always on | Normal days | Days 1-30 after events | Premium, 1x / 2x / 3x (2x CI90) |
|---|---|---|---|
| Four venues, 2021-01..2026-09, 18 events | 4.28 / 3.89 / 3.50 | 5.81 / 5.37 / 4.92 | +1.53 / +1.48 / +1.42 (-3.30, +7.90) |
| same, blowout exits set apart | 4.50 / 4.11 / 3.72 | 2.47 / 2.02 / 1.58 | **-2.03 / -2.09 / -2.14 (-3.92, -0.08)** |
| Gate + Hyperliquid (R278 A), 2023-05.., 7 events | 4.01 / 3.71 / 3.42 | 1.78 / 1.32 / 0.85 | -2.23 / -2.40 / -2.57 (-3.45, -1.08) |

Costs are 7 / 14 / 21 bp per leg per side, times the measured post-stress spread ratio (section 7) on days 1-30.
The four-venue premium rests on **one pair**: ALPACA long Binance / short Gate, 2025-04-25..05-01, which booked
+9.52 units of price and -2.30 of funding before its blowout exit (Binance's delisting squeeze; the Gate short's daily
high was +1,810% over entry). `lab.xfund_v2` reports blowouts apart "so a result cannot rest on them"
(`apart_daily`, `summary.json` `apart_trades`). Set apart, the post-stress month earns about 2 bp/day *less* than
normal at every cost. The next-largest post-stress windows are 2021-01-11 and 2025-10-11, when the book filled with
Gate/MEXC microcaps (COAI, 0G, PIPPIN, JELLYJELLY: entry gaps up to 1,760%/yr; funding 1.29 units over 35 pairs in
the October 2025 month, with short legs up to +718% at their daily high).

## 4. Dynamic rule: gate 0 NULL0
V_open(N): R275's book allowed to enter only on days s + 1..s + N after a stress day s, every pair closed (with costs)
on the first day after. Against always-on and cash (T-bill 1.13 bp/day, stake bar 1.52).

| Variant, four venues | ON days | ON-day mean, 1x / 2x / 3x | Excess over always-on normal days at 2x (p) | Calendar mean at 2x |
|---|---|---|---|---|
| V_open(14) | 406 | 1.36 / 0.27 / -0.81 | -3.62 (0.999) | 0.05 |
| **V_open(30), primary** | 711 | 4.74 / **4.02** / 3.30 | **+0.13 (0.525)** | 1.38 |
| V_open(60) | 1,060 | 4.30 / 3.79 / 3.28 | -0.10 (0.552) | 1.94 |
| Always-on | 2,077 | 4.24 / 3.84 / 3.44 (all days) | | 3.84 |
| V_open(30), blowout set apart | 711 | 2.23 / 1.51 / 0.79 | -2.60 (0.992) | 0.52 |

Gate + Hyperliquid: V_open(30) earns 0.37 bp/day at 2x on 252 ON days (excess -3.34, p 1.00). The PREREG's three
conditions for the primary: ON-day mean >= 1.52 (4.02, yes); excess > 0 with p <= 0.0167 (p 0.525, **no**);
leave-one-event-out minimum > 0 (1.58, yes). **NULL0.** Opening the book only after stress earns per day what the
always-on book earns on normal days, and idles capital otherwise (1.38 against 3.84 a calendar day); without the
ALPACA blowout it earns 1.51, below the stake bar. Days 1-14 are
the worst (0.27 bp/day at 2x): the entry costs of a fresh book fall on the days when gaps are narrowest.

## 5. Tail: after-shocks and liquidation
- After-shocks: 44% of events have another stress day within 14 days, 56% within 30, 72% within 60 (33% / 44% / 67%
  when the first 3 days are excluded, so a different leg of the same crash does not count).
- Liquidation (`trades_open30.csv`, 712 of 720 V_open(30) trades checked): worst adverse move of either leg while
  held, from daily last-trade highs and lows (`panel_bars_daily`, guard ref/pass), median 30%, 90th percentile 75%,
  99th 343%. With isolated legs and 1% maintenance (`lab.liquidation.iso_liq_move`), 170 trades (24%) breach at 2x
  leverage per leg, 315 at 3x and 527 at 5x. This is an upper bound: venues liquidate on mark prices, which wick less
  than last trades on thin Gate/MEXC books. It still says the post-stress microcap carry is not executable on
  isolated margin, and a second shock arrives in more than half of the months the rule is ON.

## 6. No forward proposal; the allocator hook
Gate 0 did not clear 2x costs, so the PREREG's proposal rule does not trigger. For the record (`python
scripts/post_stress.py power`, `lab.power`, one value per event, sd 14.3 bp/day across events): at 2 / 3 / 4 events a
year a 2-year forward lane would see 4 / 6 / 8 events, with a minimum detectable effect at 80% power of 17.8 / 14.5 /
12.6 bp/day, and power 0.075 / 0.082 / 0.088 at the in-sample always-on premium (1.48); 580 events would be needed for
80%. With the blowout set apart the event sd falls to 5.1 and the MDE to 6.4 / 5.2 / 4.5 bp/day, but the effect to
detect is negative (-2.1). Such a lane could never decide; it would be a slow monitor. Nothing is frozen. Allocator hook
(`lab/allocator.py`): a stress-day state variable is not worth adding as a carry sizing input. If one is added, use it
as a risk flag that cuts leverage for 30 days after a stress day (after-shocks, wick risk), not as a reason to add
exposure. Not implemented.

## 7. Deviations and what was not checked
- **Cost deviation.** The PREREG's Abdi-Ranaldo cost multiplier m(D) was undefined: the per-day cross-sectional
  estimate is 0 on 13-53% of venue-days and every venue's normal-day median is 0, so m was infinite on 1,256 of
  2,099 days (`spread_mult_ar.csv`). The commonly moving crash returns swamp the estimator. Post hoc replacement: the
  trade-based effective spread (buy VWAP minus sell VWAP inside one 100 ms bar, Tardis `bars100ms`, Binance USD-M
  BTC, ETH, SOL, XRP and DOGE). On 22 first-of-month days within 30 days after a stress day it was 1.016 times the 28
  normal first-of-month days (CI90 0.86..1.18), so the "measured" costs are 1.016 times base on days 1-30. Costs only
  lower net returns, so the base-cost results (`net_2x`) bound the verdict: NULL0 holds at any multiplier >= 1.
- First-of-month days fall on k = 13-28, not on the first post-crash days, and the five majors are tick-bound; the
  microcaps the book trades surely widen more. Not measured.
- The book's funding is read at settlement, without the fill delays and transfer outages of R417/M485. ADL is not
  modelled (R487 bounds it). Daily bars of thin venues can carry wick prints; the identity guard (`guard` ref/pass)
  and xfund_v3's identity check are the only filters.
- Basis: Binance and OKX USDT perps against their own spot only; Kraken spot was not paired. LLP has 5 events and HLP
  only 14-day steps. The published liquidation totals for LUNA, FTX and 2024-08-05 were not found or not checked.
- The four-venue book reuses R275's in-sample history (gate 0 only); R600 found that the carry fades from 2025.

## 8. Files and reproduction
- `scripts/post_stress.py` (`run`, about 5 minutes on one thread; `power`), `tests/test_post_stress.py` (12 tests:
  stress rule on a toy series, event-time alignment, half-life on a known exponential, bootstrap reproducibility,
  net, spread and set-apart known answers).
- `data/post_stress_20261222/` (pool link; `docs/provenance/post_stress_20261222.json`): `stress_days.csv`,
  `daily_gaps.csv`, `daily_basis.csv`, `event_profiles.csv`, `book_daily.csv`, `trades_open30.csv` (with the
  liquidation check), `trades_{four,gate_hl}_{always,open30}.csv`,
  `eff_spread_fom.csv`, `spread_mult_ar.csv`, `liquidations_fom.csv`, `hlp_steps.csv`, `summary.json`.
- Lane: `experiments/ps_poststress_v1/` (PREREG, FINDINGS). Registry R861 NULL, M1181 TESTED.
