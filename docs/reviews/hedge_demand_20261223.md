# Do token unlocks pay Kraken's perp longs? Hedging demand against the discount, 2026-01..09 (2026-12-23)

Unit HEDGEDEMAND of the Kiro edge campaign. Round R862 `hd_hedgedemand_v1` (gate 0, seen data): PREREG frozen in
its own commit (d99eca46b) and this Design section committed (9c507bbc9) before any statistic. Code
`scripts/hedge_demand.py` (18 known-answer tests in `tests/test_hedge_demand.py`); outputs
`docs/reviews/hedge_demand_20261223/`; lane record `experiments/hd_hedgedemand_v1/FINDINGS.md`.

## Résumé pour le propriétaire

- **L'hypothèse ne tient pas.** Rien ne montre que les détenteurs de jetons bloqués (équipes, fonds, fondations)
  paient les longs de Kraken en se couvrant. Le signe est inverse : plus une pièce va débloquer de jetons d'initiés
  dans les 90 jours, MOINS ses longs reçoivent sur Kraken (-2,2 bp/jour par écart-type, IC95 -3,2 à -1,3, négatif
  35 semaines sur 39). Les 19 pièces les plus exposées reçoivent -0,6 bp/jour, les 26 moins exposées +3,2.
- **Rien avant les déblocages.** Autour de 70 déblocages d'initiés (11 pièces), la décote ne se creuse pas avant
  (-1,4 bp/jour, t -0,6) et ne se reprend pas après ; les placebos donnent p 0,52 et 0,84. Ce test est faible : il
  ne verrait pas un effet de moins de 6 bp/jour.
