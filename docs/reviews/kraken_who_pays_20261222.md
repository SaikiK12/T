# Who pays Kraken's perp longs? Positioning against funding, 2026-01..09 (2026-12-22)

Unit KRAKENWHY of the Kiro edge campaign. Code: `scripts/fetch_kraken_analytics.py`, `scripts/kraken_who_pays.py`
(tests `tests/test_kraken_who_pays.py`). Outputs: `docs/reviews/kraken_who_pays_20261222/`. Data:
`data/kraken_analytics_20261222` (provenance `docs/provenance/kraken_analytics_20261222.json`). Descriptive study on
seen data only. No round registered, no lane frozen, ids R620-R639 / M920-M939 / F420-F429 unused.

## Résumé pour le propriétaire

- **Qui paie ?** Les shorts de Kraken, mais pas « beaucoup de couvreurs ». Sur les pièces à décote, les comptes
  longs sont plus nombreux : 2,1 longs par short en médiane. Les deux côtés portent le même open interest, donc un
  short moyen y est 2,1 fois plus gros qu'un long moyen. Ce sont donc peu de comptes, et gros. Les données ne disent
  pas qui ils sont : couvreurs ou teneurs de marché couverts ailleurs. Les comptes suivent le funding (quand Kraken
  paie les longs, des comptes passent long dans la semaine) ; ils ne le causent pas.
- **Est-ce que ça va durer ?** Rien ici ne le dit. Sur les pièces que le carry choisit, la part payée par Kraken est
  passée de 12,2 bp/jour en janvier à 2,9 en septembre. L'écart entre pièces s'est resserré de 29,6 à 9,0 bp/jour.
  Ce resserrement touche toutes les pièces, sans lien avec la croissance de l'OI ou des comptes longs de chacune.
  L'hypothèse « le capital d'arbitrage arrive » n'est donc pas confirmée.
- **Quoi surveiller :** la part Kraken du gap des pièces tenues, sur 30 jours (§5b). En septembre 2026, elle était
  déjà près du niveau où il ne reste que le plancher Hyperliquid, qui ne paie pas après coûts ailleurs.
- **Pas de filtre de positionnement** : les signes se contredisent, et un test forward demanderait 337 à 1 347 jours.

## Data and checks

- **Analytics:** 109 Kraken PF_ perps whose asset trades on Hyperliquid's main dex (`universe.csv`; listings as of
  2026-12-21, so contracts delisted earlier are missing). Daily buckets of 8 types from the first served one
  (2023-03-07) to 2026-09-30, plus hourly long-short-info from 2025-12-01: 981 series, 1.64 M points, fetched at
  2 requests/s. Requests ask `to` = cut - 1 s, and `cut_series` drops in memory every bucket ending after 2026-10-01
  00:00 UTC. 0 buckets were dropped and 0 files hold a later bucket.
- **Internal identities, all 109 coins:** trade-volume = buy + sell taker volume (max error 7e-9);
  aggressor-differential = sell - buy (2e-9); long-short-ratio = long-short-info's `ratio` = long share (0
  mismatches). The daily long-short bucket is the day's last hourly value (29,418 of 29,418), an end-of-day snapshot;
  its correlation with the mean of the day's hours is 0.985.
- **Second source:** analytics volume / Kraken's own trade candles (`kraken/bars`): median 1.000, within 1% on 109 coins.
- **Funding:** `data/allvenue_funding` rows before 2026-10-01 only (pyarrow filter at read time), days with at least 20
  hourly settlements on both venues. Kraken has no interest term; Hyperliquid pays `(P + clamp(0.01% - P, ±0.05%))/8`
  per hour. Both were checked against the venues and a clean room (`funding_math_20261222.md`, `carry_audit_20261222.md`).
- **Panel:** 29,440 coin-days. `k_long_bp` = Kraken funding paid to longs = -1e4 × Σ rates (bp/day of notional).
  `gap_bp` = `k_long_bp` + Hyperliquid funding paid to shorts, the pre-cost carry of long Kraken / short HL.
  `net_short` = (short - long)/(short + long) accounts; `top_net` is the same among the top-20% accounts. HL's premium
  is identified only outside the clamp band (62% of HL hours paid the floor). OI and volume: contracts × Kraken close.

**Since long OI = short OI on any perp, "long-side OI" is total OI.** Kraken's only side-specific measure is account
counts, and long accounts / short accounts = (average short size) / (average long size).

## 1. Cross-section: what sits with deep discounts (Fama-MacBeth, 9 months, about 108 coins a month)

Each month, the coin's mean funding to longs (or gap) is regressed on regressors z-scored within the month. Cells give
the mean slope in bp/day per cross-sectional sd, its FM t over 9 monthly slopes, and the months with a positive
slope. **Nine months of one regime is a weak sample.** Monthly slopes of persistent characteristics are
autocorrelated, which inflates FM t.

