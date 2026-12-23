# Thin-coin Kraken funding history: can the paying half of CARRY_KHL be tested in 2024-2025? (R925, 2026-12-23)

## Résumé pour le propriétaire
- **Réponse en une phrase : non, on ne peut pas savoir avec des données gratuites si la partie du carry qui rapporte
  (les petites cryptos) rapportait déjà en 2024-2025 ; elle n'est visible qu'en 2026.**
- Pourquoi la question compte. Le carry Kraken/Hyperliquid (CARRY_KHL) est la seule stratégie du labo qui gagne
  quelque chose.
  - En 2026, il rapporte 6,17 points de base par jour à 2x, et 97 % de ce gain vient de petites cryptos qui
    s'échangent moins de 100 000 $ par jour sur Kraken.
  - Le lot précédent (R920) a reconstruit les taux de Kraken pour 2024-2025, mais seulement pour les cryptos liquides.
    Sur cette moitié liquide, le carry gagnait +0,62 pb/jour, soit moins que le placement sans risque (1,13 pb/jour).
- Ce que j'ai essayé. Kraken calcule son taux à partir d'un « prix d'impact » : le prix moyen pour acheter ou vendre
  une taille fixe dans le carnet d'ordres. Les données gratuites ne donnent que des bougies horaires : le prix de
  marquage, l'indice et les derniers échanges.
  - J'ai testé 11 façons de recalculer le taux à partir de ces bougies, sur décembre 2025-mars 2026, en comparant avec
    les taux publiés par Kraken.
  - La meilleure reste celle de R920 (le prix de marquage). Les prix des derniers échanges n'apportent rien.
- Résultat sur avril-mai 2026, avec des règles fixées avant de regarder ces mois :
  - la corrélation entre le taux recalculé et le vrai taux est de -0,08, alors qu'il fallait 0,90 ;
  - même dans le tiers le plus liquide des petites cryptos, elle n'est que de 0,67.
  - Le test s'arrête donc là, comme prévu : je n'ai pas téléchargé 2024-2025 et je n'ai calculé aucun gain.
- Pourquoi ça échoue. Sur un carnet très mince, le prix d'impact saute quand un côté du carnet se vide. Les taux
  publiés vont de -160 à +349 pb/jour, alors que les bougies ne voient que -90 à +37. Cinq cryptos (NEIRO, KAITO,
  BRETT, MELANIA, RSR) font 61 % de l'erreur. Ce sont justement ces jours extrêmes que la stratégie choisit.
- Capacité (à titre indicatif). Avec 10 000 € à 2x, une jambe fait environ 535 $. C'est moins de 1 % du volume
  quotidien sur la petite crypto médiane en 2024-2025 (coût estimé environ 12 pb). Avec 50 000 € à 2x, une jambe fait
  2,4 % du volume médian (environ 15 pb), et jusqu'à un sixième du volume sur les plus minces.
- Ce que ça change pour vous : rien ne passe à l'argent réel.
  - La seule preuve hors de 2026 pour la partie qui rapporte reste le portefeuille papier en cours (R509/R510 :
    3,97 pb/jour nets à 1x sur 30 jours). Il faut le laisser tourner jusqu'à sa lecture prévue.
  - Pour l'épargne, le Livret A (1,70 %/an net d'impôt) reste la référence à battre.

## Question
R920 (`experiments/x_krakenhist_v1/FINDINGS.md`) rebuilt Kraken's PF_ funding for 2024-01..2025-12-16 from the 1h
mark and index candles. That rebuild only works on liquid coin-days (trailing 30-day median Kraken volume >= $250k).
R925 asks whether thin coin-days can be rebuilt from public, bounded candles (adding charts v1 `trade` candles). If so,
it tests whether the whole CARRY_KHL book beat cash out of time.

