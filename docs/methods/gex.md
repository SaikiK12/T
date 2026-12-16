# Dossier: dealer gamma (GEX) and signed option flow

Started 2026-12-02 after the owner's remark (CLAUDE.md rule 16, L080). Room reports in `docs/reviews/room_20261202/`.
I checked the quotes marked ✓ on the downloaded texts myself.

## 1. The original source (SqueezeMetrics; `reader_gex_original.md`)
- **"Gamma Exposure (GEX)", white paper 2016, revised 2017,** 8 pages. https://squeezemetrics.com/download/white_paper.pdf
  - **Definition:** call GEX = Γ × OI × 100; put GEX = Γ × OI × (−100); summed over strikes and expiries.
  - **Sign assumption:** dealers are long the calls and short the puts. This is a fixed assumption, not a measurement
    ✓ (the put is "assumed to be held short by a market-maker").
  - **Units:** shares per one-point move; in dollars for the S&P 500.
- **Its evidence is thin.**
  - One scatter of the S&P 500's next-day return against GEX.
  - Quartile standard deviations: 0.55% against 0.85% for one day.
  - No table, no test, no out-of-sample.
- **"The Implied Order Book", 2020.**
  - It infers the dealers' side from trades and checks it against the next day's change in open interest.
  - It adds GEX and VEX (vanna) as a **sum**: "Let's add GEX and VEX together".
  - It shows no formula for price impact; there are scatterplots only.
  - Its worked example ($393 per point) does not reproduce: the room finds about $574.
- **"Short is Long", 2018 (DIX, the dark-pool index).** DIX ≥ 45% gives a 60-day mean return of 5.3%, against 2.8%
  over all days. No period and no out-of-sample are given.
- **Not in any of the three:** the "zero gamma" or flip level, and any product of GEX with flow or with DIX. The mix
  the owner describes comes from traders and other vendors, not from the original papers.

## 2. The best papers on the mechanism
| Source | The result that matters | Where |
|---|---|---|
| Baltussen, Da, Lammers, Martens (JFE 2021), full text read in November | S&P 500 futures 1996-2020: last half hour on the rest of the day. When the previous day's net gamma is negative, slope 6.63 (t 4.78, R² 3.58%); when positive, 0.82 (t 1.03). The extension to 2020 uses SqueezeMetrics' GEX | `research/intake/idea_wave8_20261112.md:56-63` |
| Barbon, Buraschi, "Gamma Fragility" (2021) | Gamma imbalance divided by daily volume. Intraday autocorrelation at 5-60 minutes is positive when dealers are short gamma and negative when they are long (5-minute coefficient −1.814, t −4.83). The gamma × low-liquidity interaction has t −7.6 | `room_20261202/reader_gamma_fragility.md` |
| Ni, Pearson, Poteshman, White (2006 draft of RFS 2021) | Rebalancing by net option writers raises \|r\|: one SD gives about 37 bp on a mean of 310 bp. Magnitude only | same report |
| Frey-Stremme, Sircar-Papanicolaou, Platen-Schweizer | Effective volatility σ/(1 − κ). Volatility only; none predicts the direction | `room_20261202/reader_feedback_theory.md` |
| Tóth et al. 2011; Bouchaud-Farmer-Lillo 2008; Patzelt-Bouchaud 2018 | Impact is a square root, I = Yσ√(Q/V), not linear. It is transient: the kernel decays as l^(−β), β ≈ 0.25. The slope of a regression on aggregated flow falls with the bin size (∝ N^(−0.25)), so an hourly λ is the smallest one could measure | `room_20261202/reader_impact_law.md` |
| Donier-Bonart 2015, on Bitcoin | δ ≈ 0.5 ✓ and Y ≈ 0.9 ✓ ("Y-ratio … of Y ≈ 0.9"). About a third of peak impact decays afterwards | same report; `arXiv:1412.4503` p.8 |
| Alexander, Deng, Feng, Wan (arXiv 2109.02776, Deribit 2019-2021) | Signed, delta-weighted option imbalance has "no predictive power for returns over the next interval" ✓ (1 h, 1 d, 5 d). It does predict implied and realized volatility at 1 h and 1 d (Table 5). Takers sell out-of-the-money options and buy at-the-money ones | `room_20261202/reader_crypto_optflow.md` |
| Alexander-Imeraj (Quant. Finance 2023) | Deribit's option market makers say they "only use the Deribit futures platform" for delta hedging. The quote is in the paper (room reader); its source is private correspondence that no one can check | same report |
| Glassnode, "Gamma exposure" (vendor) | Assumes the maker is the dealer, as a stated modelling choice. Says the equity convention (OI with fixed signs) fails in crypto | same report |