| Regressor | Alone, k_long | Full spec, k_long | Full spec, gap | Full, k_long, 5% winsorized |
|---|---|---|---|---|
| Net-short share of accounts | **-5.29 (t -5.84, 0/9)** | -3.74 (t -3.22, 1/9) | -3.82 (t -2.88) | -2.44 (t -3.41) |
| Top-20% net-short share | **-4.52 (t -9.89, 0/9)** | -1.53 (t -1.42, 2/9) | -1.99 (t -1.77) | -1.18 (t -1.96) |
| Taker flow (buy - sell)/volume (= CVD change) | +5.24 (t 4.61, 9/9) | **+4.48 (t 4.75, 9/9)** | +4.08 (t 4.90) | +2.10 (t 2.72) |
| Liquidations / OI | | +0.97 (t 2.46, 8/9) | +0.51 (t 0.79) | |
| log(OI / volume) | | +0.91 (t 0.97) | +1.18 (t 1.00) | |
| Top-20% share of OI | -2.10 (t -2.29, 3/9) | | | |

The full spec also holds log volume (-0.74, t -0.48) and log listing age (-0.25, t -0.64); its mean R² is 0.20.
With the daily mean of the hourly net-short share, the coefficient is -3.62 (t -3.23). In medians, discount coin-months (571) have a net-short share of -0.36 (2.1 long accounts per short) and
top-20% -0.15. Premium coin-months (399) have -0.20 (1.5 per short) and +0.02. Taker flow is net selling in both
(-1.5% and -5.4% of volume), less so on discount coins.

## 2. Time series: positioning follows funding

Daily change of one variable on 7 lags of the other's change and 7 of its own, with the Kraken log-price change at
lags 0-7 as a control, coin fixed effects, covariance clustered by day (about 28,540 coin-days, 265 days).

| Test | Wald χ²(7), p | Sum of 7 lags (t) | Lag 1 (t) |
|---|---|---|---|
| Δ net-short leads Δ funding to longs | 41.7, p 6e-7 | +7.7 (t 0.29) | -39.6 (t -5.1) |
| Δ funding to longs leads Δ net-short | 26.2, p 0.0005 | **-0.00037 per bp (t -4.64)** | |
| Δ top-20% net leads Δ funding | 8.0, p 0.34 | | |
| Δ funding leads Δ top-20% net | 18.2, p 0.011 | -0.00036 per bp (t -3.07) | |
| Δ log OI leads Δ funding (gap) | 6.0, p 0.53 (6.3, p 0.50) | +14.5 (t 1.78) | |
| Δ log long accounts leads Δ funding | 46.0, p 9e-8 | +28.7 (t 1.41) | +33.1 (t 5.9) |

- **Funding changes lead account changes**, persistently: a 10 bp/day rise in funding paid to longs lowers the
  net-short share by about 0.004 within a week. **Positioning changes do not lead funding beyond one day.** The lag-1 terms are large, then reverse (7-lag sums
  about zero). Positioning is an end-of-day snapshot and the next day's funding comes from the same late-day premium,
  so lag-1 terms may be a timing echo. **OI changes lead nothing** (p 0.50-0.53).

## 3. The shrinkage is a compression across coins

| Month 2026 | Jan | Feb | Mar | Apr | May | Jun | Jul | Aug | Sep |
|---|---|---|---|---|---|---|---|---|---|
| Held proxy: gap, bp/day of notional | 12.5 | 6.0 | 6.7 | 12.7 | 22.5 | 18.9 | 9.6 | 10.3 | 5.5 |
| Held proxy: Kraken part (k_long) | 12.2 | 7.1 | 9.4 | 12.6 | 20.9 | 18.1 | 8.1 | 9.2 | **2.9** |
| Cross-coin sd of the coin-month gap | 29.6 | 26.4 | 21.1 | 17.8 | 20.2 | 16.2 | 12.2 | 12.8 | **9.0** |
| All 109 coins: mean gap | -4.8 | -3.3 | -3.8 | 2.2 | 4.4 | 4.5 | 1.9 | -0.2 | -1.1 |
| Long / short accounts, thousands | 13.4/5.5 | 10.9/5.8 | 11.6/6.3 | 11.8/6.7 | 13.6/7.0 | 12.8/6.7 | 14.8/7.7 | 15.6/8.7 | 18.3/9.2 |
| Kraken OI, all coins / held coins, $M | 373/5.8 | 224/3.9 | 245/3.8 | 285/3.3 | 302/1.8 | 262/1.8 | 290/2.1 | 349/6.7 | 426/21.5 |

- **The held proxy approximates the carry's selection, not R275's rule.** Each day it holds the top 20 coins by
  trailing 14-day mean gap (days t-14..t-1) above 1.37 bp/day (5%/yr). It is per unit of notional; R510's
  per-capital figures are about half of it, before costs.
- **The average gap did not shrink** (+0.61 bp/day per month, t 4.96, coin fixed effects). What shrank is the
  dispersion the selection feeds on, by a factor of 3.3. By September the held list had moved to larger coins.
- **Coin-level test of H2** (`convergence.csv`). The 71 coins at a Q1 discount lost 6.3 bp/day of funding to longs
  from Q1 to Q3, with OI up 37% and long accounts up 39%. Across them the loss is unrelated to OI growth (+0.31 per
  log unit, t 0.08; contracts +1.55, t 0.31) and to long-account growth (-0.14, t -0.02). It is larger where the
  net-short share rose (-18.4, t -1.93). For the whole gap the OI slope is -3.8 (t -1.79).