- **Le calendrier n'explique pas la compression de 2026.** L'exposition des pièces tenues a baissé (6,0 % puis 0,9 %
  de l'offre en circulation sur 90 jours), comme la part Kraken (12,2 puis 2,9 bp/jour). Mais les pentes ont le
  mauvais signe : le calendrier prédit +1,2 bp/jour, alors que la part Kraken a perdu 9,3 bp/jour.
- **Les shorts ne grossissent pas avant les déblocages** (taille moyenne d'un short, t -0,15). Les 20 % de plus gros
  comptes y sont même moins shorts.
- **Conséquence :** pas de filtre « déblocages » pour le carry, et pas de prévision du déclin par le calendrier. Les
  gros shorts qui paient sont plutôt des teneurs de marché ou des arbitragistes couverts ailleurs (inférence, non
  testée). Neuf mois, un seul régime, données déjà vues : un diagnostic, pas une preuve.

## Design (committed before any statistic)

- **Hypothesis.** Holders of locked or vesting supply (teams, investors, foundations) hedge on Kraken's regulated
  venue by shorting perps, so they pay Kraken's longs. Then upcoming insider unlock supply predicts the coin's Kraken
  discount (funding paid to longs), the discount deepens before large insider cliffs and recovers after, and the
  2026 compression of Kraken's part of the gap (12.2 to 2.9 bp/day on held coins, KRAKENWHY §3) follows the calendar.
- **Data.** KRAKENWHY's panel (`scripts/kraken_who_pays.py::build_panel`, Kraken and HL rows before 2026-10-01 only)
  for the 109 Kraken PF_ perps listed on HL; DefiLlama emissions fetched 2026-12-23 with `scripts/fetch_unlocks.py`
  into `data/hedge_demand_20261223/unlocks/` (latest vintage, not point-in-time). Coins map by ticker with a price
  check; coins without a schedule are excluded, not set to zero.
- **Variables.** Per coin and ISO week: k_long_bp (the discount), gap_bp, Kraken share of the gap (ratio of sums);
  fwd_k_H = % of circulating supply unlocking in the next H = 30/60/90 days for class k (insider = insiders +
  privateSale, treasury = noncirculating, community = the rest named), its USD value, the last 30 days' unlocks;
  top-20% net short, average short size (OI / short accounts); controls log mcap, log volume, vol30, HL premium,
  log listing age, number of venues listing the coin.
- **Tests.**
  - T1: weekly Fama-MacBeth of k_long_bp on log1p(fwd_insider_90) + controls (z-scored), NW t (lag 13 weeks); H1
    holds at slope > 0, t >= 2.
  - T2: event study on R179's insider cliffs (>= 1% of max supply), days -60..-1 and 0..+30, coin and day fixed
    effects, clustered by coin and week; placebo dates (same coin, random dates; same dates, random coins), B = 200.
  - T3: the January-to-September change of the held coins' Kraken part, predicted by T1's slope times the held
    coins' change in unlock exposure; it explains the compression at >= 50% with a CI90 excluding 0.
  - T4: T2's design on average short size and top-20% net short.
  - Power: MDE at 80% from each primary SE (`lab.power`). Seventeen trials, read against 9,786,592 program trials.
- **Sample warning.** About 39 weeks, one regime, all of it already seen for other questions (never for this one).
  Survivor-only universe and a revised calendar: diagnostic only, whatever the sign.

## Data and checks

- **Coins.** 55 of the 109 kept (BTC, LTC and DOGE with zero insider unlocks); 46 have no DefiLlama schedule; 8 fail
  the frozen price check (JTO, ONDO, MNT, EIGEN, KAITO, SYRUP, XPL, MON) at ratios of 3.2-3.9 between the 2026-09-30
  close and the 2026-12-23 index price: the same tokens after the fourth-quarter fall. A sensitivity run keeps them.
- **Panel.** 2,142 coin-weeks over 39 weeks (about 55 coins a week), 14,998 coin-days; KRAKENWHY's panel unchanged,
  rows before 2026-10-01 only. 43.6% of coin-weeks have a positive 90-day insider unlock (90th percentile 7.9% of
  circulating supply, maximum 46%).
- **Checks.** On the 70 cliff days the documented insider series jumps by the cliff's token count (median ratio 1.00).
  Second source (`supply_check.csv`): CoinGecko's circulating supply (2026-12-23) over DefiLlama's documented supply
  has a median of 1.005, 41 of 55 coins within 0.8-1.25. DefiLlama counts 1.47-2.37 times more on 13 coins (UNI,
  SUPER, VIRTUAL, CRV, AXS, WLD, PUMP, PENDLE, HYPE, IMX, TRUMP, SAGA, ENS), so their unlock % is understated.

## T1. Cross-section: unlock-heavy coins get less from Kraken shorts

Weekly Fama-MacBeth, slope in bp/day of notional per cross-sectional sd, NW t (lag 13 weeks), weeks with a positive
slope out of 39 (`fm.csv`). The primary spec holds log mcap +1.40 (t 3.9), log volume -1.63 (t -3.7), vol30 +1.00
(t 2.8), HL premium -5.00 (t -3.3), log age +0.16 (t 0.3) and venues -0.74 (t -1.0); mean R² 0.35.

| Spec | Unlock slope | NW t | > 0 |
|---|---|---|---|
| **Primary**: log1p insider unlocks, next 90 days | **-2.24** (CI95 -3.16..-1.33) | **-4.82** | 4 |
| Next 30 / 60 days | -2.00 / -2.14 | -4.73 / -4.91 | 4 / 4 |
| Raw % / USD value (log1p) | -1.74 / -1.39 | -2.93 / -4.67 | 9 / 7 |
| Outcome: the whole gap | -2.04 | -4.74 | 4 |
| Outcome: Kraken share of the gap (a ratio, not bp; outliers where the gap is near 0) | +16.0 | +1.28 | 21 |
| Classes together: insider / treasury / community | -2.30 / +0.09 / +0.08 | -4.80 / +0.26 / +0.87 | 5 / 23 / 19 |
| Last 30 days' insider unlocks (next 90 days in the same spec) | -0.38 (-1.92) | -0.39 (-1.75) | 16 |
| With top-20% net short (-3.52, t -7.47) and log short size (+0.02, t 0.02) | -1.27 | -3.51 | 11 |

- Per log1p-% unit, the primary slope is -2.46 bp/day (CI90 -3.29..-1.62); without controls -2.15 (t -8.41, 1/39).
  By coin, the 19 most exposed coins (top third) average -0.6 bp/day to longs, the 26 least exposed (most at 0) +3.2.
- The sign is the opposite of hedging. It holds with the HL premium (demand common to both venues), Kraken listing
  age, market cap and volume as controls. Treasury and community unlocks carry nothing. **Sensitivity** (8 coins
  added, 63 coins): -1.18 (t -2.64, 12/39), weaker with the same sign.

## T2. Event study: no deepening before insider cliffs

- 70 cliffs under R179's rule (insiders + privateSale >= 1% of max supply), 11 coins, median 2.5% of circulating
  supply; coin and day fixed effects, two-way clusters by coin and ISO week (`event_study.csv`).
- Days -60..-1: **-1.45 bp/day** (SE 2.36, t -0.61, CI95 -6.07..+3.17); days 0..+30: -2.28 (t -0.82); post minus
  pre -0.83 (t -0.97), so no recovery either. The 15-day bins run from -2.8 to -1.1 (SE 1.2-3.4).
- Placebos, 200 each: p 0.52 (same coin, random dates; sd 6.8) and 0.84 (same dates, random coins; sd 1.4).
  Within-coin exposure (T2b, daily, coin and day fixed effects): -1.53 per log1p unit (t -1.22). Gap: -0.74 (t -0.32).
- **Weak design.** ENA, GRASS, SEI, STRK and ZRO unlock monthly, so all their days sit in a window and only their
  post-minus-pre contrast is identified; the levels rest on 6 coins. MDE 5.9 bp/day; power 0.21 at 2 bp/day.
  Sensitivity (86 events, 15 coins): +1.53 (t 0.47), placebo p 0.22 / 0.24; T2b +1.61 (t 0.92). Noise either way.

## T3. The 2026 compression does not follow the calendar

| Month 2026 | Jan | Feb | Mar | Apr | May | Jun | Jul | Aug | Sep |
|---|---|---|---|---|---|---|---|---|---|
| Held proxy, Kraken part, bp/day (= KRAKENWHY §3) | 12.2 | 7.1 | 9.4 | 12.6 | 20.9 | 18.1 | 8.1 | 9.2 | 2.9 |
| Held coins with a schedule (27-59% of held coin-days): 90-day insider unlocks, % circ | 6.0 | 3.7 | 1.4 | 0.4 | 0.5 | 1.2 | 1.4 | 0.9 | 0.9 |

- Both fall from January to September, but not together: exposure bottoms in April-May, when the Kraken part peaks.
  T1's slope turns the exposure change (-0.47 log1p units) into **+1.15 bp/day** (CI90 +0.76..+1.54), the
  within-coin slope into +0.72 (CI90 -0.25..+1.69). The actual change is **-9.28**: DOES NOT EXPLAIN.
- Dispersion (55 coins): the cross-coin sd of coin-month Kraken funding falls from 17.2 to 8.6 bp/day; the sd of
  the fitted unlock term only from 2.5 to 2.1.

## T4. No growth of large shorts before cliffs

- Log average short size (OI / short accounts), days -60..-1: -0.023 (t -0.15), NOT SUPPORTED (sensitivity +0.16,
  t 0.82). Top-20% net short: -0.098 (t -3.57) before, -0.106 (t -3.78) after: the largest accounts lean less short
  in the windows, against the hedging story (6 coins identify it).

## Verdict, implications and proposal

- **R862 NULL** (gate 0): H1 REVERSED, H2 NOT SUPPORTED, H3 DOES NOT EXPLAIN, H4 NOT SUPPORTED. 34 trials (17 frozen,
  17 in the sensitivity rerun) against 9,786,592 program trials; forecast F400 (P 0.12) resolves 0.
- **Who pays, narrowed.** The few large Kraken shorts (KRAKENWHY) do not sit on unlock coins and do not grow before
  cliffs. Market makers or basis traders hedging longs held elsewhere remain candidates, untested here.
- **No unlock filter for the carry and no decay forecast from the calendar.** Whether avoiding unlock-heavy coins adds
  to the carry's trailing-gap ranking was not tested. KRAKENWHY's alarm (held coins' 30-day Kraken part < 2) stays.
- **Proposal, not registered, nothing frozen:** a monitor of the reversed sign on Kraken after R569's window. Weekly
  FM 2027-07-05..2027-12-27 (26 weeks), the primary spec plus the trailing 4-week Kraken part, one read in January
  2028, calendar snapshot frozen before 2027-07-01. Power (`lab.power`, NW SE scaled to 26 weeks, MDE 1.42 bp/day
  per sd): 0.99 at the in-sample effect, 0.63 at half, 0.17 at the carry shrinkage of 0.18 (`truth_math_20261222.md`),
  so a monitor unless the effect holds. Other EEA venues (R566 PREREG §3; no `venues.csv` row): One Trading's shorts
  pay too, 5-10 bp under the index, and Bitstamp's longs pay; both are R566's lane (2026-10-01..12-21, nine coins, too
  few for a weekly FM of >= 15). OKX EEA X-Perps has HL's floor design; Deribit is reserved by R520 to 2027-05-21.

## What was not checked

Point-in-time calendar (2026-12-23 vintage, revised after the fact); survivor-only universe (listings of 2026-12-21);
nine months of one regime, all seen before for other questions; rows from 2026-10-01 (not read); who the large
shorts are; hedges on other venues, OTC or with options; hourly timing; linear vesting as events; Deribit's discount.
