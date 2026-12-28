# R1432: what small accounts paid by Lighter's maker prize really keep. PAYS as written; read it as UNDECIDED

[Page](PREREG.md) frozen on 2026-12-28, read once the same day ([output](results/read.txt)): twelve weeks, 28 September to 21 December 2026, 237 account-weeks of 117 addresses. A second program, written from the page alone, finds the same +86.8 bp a day.

**The word written by the page is PAYS. UNDECIDED is my judgment, made after the read,** for two reasons ([after the read](results/after.txt)):
1. **The page counted the money of the contracts accounts only.** Two addresses make 54% of the net: one had 488 dollars there and 2.7 million elsewhere on the platform, and all it got was the prize; the other started a week with 9,451 dollars, brought about 220,000 during it and won. With all their money, 10,000 dollars at most when the week starts, the page's rule still says PAYS (+75.9). With 10,000 at most on every day of the week it says UNDECIDED (+49.6). Both repairs can be defended; the word hangs on the choice.
2. **A few addresses make the gain, whichever repair is taken.** Without the five that made most: +6.8 and −4.6. Without the five that lost most it would be +97: both tails are long.

## Résumé pour le propriétaire
- **La question.** Lighter paie chaque semaine ceux qui laissent des ordres d'achat et de vente près du prix. Un petit compte garde-t-il cet argent, ou les traders rapides le reprennent-ils ? Les gains de chaque compte sont publics : on a suivi tous les petits comptes payés, la semaine d'après, qu'ils aient continué ou abandonné.
- **La réponse : ni oui ni non.** Deux petits comptes sur trois gagnent. Mais cinq comptes font presque tout le gain du groupe. La prime fait environ la moitié de ce gain, et elle va à quelques-uns : pour le compte du milieu elle ne vaut presque rien, et ce qu'il gagne vient de ses achats et ventes.
- **La suite.** Un relevé note depuis le 28 décembre chaque ordre servi à ces comptes et ce qu'il valait juste après. Il dira en janvier si leurs ordres gagnent par eux-mêmes. Rien à placer.

## Numbers (bp of their money a day; 1 bp = 0.20 euro on 2,000; cash 1.21)
| | account-weeks | net | of which prize | of which trading | bounds by address (5% to 95%) | the middle account-week | the middle address |
|---|---|---|---|---|---|---|---|
| as the page counted | 237 | +86.8 | +50.0 | +36.7 | +25 to +142 | +44.5 | +45.5 |
| all their money, 10,000 at most at the start | 212 | +75.9 | +32.8 | +43.1 | +18 to +118 | +36.9 | +44.1 |
| **all their money, 10,000 at most every day** | **196** | **+49.6** | **+29.3** | **+20.3** | **−7 to +105** | **+28.9** | **+43.2** |
| the last one without the five that made most | 184 | −4.6 | +9.3 | −14.0 | −52 to +37 | +23.0 | +29.6 |
| the last one without the five best and the five worst | 177 | +45.2 | +10.1 | +35.2 | +21 to +71 | +24.1 | +43.2 |
| the last one, the week after their first prize ever | 97 | +19.2 | +22.6 | −3.4 | −67 to +101 | +38.4 | +38.4 |

By address the net goes from −128 (one in ten is worse) to +250 (one in ten is better). **The prize of the middle address is 0.3 bp a day, six cents of a euro on 2,000:** In 45% of the account-weeks followed there was no prize any more. None of these figures is what 2,000 euros would earn.

**Beside accounts never paid** ([control](results/control.txt); same size, same weeks; 400 addresses drawn at random among the 26,600 that traded most, 114 of them with that size and active the week before): trading alone, one address in three is over zero and the middle one loses 47 bp a day; among the paid, 61% and +17. Every account-week with the same weight and cut at 300 bp a day: −21 (error 13) against +31 (error 14). So being paid the week before marks people who do better than the crowd. Part of it is their role and not their skill: they wait and earn the spread, when many of the others probably cross it. They also trade twice as much, though they lead at every speed of trading. It does not say that the prize makes them so, nor that a newcomer would be one of them.

## What could make this wrong
- They may hold the other side on another platform: we then see half of a book.
- Money that enters and leaves within one day is not seen.
- On accounts that also use spot, money in − money out + contracts profit is not all they own (155 account-days show less than zero).
- The middle address wins and the whole earns about nothing without its best five: this is the shape of quoting, small regular gains and rare large losses, and twelve weeks may not hold the worst week.
- The pot fell from 99,000 to 46,000 dollars a week over these twelve weeks.

## What it changes
The row stays open on one question that the noise of the bets does not hide: is an order served to these accounts worth more or less than its price some minutes later, fees and prize counted? It is asked of the record of real fills (`claude/lighter-quoters-data`, to 19 January 2027) on its own page. No stake.
