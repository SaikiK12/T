# R1426: orders left waiting on Asian shares while their exchange sleeps. LOSES

[Page](PREREG.md) frozen on 2026-12-28, read once the same day ([output](results/read.txt)): 41 weekday nights from 31 August to 9 November 2026, never read for this rule.

## Résumé pour le propriétaire
- **La question.** Les ordres laissés en attente à 2 % du prix juste ont payé les week-ends où New York est fermé. Paient-ils aussi les nuits de semaine, sur les actions de Séoul, Tokyo, Hong Kong et Shanghai pendant que leur Bourse dort ?
- **La réponse :** non. Sur 2 000 € : −0,7 € par jour après frais sur 41 nuits (cash 0,24 €). L'été, qui avait servi à choisir, montrait +8,2 € par jour : le gain n'a pas survécu à la première période neuve.
- **Ce que cela change :** rien à placer, et on arrête cette piste. Les ordres en attente restent une affaire de week-end américain, et leur vrai examen reste celui du 8 juin 2027.

## Numbers (2,000 euros, 15% of the capital a fill)
| | learning, 48 nights | **read, 41 nights** | t of the read | € a day, read |
|---|---|---|---|---|
| **account after costs, bp of capital a night** | +76.9 (t 3.5) | **−6.5** | **−0.4** | **−0.69** |
| costs twice | +68.5 | −12.6 | −0.8 | −1.34 |
| with an ideal hedge | +56.4 | +11.0 | 0.8 | 1.17 |
| filled only when traded 50 bp beyond | +36.5 | +4.1 | 0.3 | 0.44 |
| orders at 300 bp | +75.5 | +12.4 | 1.0 | 1.33 |
| no middle contract (price at the close) | +0.4 | −67.3 | −2.0 | −7.19 |
| without ZHIPU and MINIMAX | +26.6 | −27.7 | −1.9 | −2.96 |
| Korea alone | +12.6 | −16.4 | −1.7 | −1.76 |
| fills a night; mean of a fill before costs | 5.9; +96 | 3.5; −1 | | |

51% of the nights above zero, worst −278, best +315. The standard error of the read is 16 bp: a true gain of 21 bp a night or more is ruled out at the one-sided 5% level; a quarter of the summer's (19) is not. Forecasts: PAYS 0.23, no; LOSES 0.32, yes.

## What is weak, and what cannot be said
1. The two Hong Kong names, MINIMAX (+165 a fill) and ZHIPU (+129), stay positive in both periods; the five largest (SKHX, SMSN, SOFTBANK, GIGADEV, KIOXIA) do not. Two contracts of eight picked after the read are a story, not a result: they get no page of their own unless months never read come first.
2. "Asia's evening is New York's day, so the moves are news" fits the loss, but nothing here measures news. The rule's twin with New York open also lost (R1422, R1423), and the end-of-night form had already gone from +88 to +9.5 (R468). That makes three readings on the same side, on overlapping dates and contracts.
3. On many nights the middle is taken over four to seven contracts: a poor fair price.

## What it changes
- RESTASIA is closed in the register at this rung. R1425 (week-ends) is unchanged.
- **Lesson (L174):** a rule carried from one market to another starts from the new market's own odds. The pilot (t 3.5 on 48 nights) had been chosen among three fair prices and two clocks; at R1422's own clock it was 1.5, and that was the honest pilot of "the same rule elsewhere".
