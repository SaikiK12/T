# FINDINGS: x_hometoken_v1 (R866). The home-venue token premium is NULL pooled (BNB on Binance runs the other way); the owner's hedged short book makes 0.63 bp/day, below the Livret A hurdle

**Verdicts (frozen rule, `PREREG.md`):** T1 **NULL** (decides M1261); T2 owner book **NULL** (label R866-T2, M1266);
premium capture descriptive (M1267); T3 descriptive (label R866-T3, M1268). Gate 0 on seen data only; nothing here is
a money decision (`docs/GATES.md`).

- **Registry:** R866, one row, 44 frozen cells (`results/summary.json` "trials"). Forecasts F490 (T1, p 0.20) and
  F491 (T2, p 0.15) resolved by F492 and F493 (0, 0). Methods: M1261 updated; M1266-M1268 new.
- **Reproduce:** PREREG sha256 `11f91507…` frozen in commit 365371619 after power and before any funding statistic.
  `OMP_NUM_THREADS=1 python scripts/run_x_hometoken.py run` (one start, 42.3 s, 2026-12-23 14:39:34 UTC); the
  script's, `lab/hometoken.py`'s, STAKEALTS' replay and `lab/yieldtri.py`'s sha256 are in `results/summary.json`.
  Post hoc: `scripts/x_hometoken_posthoc.py` -> `results/posthoc.json` (decides nothing). Tests:
  `tests/test_x_hometoken.py` (6 known-answer tests).
- **Data:** `allvenue_funding` funding and bars filtered `< 2026-10-01` in pyarrow. Instances: HYPE/Hyperliquid,
  LIT/Lighter, DYDX/dYdX v4, BNB/Binance. ASTER is out (no Aster venue in the panel); OKB, BGB, GT, MX, KCS, LEO
  have no own-venue perp with a Binance/OKX reference in the panel.

## T1: the home premium (bp/day of notional; 2,134 token-days, 2025-01..2026-09)
| Series | Pooled mean | SE (token x week) | t | 2026 mean (t) | HYPE | LIT | DYDX | BNB |
|---|---|---|---|---|---|---|---|---|
| **(a) home - reference venues** | **+1.20** | 0.78 | **1.53** | +2.60 (1.59) | +1.24 (4.70) | +2.04 (3.04) | +2.56 (1.55) | -0.56 (-4.60) |
| **(b) home - home top-20 median** | **+1.46** | 1.17 | **1.24** | +2.68 (1.36) | +1.28 (4.06) | +1.79 (3.54) | +3.89 (2.36) | -0.95 (-4.54) |
| did: (a) - top-20's own (home - ref) | +0.94 | 0.97 | 0.97 | +2.30 (1.25) | -0.06 (-0.27) | +1.03 (1.65) | +3.22 (1.96) | -0.44 (-3.60) |

Per-token cells are means with Newey-West t (lag 14).

- **NULL:** both pooled means are positive but t 1.53 and 1.24 are below 2. Power was 80% at 2.22 and 3.33 bp/day
  (`power.json`). Four token clusters set the SE: three DEX tokens sit above, BNB below.
- **HYPE:** its premium on Hyperliquid (+1.24) is Hyperliquid's venue-wide gap. The did is -0.06: Hyperliquid's
  top-20 coins also fund about 1.3 bp/day above their Binance/OKX funding. HYPE's longs pay more than other coins'
  longs on every venue, by about 1.3 bp/day (y_b - did). So the premium belongs to the token, not to its home.
- **LIT:** the premium is the launch. In the 11 days after the TGE (2026-01-03..13), (a) averages +15.9 and (b) +10.4.
  On the other 260 days they are +1.46 and +1.43 (T3).
- **DYDX:** 2025 has none ((a) -0.96, (b) +0.43). In 2026 it is large ((a) +7.26, (b) +8.52, did +7.84), while
  dYdX was thinning out (R876: dead books on wound-down markets; DYDX-USD itself is in final settlement today, a
  live spec read). Depth and capacity were not checked.
