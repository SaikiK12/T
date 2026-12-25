# How long the Kraken + Hyperliquid carry lives: a birth-death model of CARRY_KHL's paying coins (R943, 2026-12-25)

## Résumé pour le propriétaire
- **Jusqu'à quand ?** Si les écarts de financement continuent de fondre au rythme mesuré en 2026 (moitié perdue en
  5,6 mois), le revenu prévu du carry Kraken + Hyperliquid, avec les coûts doublés, passe sous le rendement du
  placement sans risque (1,13 point de base par jour, le bon du Trésor à 3 mois) vers **mai 2027**. La règle d'arrêt
  gelée passerait en ALERTE dès **décembre 2026** et en ARRÊT en **mai 2027**. Sans cette fonte, le seul
  vieillissement des pièces laisserait environ 3,2 points de base par jour : pas de date de fin.
- **Ce qui le nourrit.** Les écarts de financement des pièces cotées sur Kraken depuis 1 à 2 ans : elles ont fait
  62,5 % du revenu de 2026. Les grandes pièces cotées depuis plus de 2 ans ont un écart moyen de 5,7 points de base
  par jour, contre 20 pour celles de 1 à 2 ans. Les pièces de moins de 6 mois n'ont presque rien rapporté (0,8 %).
- **Ce qui le tue en premier.**
  - Les naissances sont déjà arrêtées. Kraken a coté 34 nouveaux contrats en 9,5 mois, mais un seul (MON) est une
    crypto que Hyperliquid cote aussi ; les autres sont des actions, des matières premières et des indices. Le livre
    est donc une population fermée qui vieillit.
  - La partie stable de l'écart rétrécit pour toutes les pièces en même temps, surtout depuis le changement de
    formule de Kraken du 2 juin 2026. Avec les coûts doublés, le livre a gagné 6,1 points de base par jour en juin et
    2,0 en septembre (2,5 sans les frais de clôture du dernier jour).
  - Parmi les causes testées, seul l'intérêt ouvert (open interest) de Kraken aide un peu à prévoir la fin de l'écart
    d'une pièce : quand il est bas, l'écart meurt plus tôt (le payeur s'en va). Le meilleur signal reste l'écart
    récent de la pièce elle-même. L'arrivée d'autres plateformes cotant la pièce ne prévoit rien.
- **Ce que ça change pour vous.**
  - Rien en argent réel : tout reste en cash, aucun ordre n'est passé.
  - Le carry n'est pas une rente durable. Si un jour il est joué avec de l'argent réel, il faut prévoir de l'arrêter
    en 2027, sauf si la fonte s'arrête.
  - La règle d'arrêt est gelée et sera lue une fois, à partir du 30 juin 2027. D'ici là, le signal simple est le
    revenu prévu du livre sur 3 mois : ALERTE sous 2,26 points de base par jour, ARRÊT sous 1,13 deux mois de suite.
    Au 1er octobre 2026 il valait 3,84 (pas d'alerte).
  - Un indice contraire, déjà vu : une variante du même carry suivie en papier avec ses coûts mesurés (R510) a gagné
    3,97 points de base par jour entre le 20 novembre et le 19 décembre 2026, au-dessus de la trajectoire de fonte
    prévue pour ces mois (2,65 puis 2,28).

## What was done
- R275's book (L14d th5% K20) on R508's 111-coin table, rebuilt on seen rows (< 2026-10-01) through R926's
  per-trade replay: 273 days, 180 trades, 20 slots every day, net 6.21 / 5.75 / 5.29 bp/day of book capital at
  1x / 2x / 3x (equal to R926's committed cells). Coin-weeks on Monday weeks 2025-12-22..2026-09-21: age since the
  Kraken listing, held or not, the weekly gap D, cause covariates.
- Frozen before any statistic of D by age, hazard or projection: `experiments/x_carrylife_v1/PREREG.md` (664d6214,
  commit 78101c82b), with forecasts F1012-F1015, the kill rule and the forward read. Gate 0 ran once.
- Details, tables and limits: [FINDINGS](../../experiments/x_carrylife_v1/FINDINGS.md); code
  [lab/carrylife.py](../../lab/carrylife.py), [scripts/run_x_carrylife.py](../../scripts/run_x_carrylife.py).

## Results (gate 0; trials 32, program trials 9,789,756; Holm over H1-H3)
| Test | Result | Verdict |
|---|---|---|
| H1: \|D\| on log age, week FE, week x coin clusters | -10.6 bp/day per log-week, t -4.64, Holm p 5.3e-6 | PASS |
| H2: cause hazard vs trailing D, out of time | AUC 0.620 vs 0.690 (difference -0.070, 95% -0.172..+0.001) | NULL |
| H3: age-birth projection vs persistence, 2026-06..09 | MAE +0.48 bp/day worse (p 0.85) | NULL |
- **Age profile:** |D| 33.1 (0-3 months, 1 coin), 20.8, 22.2, 20.1 (12-24 months, 49 coins), 5.7 (24+, 80 coins).
  Income share at 2x: 0.7%, 0.1%, 9.5%, 62.5%, 27.1%. Older history: KRAKENHIST's 2024-2025 liquid coins show the
  same sign (-0.63 per log-week, t -5.62); Bitstamp's gap was 91.8 bp/day in its first 4 weeks and 4.2 the next
  month; One Trading's held 9-12 for over a year.
- **Births and deaths:** 1 eligible Kraken listing in 9.5 months (0.106 a month); 64 gap deaths, steady at 6-9 a
  month while the income fell; 42 revivals; no venue exit visible (survivor-built data).
- **The fall is calendar-wide, not ageing (post hoc):** from January-May to June-September the 12-24-month coins kept
  their |D| (20.5 -> 19.2) but their persistent, rule-signed part fell 44% (9.0 -> 5.1); the 6-12-month coins'
  collapsed (13.4 -> 4.0). The age-birth model predicted a 10% fall over June-September; the book fell 67%.
- **Which cause warns first:** Kraken's open interest is the only cause with out-of-time information (AUC +0.027,
  95% +0.008..+0.042); positioning z, other venues, volumes and age add nothing or hurt.

## Until when (origin 2026-10-01, 2x)
| Path | Oct 2026 | +12 months | Below cash | Kill rule WATCH / KILL |
|---|---|---|---|---|
| Age-birth (AB), any listing pace | 3.94 | 3.29 | never in 60 months | never |
| AB with 2026's half-life 5.6 months (AB-D) | 3.08 | 0.66 | 2027-05 (3x 2027-04, 1x 2027-06) | 2026-12 / 2027-05 |
- The listing pace (mean 0.106 a month, half, none) moves the paths by at most 0.06 bp/day.

## The kill rule (frozen) and the forward read
- KILL when the projected 3-month 2x income (age-birth model on the 13 latest weeks, births at the 6-month listing
  pace) is below 1.13 bp/day two months running; WATCH below 2.26. On the seen window it read OK at every origin,
  3.84 on 2026-10-01.
- T-FWD reads R509's root once on or after 2027-06-30T01:00Z (`scripts/run_x_carrylife.py forward`, lane R943 in
  `scripts/kiro_forward_reads.py`). It is a monitor: the frozen AB-D and persistence paths differ by 1.56 bp/day over
  the nine months, under the 2.19 MDE.

## What this does not show
- Delistings (the table and the panel hold survivors), so the worst case is unmeasured.
- Kraken's thin-coin funding against a second source.
- Measured costs (R510's): this lane charges 7 / 14 / 21 bp per leg-side.
- The forward read end to end on a synthetic root.

## Next step
Keep R509's forward root alive to 2027-06-30 (the same dependency as R877, R923, R926). The useful monthly gauge
until then is the book's projected 3-month income and Kraken's open interest on the held coins.
