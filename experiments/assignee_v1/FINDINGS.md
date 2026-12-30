# R1434: one small volunteer in Kraken's Assignment Program. PAYS, narrowly

[Page](PREREG.md) frozen on 2026-12-29 (commit `50ef0657b`), read once the same day ([output](results/read.txt)): 1 October to 27 December 2026, 88 days, 177 lots on 40 days.

## Résumé pour le propriétaire
- **L'idée.** Quand un compte à levier de Kraken est vidé, sa position doit partir tout de suite. Si le carnet ne suffit pas, Kraken la donne à des volontaires, moins cher que le prix de référence. On la revend dans les secondes qui suivent.
- **Notre règle à nous.** Le prix de référence ment pendant les krachs. On n'est présent que si les dernières ventes sont à moins de 0,25 % de lui.
- **Résultat, refait sur les échanges publics de l'automne :** environ 3 dollars par jour sur 2,000, juste au-dessus de la barre. L'estimation prudente du critique est de 0 à 3 par jour, au milieu 1. Le livret donne 0,24.
- **Presque tout vient du Bitcoin et de l'Ether.** Toujours présent, sans notre règle, on perdait 10 par jour.
- **Pas vérifié :** qu'un compte français voit ce programme dans ses réglages ; qu'un robot réagit assez vite ; qu'un rival ne passe pas devant nous. **Pas de mise.**

## Numbers (dollars a day on 2,000; 1 dollar = 5 bp of capital; cash 1.21 bp)
| | lots | a day | t by day | worst day | without the best day |
|---|---|---|---|---|---|
| **autumn, the frozen rule** | 177 | **+3.27** | **2.09** | −37 | +2.36 |
| rehearsal, 27 August to 30 September | 141 | +7.09 | 1.95 | −35 | +4.79 |
| autumn, BTC and ETH alone ([after the read](results/after.txt)) | 90 | +2.81 | 2.19 | −14 | |
| autumn, the other coins alone | 98 | +0.24 | 0.18 | −46 | |
| autumn, always present | 306 | −10.43 | −1.22 | −648 | −11.90 |
| autumn, fees twice | 177 | −0.45 | | | |

By month: +33, +172, +83 dollars. 64% of lots won. 48 days of 88 have no lot. Without the five best lots +1.40; without the five best days +0.65 (critic). In the shares by class each class has its own 4,000-dollar limit, so the two lines do not add up to the first.

## What the critic changed ([its program](results/critic.py))
- **Honest range: about 0 to 3 a day, about 1 in the middle, a loss possible.** Bootstrap by day: 0.3 to 6.5. By week, t is 1.56.
- The asks of 23 and 30 bp are the best of the eight pairs it tried on this window; the others gave 0.74 to 3.07, none at t 2. We chose them on the same window's queue (sizes only).
- Five seconds is near the best delay: 0 s gives 0.0, 1 s 1.0, 3 s 2.1, 10 s 2.5, 15 s 2.2.
- If ten times our size must trade before we are out, instead of three: +1.04. The middle lot sends 71,000 dollars to others, who sell in the same seconds.
- 13 bp of costs instead of 10: +2.15, t 1.46. 15 bp: +1.41.
- Paid more than we count: when the closed account can give more than our ask, the guide pays it; we count the ask.

## The formula behind it (own)
Income a day = Σ over lots of min(our limit, dollars left by cheaper members) × (ask − fees − gap after). On BTC and ETH the gap after is close to zero, because the book is deep: +12.3 bp a dollar in September, +14.5 in autumn. On small coins the gap eats the discount (+8.5, then +1.2), and it grows with our size (cap of 10,000 dollars: −19 bp a dollar in autumn). **On BTC and ETH the limit on our size is the account, not the market;** on small coins it is the market. Seen after the read: a new rule, to be tested on new days only.

## The worst hours of the year before
[Stress](results/crash.txt), descriptive, recomputed by a critic. The 80 coin-hours with the most liquidated on BTC and ETH from October 2025 to 26 August 2026 (drawn by volume, not by price), 172 lots. Members got 75 bp then; I ask only what the resale would have left to someone paid 23 bp and served first, up to 2,000 dollars.
- **Nothing measurable: −1.6 bp a dollar when present** (critic's range by days: −16 to +12), −12 when absent. The gap after is +15 bp on average (middle lot +3; one in ten above 71). I had written 8 or less before the run: wrong.
- **One day decides:** 19 August 2026 costs 142 dollars; without it, +9 bp a dollar. This is not the most a crash can cost: only 18 days are in it.
- Waiting 30 seconds is worse there (−19 bp a dollar), when it was better in September.
- **Corrected the same night:** my first version counted every lot as 2,000 dollars; 62 of the 172 are smaller. It said −0.2 bp, and that the presence rule changed nothing; with the right sizes being present is better than being absent, too few lots to say so.
- **Reading:** 23 bp paid in ordinary rushes; in the great ones no gain can be seen. I first wrote that the ask should rise with the rush. Tried the same night on spent days: nothing known two seconds before a lot ranks the coming gap the same way in the three samples ([table](../assignee_fwd/results/state.txt)). Dropped.

## How many lots there are, month by month (30 December 2026)
[Count](results/supply.txt) of fifteen months, sizes only, checked by a critic: 77 lots of 100,000 dollars or more on BTC and ETH from October 2025 to July 2026, **172 in the five months since**, 81 of them in December.
- At the autumn's average net and on a harsh count: 0.30 dollars a day or less last winter, 0.43 in October, 1.24 in November, 2.79 in December. **Two months of fifteen reach a dollar a day**, four if the real count of the autumn (2.81 a day, twice the harsh one) is taken. It is an estimate from volumes, not a gain: played lot by lot, October lost.
- So the lead is worth what the crowd breaks. A calm first quarter would read TOO FEW or UNDECIDED, whatever the rule is worth.
- **A test dropped before its freeze.** The resale on the eleven months before the queue existed would have been read tonight. Only 56 lots of it were unread: with the autumn's whole edge the answer was still UNDECIDED in 94 draws of 100. Their prices stay unopened (`data/kraken_assign_year/around`).

## What could make this wrong
- **Access.** The European terms describe the program; nobody has seen the switch in a French account.
- **Speed is not the obstacle** (measured 29 December 2026, 02:58 UTC, from a cloud machine, no price printed): Kraken's public trades arrive 55 ms after they are made (median of 241; 143 ms for the slowest twentieth), a public request takes 156 to 291 ms. The rule leaves 2 seconds to switch off and 5 to sell. An order's own delay was not measured.
- **The race.** Members can ask less than us at any minute. The rule earns only from what they leave.
- **The switch.** Presence has to be turned off by contract in under two seconds. If it fails on a crash day, that day costs hundreds of dollars.
- The window holds no crash like October 2025, and on last year's worst hours the same resale left nothing.
- One bar at t 2, passed by 0.09, after a rehearsal just under it.

## What follows
- No stake. The ask follows the competition, week by week, on BTC and ETH alone: [R1435](../assignee_fwd/PREREG.md), a forward page on days that do not exist yet, frozen before 1 January 2027, read in April 2027 from Kraken's public record.