- **BNB:** Binance's own token pays less on Binance than on OKX, and less than Binance's top 20, every year.
- **Post hoc, without BNB** (`results/posthoc.json`, 3 token clusters): (a) +1.95 (t 4.02), (b) +2.49 (t 2.70),
  did +1.54 (t 1.31). The frozen list included BNB by the brief's rule, so this decides nothing. It says the DEX
  tokens carry a premium, but most of it is either a venue-wide gap (HYPE) or one episode (LIT's launch, DYDX 2026).

## T2: money (bp/day of capital, H = 0.679 after-tax Livret A hurdle)
Owner book: short home perp + spot (HYPE on HL spot; LIT, DYDX on OKX spot), equal weight. C3 hazard on all capital
0.712 + wrong-way 0.334 at L 1 (crash 0.934, FTT 2022-11-05..14).

| Cell | 1x | **2x** | 3x | NW t (net - H) at 2x | 2026 at 2x |
|---|---|---|---|---|---|
| **Owner book, L 1 (decides)** | 0.72 | **0.63** (SE 0.31) | 0.55 | **-0.15** | 1.25 (SE 0.66) |
| Owner book, L 2 | -1.33 | -1.54 (SE 2.42) | -1.75 | -0.92 | -4.00 |

- **NULL:** t -0.15 < 1.96, and the 3x net 0.55 < H. The 2026 net 1.25 > H passes its clause, but the rule needs
  all three. 2025 alone: 0.17.
- After the 31.4% tax at L 1, 2x: 0.43 bp/day = **1.58%/yr against the Livret A's 1.70%**. 2026 alone: 3.1%/yr,
  nine months, one of them carrying LIT's launch.
- **Per instance, L 1, 2x:** HYPE +0.78 (t 4.23; funding +1.93, costs -0.11, hazards -1.04), DYDX +0.84 (t 0.94),
  LIT +0.43 (t 1.80, from 2026-01-16). Hazards take more than half of every instance's gross.
- **L 2:** HYPE +1.16 (t 4.84) and LIT +0.69 (t 2.27), but DYDX -6.26: one short liquidation (book liq leg -7.34).
- **Premium capture** (short home perp, long OKX perp; not open to the owner), L 1, 2x: HYPE -0.40 (t -2.85), LIT
  +0.12, DYDX +0.39, BNB -1.40. L 2: HYPE -0.32, LIT +0.73, DYDX -9.86 (1 liquidation), BNB -2.11. A 1-2 bp/day
  premium on half the capital does not pay a 1.05 bp/day hazard on all of it.

## T3: events (descriptive; window +-7 days, LIT 0..+14)
| Token, events | n in / out | (a) in - out (t) | (b) in - out (t) |
|---|---|---|---|
| DYDX, 4 buyback proposals (225, 231, 304, 313) | 49 / 589 | -4.22 (-2.95) | -5.05 (-3.47) |
| DYDX, 6 Surge points proposals (331..390) | 90 / 548 | -2.20 (-1.27) | -2.37 (-1.38) |
| LIT, TGE 2025-12-30 (C41) | 11 / 260 | +14.47 (2.75) | +9.02 (9.19) |

- dYdX's buyback votes came with a lower home premium, not a higher one. The LIT launch is the only event with a
  rise. One TGE is one episode, not a rule.

## Checks and second sources
- **Venue's own published funding vs the panel** (`results/posthoc.json`; requests end before 2026-10-01, sha256
  recorded): dYdX indexer `historicalFunding` DYDX-USD, 100 hourly settlements before 2025-06-08: max |diff| 0 once
  the API stamp is moved back one hour (the panel stamps an hour by its start, as STAKEALTS found for HL). Lighter
  `fundings` LIT, 94 hours on 2026-03-01..05: max |diff| 0 with the same shift. Sign conventions agree.
- BTC daily funding correlates with Binance's at 0.32 (Lighter), 0.42 (dYdX), 0.54 (HL), 0.64 (OKX): positive for
  every venue, so no venue's sign is flipped.
- **Price rule set before the freeze:** dYdX's DYDX trade candles carry stale prints (open 0.120 vs OKX 0.337 on
  2025-10-11; basis SD 540 bp/day). Every T2 leg is therefore marked on OKX perp bars, so the basis is 0.
- Repo checks: see the commit message of the final commit.

## Not checked
- Cross-venue basis risk (OKX marks for every leg), long-leg crash liquidation in the premium-capture rows, book depth
  and capacity on Lighter and dYdX.
- Owner access from France to Hyperliquid spot, Lighter and dYdX. The OKX and Binance fees are assumptions
  (`static/static_facts.json`).
- Today's contract specs are applied to the whole sample, and Hyperliquid spot bars are not held.
- No Aster and no Bybit. HYPE and BNB have no hashed in-window buyback or points dates, so T3 covers DYDX and LIT
  only.