- **Elasticity of the gap to OI (= long OI).** Pooled within-coin on held coin-days: -6.3 bp/day per log unit
  (t -4.6), an elasticity of **-0.54** at the held mean of 11.5 bp/day (OI in contracts, with a trend: -0.49,
  t -3.6). Day clusters ignore within-coin serial correlation, so these t's are optimistic. The coin-level changes
  above are the cleaner test; they put the elasticity of Kraken's own discount at about zero.
- **Long accounts move with the gap the other way** (+14.2 per log unit, t 4.5, on held coins), as in §2.

## 4. Verdicts

- **H1, hedging demand with more net-short accounts and top traders on discount coins: rejected, strong.** The sign is
  the opposite in 8-9 of 9 months: -5.3 (t -5.8) for accounts, -4.5 (t -9.9) for the top 20%. It survives
  winsorizing, controls and the hourly measure. A weaker variant survives: a few large shorts pay (the average short
  is 2.1 times the average long on discount coins). Kraken publishes counts, not sizes per side, so the variant is
  consistent but not tested. "EEA hedgers" stays an inference with no evidence for or against it here.
- **H2, the shrinkage is arbitrage capital arriving on the long side: not supported, moderate.** The compression is
  broad. Coins whose OI or long accounts grew most did not lose more of their discount (t 0.08 and -0.02), and OI
  changes do not lead funding (p 0.50). Only the pooled level regression is H2-like (elasticity -0.54), and its t is
  inflated.
- **H3, neither: the reading this data supports, moderate.** Positioning by count is an effect of funding; takers buy
  relatively more on discount coins (+4.5/sd, t 4.75, 9/9). The decay is a market-wide convergence of Kraken's
  premiums that these series do not explain (market makers or cross-venue arbitrage, say; not identified).

## 5. Implications

**a. Positioning filter: not supported, so no lane.**
- In a predictive FM over 8 months, last month's net-short share adds nothing beyond last month's gap (-0.36,
  t -0.39). Last month's top-20% net adds -1.61 (t -2.58, 1/8 positive): it favours coins whose large accounts lean long.
- Among held coins the sorts disagree in sign: by yesterday's net-short share, high minus low is -3.90 bp/day
  (t -2.12; 9.7 against 13.6); by last month's share, among coins with a positive previous gap, +2.50 (t 3.08).
- About 97 regressions were run here (lab total `program_trials` 9,786,570), so t of 2-3 does not survive multiplicity.

**b. Decay alarm (owner's rule, outside the frozen reads).** Each week, take the coins R509/R510 hold and compute their
trailing 30-day mean Kraken funding paid to longs (bp/day of notional).
- Alarm when it stays below about 2 bp/day for a month. The pair then earns about Hyperliquid's floor (3 bp/day at
  zero premium, about 2.5 in Sep 2026), and floor-only pairs (Deribit, Bitfinex, dYdX long) netted -0.69 bp/day after
  costs in 2026 (`carrypool_20261222.md`). At R510's measured costs (about 1.06 bp/day of capital) plus cash (1.13),
  the whole gap needs about 4.4 bp/day of notional; the September proxy was 5.5 (Kraken part 2.9).
- Second gauge: the cross-coin sd of the coin-month gap (9.0 in September, from 29.6).
- Long-side OI growth on the book's coins is **not** a good alarm: it did not predict the discount loss at coin level
  (t 0.08) and leads nothing (p 0.50). `fetch_kraken_analytics.py` with a later cut feeds the gauge (the API serves
  history); that cut is for the owner's monitoring only, as the lab's 2026-10-01+ Kraken window stays reserved (R569).

**c. Power** (`lab/power.py`, daily held-book difference series, AR(1) design effect).
- Top-20% sort: effect 3.85 bp/day, sd 25.8, φ 0.10. 80% power needs 337 days at the in-sample effect and 1,347 at
  half; at 180 days, power is 0.57 and 0.23, and the MDE is 5.3 bp/day. Net-short sort: 362 and 1,447 days.
- The filter cannot be decided inside R569's 2026-10-01..2027-06-30 window at a realistic effect. **Proposal, not
  registered:** a monitor lane ranking R509's coins by yesterday's top-20% net, read after 2027-12, naming R569's overlap.

## What was not checked

- Position sizes by side, the side of liquidations, and who the accounts are (Kraken does not publish them).
  Survivorship: Kraken contracts delisted before 2026-12-21 are missing. Nine months, one regime, no out-of-sample.
- The held proxy is not R275's rule (no hysteresis, correlation guard or exits). Gaps are before costs. HL's premium
  is imputed inside the band. Pooled t's with day clusters ignore within-coin serial correlation. Lag-1 terms may
  reflect end-of-day snapshot timing; no hourly analysis beyond the hourly account counts.
- Nothing at or after 2026-10-01 was read, so the decay since September is unknown here.
