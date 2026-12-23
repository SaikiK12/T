# Home-venue token funding premium (H-HOME): R866 NULL; the owner's hedged short book makes 1.58%/yr after tax against the Livret A's 1.70%

## Résumé pour le propriétaire
- **La question.** Le jeton d'une plateforme paie-t-il plus de « funding » chez lui ? C'est le cas de HYPE sur
  Hyperliquid, de LIT sur Lighter, de DYDX sur dYdX et de BNB sur Binance. Les clients d'une plateforme achètent son
  jeton avec effet de levier : par fidélité, pour les points, pour le récit des rachats. Si cette prime existe, on
  peut l'encaisser en vendant le perp du jeton chez lui, couvert par un achat du même jeton.
- **Le résultat.** Il n'y a pas de prime « maison » prouvée. Sur 2025-01..2026-09, l'écart moyen vaut +1,2 et +1,5
  point de base par jour selon la mesure, sans être significatif (t 1,5 et 1,2 ; il faudrait 2).
  - BNB va dans l'autre sens : son funding est plus bas chez Binance qu'ailleurs.
  - HYPE paie plus que les autres jetons partout, pas seulement chez lui.
  - LIT ne paie une grosse prime que pendant les 11 jours qui suivent son lancement.
  - DYDX ne paie qu'en 2026, quand dYdX se vidait.
- **L'argent.** On vend le perp du jeton chez lui et on achète le jeton au comptant (HYPE sur Hyperliquid, LIT et
  DYDX sur OKX). Le livre rapporte 0,63 pb/jour du capital à coûts doublés, soit **1,58 %/an après la flat tax,
  contre 1,70 % pour le Livret A**.
  - 2026 seul fait mieux (3,1 %/an sur 9 mois), mais l'année inclut le lancement de LIT.
  - Le risque de faillite de la plateforme, compté avec la chute du jeton qui l'accompagne, coûte plus de la moitié
    du gain brut.
- **Ce que ça change pour vous : rien à faire.** Le Livret A reste meilleur et sans risque. Cette piste est classée NULL.

En une phrase : le jeton d'une plateforme ne paie pas assez de prime chez lui pour battre le Livret A, une fois le
risque de faillite de la plateforme compté.

## Technical summary
- Lane `experiments/x_hometoken_v1`, R866 (44 frozen cells), PREREG sha256 `11f91507…` frozen in 365371619 after a
  dispersion-only power step. M1261 is MENDELEEV2's K38 (`docs/reviews/edge_table_round2_20261223.md`). It grew out
  of STAKEALTS R872 T2, where 87.5% of HYPE's hedged-staking gross is funding paid by HYPE longs.
- **Instances:** HYPE/Hyperliquid, LIT/Lighter, DYDX/dYdX v4, BNB/Binance. References are Binance and OKX (no Bybit
  in the panel). ASTER is excluded because the panel holds no Aster venue.
- **T1 (decisive), NULL.** Pooled token-day means with token x week two-way clustered SEs:
  - (a) home minus reference venues: +1.20 bp/day (t 1.53);
  - (b) home minus the home venue's top-20 median: +1.46 (t 1.24);
  - power: MDE80 2.22 and 3.33.
- **Per token** (NW t):
  - HYPE: (a) +1.24 (4.70), (b) +1.28 (4.06), but a did of -0.06. HL's top 20 fund +1.3 above their CEX funding, so
    the cross-venue part is HL's venue gap. HYPE's extra cost is token-wide, about 1.3 bp/day on every venue.
  - LIT: +2.04 and +1.79. The launch (first 11 days: +15.9 and +10.4) carries it; the rest is +1.46 and +1.43.
  - DYDX: 2025 (a) -0.96, (b) +0.43; 2026 +7.26 and +8.52, while dYdX thinned (R876).
  - BNB: -0.56 (t -4.60) and -0.95 (t -4.54).
  - Post hoc without BNB: (a) +1.95 (t 4.02), (b) +2.49 (t 2.70). This decides nothing.
- **T2, owner book (decides M1266), NULL.** Short home perp with a spot hedge, L 1, 2x costs, C3 hazard 0.712 plus a
  wrong-way allowance of 0.334 (FTT's 93.4% fall at FTX):
  - 0.63 bp/day of capital (NW SE 0.31, t vs H -0.15); 1x 0.72, 3x 0.55; 2026 1.25; 2025 0.17;
  - at L 2: -1.54 (one DYDX short liquidation);
  - premium capture (short home, long OKX perp; not open to the owner): HYPE -0.40, LIT +0.12, DYDX +0.39, BNB -1.40
    at L 1.
- **T3 (descriptive).** dYdX buyback votes: home premium -4.2 / -5.0 bp/day inside +-7-day windows (t -2.95 / -3.47).
  Surge points votes: -2.2 / -2.4. LIT's TGE: +14.5 / +9.0. Buyback narratives did not raise the premium; one launch
  did.
- **Checks:**
  - The dYdX indexer and Lighter's own funding endpoints match the panel exactly (max |diff| 0) after the one-hour
    stamp shift.
  - BTC funding signs agree across venues.
  - dYdX's stale DYDX trade candles led to OKX marks for every T2 leg. This rule was fixed before the freeze.
- **Not checked:** cross-venue basis, book depth and capacity (Lighter and dYdX), owner access to HL spot, Lighter and
  dYdX, and the OKX and Binance fees (assumed).
- **Next instance worth a look, not a test:** a new venue token's launch window, as LIT's first two weeks show. It is
  one episode; the radar (RADAR2's machinery step) could flag TGEs of perp-DEX tokens with a home perp.

Details: `experiments/x_hometoken_v1/FINDINGS.md`, `results/summary.json`, `results/posthoc.json`.
