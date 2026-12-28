# R1427: the week-end's waiting orders on Kraken, with real trades and real books. UNDECIDED

[Page](PREREG.md) frozen on 2026-12-28, read once the same day ([output](results/read.txt)): 33 plain week-ends, 13 February to 6 November 2026, 7 to 22 share contracts.

## Résumé pour le propriétaire
- **La question.** Nos tests supposaient qu'un ordre en attente est servi dès que le prix passe dessus. Est-ce vrai ? Kraken publie chaque transaction et son carnet toutes les cinq minutes : on peut vérifier, sur une plateforme ouverte aux Français.
- **La réponse sur les ordres :** sur 103 ordres qu'un graphique dirait « servis », 77 l'auraient été pour 1 000 $ au cours du week-end, soit trois sur quatre (simulation sur les vraies transactions ; 65 % dès les quatre premières heures). Un sur quatre n'existe pas pour cette somme.
- **La réponse sur l'argent :** sur 2 000 €, environ 0,29 € par jour après frais (cash 0,24 €), et l'erreur est aussi grande que le gain. Un seul week-end, celui du 6 novembre, fait 59 % du total. Ce n'est ni oui ni non : 77 ordres servis, dont 64 depuis août, et 13 week-ends sur 33 sans aucun.
- **Ce que cela change :** rien pour l'instant. Kraken n'est ni confirmé ni écarté. Rien à placer.

## Numbers (2,000 euros, 15% of the capital a fill)
| | bp of capital a week-end | t | worst | € a day |
|---|---|---|---|---|
| **33 week-ends, at Kraken's own quotes after fees** | **+11.7** (error 11) | **1.05** | −142 | **0.29** |
| without the best | +5.0 | | | 0.12 |
| with the funding paid or received | +16.2 | 1.3 | −140 | 0.40 |
| fees twice | +9.3 | 0.9 | −148 | 0.23 |
| only where 5,000 dollars went past | +5.8 | 0.75 | −76 | 0.14 |
| without its three best contracts | −0.6 | −0.1 | −168 | −0.02 |
| before August, 20 | +1.2 | 0.2 | −53 | 0.03 |
| since August, 13 | +27.9 | 1.0 | −142 | 0.69 |
| *New York open, six windows* | *−197* | *−1.2* | *−833* | |

36% of the week-ends above zero, 13 without any fill. Best +227 (6 November), 59% of the total and also the best month; worst month −83 (September); skew +1.1.
**Second number: 65%** of the 103 orders that a four-hour candle would call filled could have been reached by 1,000 dollars of trades crossing towards them in those four hours (84% by 100 dollars). Over the whole week-end 77 of the 103 were served, 75%. Forecasts: PAYS 0.30, no; LOSES 0.24, no; served at least half 0.50, yes.

## Beside trade.xyz, the same contracts and week-ends (after the read, descriptive)
- The two accounts move together (0.87). At Kraken's costs trade.xyz's candles gave +23.1 a week-end on 121 fills; Kraken's served orders +11.2 without the limit of nineteen fills: 12 less (error 8). Kraken's own count by candles is 103.
- **75 fills are common:** +42 bp each on trade.xyz, +29 on Kraken, before costs. **46 exist on trade.xyz alone, and they were worth +101.** The difference is 59 with an error of 38 by week-end: not established.
- I had read there "a push that stays on one book pays more". Lighter does not confirm it: the fills its price did not reach made +90 bp and those it reached +93 before the hedge (80 and 252 fills), +96 and +77 with it. No page is written on it.

## What is weak
1. The measure is severe: on made-up markets without return it gives −28 to −32 bp a week-end, because an order counts only when 1,000 dollars went past it. Orders just touched, which are the good ones, are never counted.
2. Until July there were seven or eight contracts: 13 fills in 20 week-ends. The 13 week-ends since August, with 64 fills, are too few.
3. CRCL alone has 13 of the 77 fills; with SPCX and HOOD it makes the whole gain.

## What it changes
- By the page: UNDECIDED changes nothing in R1425. No forward page on Kraken for now: at this mean and these swings a yes needs about 80 week-ends, at those since August about 35.
- The other platform open to French residents with a longer list, OKX Europe, is asked next, on its own week-ends.

A critic recomputed the account from the fills and corrected this page: two false sentences (how many orders, how many empty week-ends) and one reading that kept only the favorable column.
