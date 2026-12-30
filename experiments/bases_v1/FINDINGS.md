# R1443: does a rule that rests on several bases go on winning more often? UNDECIDED three times

[Page](PREREG.md) frozen and read once on 2026-12-30 ([output](results/read.txt)). Owner's question: « la confiance se construit sur plusieurs bases ».

## Résumé pour le propriétaire
- **Sur 153 stratégies publiées, hors d'Amérique :** quand aucune des trois bases n'est solide (son propre passé, un passé plus ancien, un autre marché), la règle gagne encore 60 fois sur 100 dans les trois ans qui suivent ; avec les trois, 84 fois sur 100. Avant frais.
- **Mais choisir avec les trois bases plutôt qu'avec le seul meilleur passé** n'apporte qu'un petit plus, que le test ne prouve pas.
- **Sur nos 99 tests à nous, échecs compris :** le nombre de bases n'a pas montré qu'il annonce le résultat. Avec environ cinq bases ou plus sur sept, 8 tests sur 16 ont fini solides ; avec moins, 27 sur 83. Trop peu pour conclure.
- **Ce que cela change :** rien pour l'argent. Aucune règle ne change. Les 35 tests en cours reçoivent une chance écrite d'avance, mais de 31 à 49 % : si serrées, elles diront peu.

## Numbers
| Question | Measure | Word |
|---|---|---|
| A. Third chosen by the sum of three bases, less third chosen by its own record (57 block-starts, 10 starts) | yearly Sharpe afterwards 0.51 against 0.46: +0.05 (t 1.7, 6 starts of 10); all strategies 0.30 | **UNDECIDED** |
| B. Number of yes on seven questions and the t read (99 tests, 39 groups) | rank link +0.15 (−0.02 to +0.28) | **UNDECIDED** |
| C. Outside yes, at equal inside yes | +0.13 (−0.04 to +0.27) | **UNDECIDED** |

Published strategies, by number of bases with a t of 2 or more: won afterwards 60%, 70%, 77%, 84% (4,282, 2,479, 915 and 225 cases); Sharpe 0.17, 0.40, 0.53, 0.71.
Forecasts: SEVERAL BEAT ONE 0.40, TELLS 0.52, OUTSIDE ADD 0.35: none came.

## After the read, without a word ([output](results/after.txt))
- **At an equal own record** (t of 2 to 3): 72% won afterwards with no other base, 78% with one, 83% with two. Own t of 2 or more, two other bases less none: +0.47 of Sharpe (t 2.0 over ten starts).
- **Which base counts, all three together:** a strategy's older past +0.11 of Sharpe per point of t (t 6.5), its last five years +0.08 (t 3.8), the other blocks +0.02 (t 1.1). A long record weighs more than a recent one, and another market in the same years adds little: factors move together across countries.
- **Our tests, inside the families:** link 0.24 on 90 tests, so B is not only carry against charts. Families: charts 0.8 base on average and 20% solid, carry 3.4 and 50%, micro 3.7 and 44%, flow 1.8 and none of 8.
- The curve gives chances of 31 to 49% to the live lanes: it hardly separates them (squared error 0.225 against 0.229 for the plain share, on its own data).

## What is weak
1. The returns of A had been read by R580 and R1442, and are before costs; winning is the ordinary fate of a published strategy (60% with no base). 2. The seven questions are mine, written knowing most results. 3. A t mixes truth and length. 4. A link of 0.15 to 0.2 needs about twice our 99 tests to be seen.

## What it changes
- No rule changes, as the page says for UNDECIDED. The numbers are added to the line "which backtest to believe" of [the rulebook](../../docs/methods/decision_rules.md) as an undecided contest.
- **To score later:** `results/live.csv`, chance of a t of 2 or more for 35 live lanes, against the plain 35% for all; the chances are so close together that this will hardly tell.