## Design (PREREG `b993f26f`, frozen 197eec93a; `experiments/x_thinhist_v1/PREREG.md`)
- **Calibration:** thin coin-days, n = 24 regime. Fit on 2025-12-17..2026-03-31 only. 11 candidates: mark OHLC4,
  trade close, trade HLC3 and trade HL2 premiums over the index, each raw and affine, plus a volume-gated trade/mark
  blend and a two-factor fit. The proxy was picked by the lowest fit-window daily MAE, a rule fixed before any number.
  The validation months were not scored before the freeze.
- **Gate (fixed before any number):** daily corr >= 0.90, sign of the daily D >= 0.85 and |ME| <= 1.37 bp/day, on
  2026-04-01..06-01. It must pass pooled and in each liquidity tercile within the thin coins (cut points $19,250 and
  $101,327 a day, set on the fit window).
- **Tests:** T0 is the gate. T1 is R275's book on all coins out of time, against cash, run only if T0 passes. T2 is a
  capacity label.
- **Power:** a T1 pass would need a mean of about 2.41 bp/day at 2x (MDE80 of the excess 1.82 bp/day over 696 days).
- **Forecasts at the freeze:** F928 T0 PASS p = 0.03; F929 T1 PASS p = 0.01.

## Results
- **T0 FAIL** (`experiments/x_thinhist_v1/results/t0.json`), 71 coins, 4,089 thin coin-days:
  - pooled: daily corr **-0.075**, ME -2.12, MAE 14.2 bp/day, sign of D 0.885;
  - terciles: corr -0.17 (< $19k a day), 0.70 ($19k-101k) and 0.67 ($101k-250k); no cell reaches 0.90.
  - Post hoc, all 11 candidates on the same cells: none passes. The best is affine trade close at corr 0.26.
  - The affine trade fits put a slope of about 0 on the trade premium (-0.003 for the close), so last trades carry no
    information about the impact mid here.
- **Post hoc** (`results/posthoc.json`):
  - The median coin is tracked (per-coin corr 0.89; 49% of coins reach 0.90).
  - 8.4% of thin coin-days hit the 0.25%/h cap in at least one hour. Without those days the corr is 0.40.
  - Five coins hold 61% of the absolute error; without them the corr is 0.46.
  - Published thin rates span -160..+349 bp/day (1%..99%), against -90..+37 for the rebuild.
- **T1 not run** (PREREG): no out-of-time trade candle was fetched and no carry P&L was computed.
- **T2 (label)**, thin coin-days of 2024-01..2025-12-16 (25,490 coin-days, 89 coins, median V $111k a day):
  - median Q/V 0.10% at 2k EUR and 2x, 0.48% at 10k EUR, 2.4% at 50k EUR;
  - cost at the median 10.6, 11.9 and 14.8 bp, against R510's measured 18 bp;
  - in 2026 the thin coins were thinner (median V $73k; 50k EUR at 2x: Q/V 3.7%, 16.0 bp).

## Verdict and meaning
**R925 NULL.** The method gate fails, so the decisive test is not testable with free data. The thin coins that make
CARRY_KHL pay in 2026 have no out-of-time evidence, and none can be built from Kraken's public candles. This is a
measured "cannot know", not a "does not pay".
- The lab's evidence for the thin half stays in 2026: R508 in sample, and the forward paper book R509/R510 (look 1
  PASS, 3.97 bp/day net at 1x).
- The liquid half out of time is R920's +0.62 bp/day at 2x, below cash.

## Not checked
- Minute candles (and whether charts v1 serves them for 2024-25).
- Whether Kraken's public `history/v3` order events reach back to 2024-25.
- Paid order-book archives.
- The n = 8 regime after 2026-06-02.

## Next step
A public impact-mid source is the only way to rebuild thin-coin funding. The cheapest first step is to check whether
Kraken's `history/v3/market/<PF_>/orders` serves order events for 2024-25 on one thin contract: one bounded request.
If it does, the impact mid can be rebuilt from the book and R925's gate re-run as a new lane. If it does not, wait for
the forward book's reads.