## 3. The field's precise variants
- **The equity convention:** OI-based GEX with fixed signs (SqueezeMetrics).
- **The crypto convention:** flow-based, maker read as dealer (Glassnode, the lab).
- **What traders compute from it:**
  - the gamma profile across prices;
  - the zero-gamma (flip) level and spot's distance to it;
  - call and put walls;
  - GEX + VEX;
  - 0DTE gamma;
  - the change in GEX.
- **The horizon** is intraday (5-60 minutes) in Barbon-Buraschi, and the last half hour in Baltussen.
- **The normalization** is daily volume (Barbon), market cap (Ni et al.), or the window where the hedge must trade
  (the lab's own Fermi rule).

## 4. Every lab test (`room_20261202/audit_gex_choices.md`, with my checks)
| Test | Rung | Target and horizon | Hedging venue read | Verdict |
|---|---|---|---|---|
| R292 | Total flow GEX, Black-76 at the last IV, makers = dealers, /daily volume | next-day RV; lag-1 autocorrelation of the next day's 24 hourly returns | Binance perp | NULL (DM t −1.23) |
| R295 | Signed flow alone (M311, M313) | returns 1/4/24 h | Binance perp | NULL |
| R296 | Expiry positions (M303, M309, M317) | Friday 07:30-10:00 | Binance perp | NULL |
| R416 | SqueezeMetrics GEX (S&P 500) applied to crypto | BTC/ETH RV, next US session | Binance | NULL |
| R528 | No gamma: unconditional closing momentum | ES 15:00-16:00 | CME | NULL (B +0.78 bp, t 0.76) |
| R538 | Linear hourly κ, Binance λ, mix with D | hourly impact, next hour | Binance perp | T1-T3 NULL; T1m REJECTED at its own linear size |
| R539 | SqueezeMetrics' GEX < 0 the day before, Baltussen's conditioning | ES 15:00-16:00 on the move to 15:00 | CME | T1 NULL, T2 FAIL, T1m UNDECIDED; replication flag met through 25 crash days of 2020 only |
| R540 | Barbon-Buraschi's design: daily 5-minute autocorrelation on dealer gamma at 00:00 UTC / 21-day ADV, square-root size; all positions and without blocks | ac of 5-, 15-, 30-minute returns, day d | Binance perp | T1 and T1x NULL (t 0.17, 0.40); T1m REJECTED: more than about 2% of the mechanical size excluded |

## 5. The ladder
| Rung | What it fixes | Data | Status |
|---|---|---|---|
| a | GEX total, daily | held | climbed (R292) |
| b | Signed flow alone, returns | held | climbed (R295). The literature agrees: no return effect |
| c | Linear hourly multiplier | held | climbed (R538) |
| d | The original quantity on its own market, conditioning as in Baltussen: ES last hour on the day's move, split by the previous day's SqueezeMetrics GEX < 0 (M451; "blocked for data" until the lab held SqueezeMetrics' GEX) | held (`data/squeezemetrics`, `data/databento/es_1h`) | **climbed (R539):** replication flag met through 25 crash days of Feb-Apr 2020 only (without them slope 1.25, t 0.35); post-publication no significant continuation (+2.9, t 0.6), 2022's 97 scored negative days a null (−2.3, t −0.6). Next on this rung: the true last half hour (minute bars, $9.7-21, the owner's call) |
| e | Barbon-Buraschi on crypto: 5-60 minute autocorrelation by dealer gamma | `data/klines_5m` (2023-01..2026-09) | **climbed at 5 minutes (R540):** NULL in 2024-26 (T1 t 0.17, T1x 0.40); a slope above about 2% of the lab's square-root mech is excluded. 15 and 30 minutes were reported only (t −0.31, +1.13) and stay open. The 60-minute version was R292's (NULL) |
| f | Square-root impact instead of linear: the feedback at the real hedge size | held plus 5-minute bars | partly climbed in R540 (the square-root size at 5 minutes, rejected); the hourly square-root version is open |
| g | The hedging venue: Deribit futures and perp prices and flow | Deribit public trades for BTC/ETH futures (not held) | open |
| h | Signed flow → implied and realized volatility (Alexander et al.'s own target), mixed with gamma | held (hourly IV per instrument) | open |
| i | Change in GEX, not its level | held | open |
| j | Zero-gamma distance from the gamma profile (`lab/exposure.py` `gamma_profile`, `zero_gamma`, never used in a test) | held (hourly positions) | open |
| k | Sticky-strike against sticky-delta surfaces | held IVs | open |
| l | 0DTE and daily expiries (M440) | chain recorder from 2026-10-29 | open, forward only |
| m | Block sides: maker ≠ dealer for blocks | no source records the block side | open, no data |
| n | Single stocks with heavy short-dated OI (TSLA: gross gamma about 18% of daily volume) | OPRA via Databento: held for one day only; more is the owner's call | open |
| o | Adams, Dim, Eraker, Fontaine, Ornthanalai and Vilkov (SSRN 5641974), market makers' net gamma from Cboe Open-Close volumes by trading capacity, every 10 minutes. Table 7, read on the page 2026-12-16: ES momentum returns in the top net-gamma quartile are −1.144 bp at 60 minutes and −2.158 at 120 (Q4−Q1 −1.777 at 60 minutes, t significant at 1%), 2018-2024, RTH. The paper's 10-minute effect is insignificant | Cboe Open-Close intraday (not held; not a live retail feed, assumed); the proxy is daily SqueezeMetrics GEX on ES hourly bars (held), register GX6 | open: the proxy rung is registered as GX6, the true rung needs the Cboe purchase |

## 6. Retained (one line each)
- The original GEX fixes the dealers' signs by assumption (long calls, short puts). Crypto flow-GEX fixes them by
  "maker = dealer". Neither has been measured.
- No original paper multiplies GEX with flow. The owner's mix is the traders' version, closest to Baltussen's
  conditioning.
- Signed option flow predicts volatility, not returns (Alexander et al.; R295 and R538 agree).
- Deribit's makers say they hedge on Deribit futures (one private remark, quoted by Alexander-Imeraj). If so, the
  crypto tests (R292, R295, R296, R416, R538) read Binance, which is not the venue where the hedge trades. The
  remark says nothing about CME (R528, R539).
- Impact follows a square root and is transient. A linear hourly λ misstates the feedback: too large at large
  hedges (the law is concave), and too small at short re-hedge intervals (the slope falls as N^(−0.25) with the
  bin, Patzelt-Bouchaud p.5). The size of the error has not been measured here.
- R292's "0.13% of volume" used the daily volume. Measured against the hour in which a hedge must trade, the same
  hedge is about 3-6% (the auditor's inference from R292's own numbers), above the 0.5% stop.
- Negative-GEX days on the S&P 500 were 41% of 2022 and 0.4% of 2024 (`data/squeezemetrics`, computed 2026-12-02).
  The conditioning has supply only in some years.
- M308 specified a 1-4 h autocorrelation. R292 tested only the lag-1 autocorrelation of the next day's 24 hourly
  returns (`experiments/dealerflow_v1/PREREG.md:104-105`), yet the row reads TESTED
  (`room_20261202/audit_gex_choices.md:74-76`).
- R539: on the S&P 500, the GEX split of the close appears in 25 crash days of Feb-Apr 2020 (slope 25, t 3.2) and
  not on the other scored negative days (2011-2019: 140 days, slope 1.25; 2022: 97 days, slope −2.3).
- A hypothesis to test, not a retained fact: GEX matters only in crashes, where 1/(1 − κ) can be large. One episode
  cannot test it; rung e on crypto has many more large-move days.
- R540: at 5 minutes on Binance, the frozen test of Deribit dealer gamma on BTC and ETH autocorrelation is NULL
  (2024-26, 2,008 coin-days). A slope above about 2% of the lab's square-root mech (about +0.2 at the median; Y 0.9
  assumed from metaorders) is excluded. That bounds the lab's model, not the dealers' true hedging. With R538
  (hourly, linear), the lab's mechanical model has failed at its own size at two horizons.
- Barbon gives the equity effect per standard deviation ("a decrease in autocorrelation between 1.5% and 2%", PDF
  p.22); Table VI's caption does not say the regressor is standardized. Read with Table I's spread (10-90%: −15% to
  +37% of ADV), it is far below the mechanics, by my own assumed conversion (L081). A mechanical Fermi is an upper
  bound; the field's measured elasticity is the size to plan power on.
- What is left for direction in crypto is the hedging venue (g). Volatility (h) is where a crypto paper found an
  effect, and it is the next rung with held data.
