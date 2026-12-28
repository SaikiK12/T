# R1422: orders left waiting while New York is shut. PAYS

[Page](PREREG.md) frozen on 2026-12-28, read once the same day ([output](results/read.txt)). A second program written from the page's words gives the same 319 fills and the same mean. A critic paid to break it could not. The same rule on Lighter, frozen before this read, says PAYS too ([R1423](../resting_lighter_v1/FINDINGS.md)).

## Résumé pour le propriétaire
- **L'idée.** Tout le week-end, laisser des ordres d'achat 2 % sous le prix juste et de vente 2 % au-dessus, sur les contrats d'actions de trade.xyz. Quelqu'un de pressé vient les prendre un jour où personne ne peut se couvrir. On referme le lundi à 4 h (heure universelle).
- **Ce que ça a donné sur 26 week-ends que la règle n'avait jamais vus :** environ **4,2 € par jour sur 2 000 €** après frais (cash : 0,24 €), 22 week-ends sur 26 au-dessus de zéro, le pire −50 €. Sans le meilleur week-end, 3,4 €.
- **Ce qui peut tout changer :** la plateforme ne dit nulle part si une centaine d'ordres en attente bloquent la garantie. Si oui, le gain tombe à environ 2 ou 3,5 € selon le levier. Et ce sont des prix passés : aucun ordre à nous n'a été posé.
- **Pas de mise.** Le test vers l'avant est la suite.

## Numbers (2,000 euros, after costs)
| | bp of capital a week-end | t | deviation | worst | € a day |
|---|---|---|---|---|---|
| **26 week-ends the rule had not seen** | **+169** | **3.6** | 237 | −249 | **4.16** |
| last winter, 18 | +97 | 2.8 | 147 | −249 | 2.40 |
| since 18 September, 8 | +330 | 2.9 | 324 | +10 | 8.13 |
| with an ideal hedge | +168 | 6.3 | 137 | +5 | 4.14 |
| costs twice | +158 | 3.5 | 233 | −257 | 3.90 |
| filled only 20 bp beyond; 50 bp | +142; +114 | 3.1; 2.4 | 236; 243 | −237; −198 | 3.49; 2.80 |
| without its five best contracts | +131 | 3.0 | 226 | −199 | 3.23 |
| without its three best week-ends | +105 | 3.5 | 143 | −249 | 2.59 |
| the main bet (Sunday order) on the same week-ends | +28 | 1.6 | 88 | −231 | 0.68 |
| *the 16 learning week-ends* | *+160* | *1.9* | *338* | *−506* | *3.95* |

Skew of the 42 together +0.9, best month 27% of the total, every month from December to November above zero. Forecasts: PAYS 0.28, yes; LOSES 0.23, no; more than the main bet 0.50, yes.

## What the critic tried ([programs](results/critic/))
- **Made-up prices without any return** (one-minute random walks, fat tails, real numbers of trades): the program gives −29 to +5 bp and PAYS 0 to 7% of the time while half the spread is 30 bp or less. At 60 bp: +78 and PAYS 70% of the time; a half-spread of 100 bp would fake the whole result. In the data the last trade before the exit and the next one differ by 10 bp on average: at most 8 of the 169 bp can come from there.
- **Real candles with the direction of each four-hour bar drawn at random:** +69 bp on average and PAYS 46% of the time, at or above +169 in 0.7%. So **the word alone proves little; the size does.** Part of the gain is made inside the bar of the fill: a price runs past the order and comes back within four hours.
- **The exit:** next trade after 04:00 +170; the worse of the two +163; at 25 bp of cost +135; Monday 00:00 +149; 08:00 +188.
- **Money at the fill** ([output](results/fine.txt)): on hourly candles 188 of 192 autumn fills had more than 300 dollars traded in the hour that passed the order, 180 more than 3,000. None is missing on the finer candles.

## What is weak, largest first
1. **Margin of waiting orders: not known.** Hyperliquid writes that margin is checked "on the opening of a new order, and again for the resting side at the matching" ([page](https://hyperliquid.gitbook.io/hyperliquid-docs/hypercore/order-book.md)) and that an order can be "canceled because insufficient margin to fill" ([page](https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/info-endpoint.md)). Whether waiting orders add up is written nowhere we found. If they do: +141 with 66 orders at 10 times leverage, +83 with 33 at 5 times.
2. **Leverage per contract.** At 10 times, isolated, a contract is liquidated about 5% away: 35 of 319 fills went that far, and the account falls to about +82 (the most this can cost, since the platform uses its own reference price). Use 5 times.
3. **Three week-ends make 45%.** 16 October alone 22%: 34 purchases in one bar, one bet.
4. **All one way.** Nothing in the rule stops nineteen purchases in a falling market. A limit on the difference between purchases and sales is the first repair to test.
5. **Sunday 20:00 to 24:00 UTC loses** (95 fills, −24 bp each). Seen after the read: not a reason to change the rule.
6. **Winter rests on what four-hour candles hide,** and has no finer record.
7. **It may be fading:** the hedged gain a fill was 146 bp last winter, 93 this autumn, 74 over the last six week-ends. And since 11 December a private market quotes American shares all week-end.
8. The list of contracts was made in November 2026. Funding is left out; on the 273 fills of the smaller book of R1425 it was received, 0.9 bp a fill on average.

## What it changes
- The dossier's rung d is climbed: **the push is given back during the week-end, not only on Sunday evening.** That may be why the Sunday order has earned so little since September while this one has not (a reading, not a test).
- The critic's chances for January 2027 on: above cash 78%, above half of what was read 42%, if every order can stand; otherwise about 70% and 20%.
- Then: seven long week-ends never read ([R1424](../resting_holiday_v1/FINDINGS.md): PAYS), and the forward page with one order a side ([R1425](../resting_fwd/PREREG.md)), which needs no answer on margin.
