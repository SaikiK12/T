# FINDINGS: `people_patient_v1` (R1439). The repair at the exit holds on fresh days, if our price is fresh enough

**PAYS as written; the losses: NOT CUT.** 121 winter days that nobody had opened (October 2025 to March 2026), Bitcoin and Ether on Paradex, read once: **+1.91 dollars a day on 2,000 (9.6 bp), t 3.02**, 32% of days above zero, skew +3.2, worst day −12.9, five worst −9.5 on average, best +44.3; cash gives 0.28. **No stake:** the gain rests on a price less than one second old, and our own loop has never been measured.

*Résumé pour le propriétaire :* une réparation tient enfin sur des jours jamais ouverts : se protéger tout de suite sur une plateforme sans frais, puis sortir par un second ordre qui attend, au lieu de revendre en vitesse. Environ 1,90 € par jour sur 2 000 € dans la lecture ; le critique attend plutôt entre 0,50 et 2 €. Tout dépend de la vitesse du robot : le gain tient tant que notre prix a moins d'une demi-seconde, il n'y a plus rien à une seconde. Aucune mise ; la suite est une répétition de janvier à mars 2027.

| 2,000 dollars, dollars a day | Winter, 121 fresh days (the read) | Ether alone, April to December 2026 (beside, no word) |
|---|---:|---:|
| **The rule: 20 bp away, hedged at once, closed by waiting** | **+1.91** (t 3.02) | +1.24 (t 3.38) |
| Worst day / five worst on average | −12.9 / −9.5 | −27.5 / −15.1 |
| Without the five best days / the ten best | +0.73 / +0.19 | +0.72 / – |
| Without October 2025 | +1.19 (t 1.88) | – |
| The same order sold in a hurry, no hedge | +1.31, five worst −16.8 | −2.08, five worst −108.7 |
| Hedge costs 5 bp each way instead of 1 | +0.40 | −0.05 |
| Hedge ten seconds later | +1.40 | +1.51 |
| Our price two seconds old (seconds, as on the page) | **−4.35** | +0.03 |

[The frozen output](results/read.txt); a second program written from the page alone gives the same figures (it serves one dollar more a day because the page lets a remainder under 50 dollars be read two ways).

## Reading
- **Above its bar, and the reason is the one written:** a lot is worth its distance at the fair price; leaving in a hurry gave more than half of it back. Hedging and waiting keeps it. By orders, the 193 openings make +333 dollars and the 293 patient closes **cost** 101 (18 at a steady 300 ms): waiting is the cheap way out, not a gain.
- **NOT CUT:** the five worst days are 57% of the hurried ones; the page asked for half. On Ether in 2026 (no word of its own) the hurried order had the bad days and the repair took them away; the winter did not have them.
- **Few days decide.** 62 of 121 days had a service, twenty bursts hold 98% of the gain, October 2025 half of it. Without October it would not have passed.

## What decides: how old our price is (after the read, on the same days: no claim)
The page's "price of the second before" is between 0 and 1 second old. Replayed with Binance's trades to the millisecond, every order at the same age ([program](results/clock.py), [output](results/clock.txt)):

| Every order set on a price exactly this old | 0 ms | 100 | 200 | **300** | 400 | 500 | 700 | 1,000 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Winter, both coins, dollars a day | +3.18 | +3.02 | +2.61 | **+2.65** | +2.78 | +2.66 | +1.58 | −0.03 |
| t | 4.6 | 4.5 | 4.0 | 4.2 | 4.1 | 3.8 | 2.4 | 0.0 |
| Worst day / five worst | −2 / −0.5 | −1 / −0.4 | −5 / −1.1 | −10 / −2.0 | −7 / −1.9 | −15 / −5.2 | −22 / −12.5 | −39 / −22.5 |
| Without October 2025 | +2.53 | +2.46 | +2.06 | +2.01 | +2.16 | +1.95 | +0.89 | −0.97 |
| Ether, April to December 2026 | +1.95 | +1.80 | +1.77 | +1.67 | +1.47 | +1.41 | +1.15 | +0.81 |
| Orders served, winter | 334 | 290 | 290 | 312 | 326 | 368 | 568 | 974 |

- **Flat to half a second, gone at one second.** The frozen rule did worse than a steady 500 ms because its price was a mix of ages, and the oldest quotes are hit the most.
- **At a steady 300 ms, stressed** ([program](results/stress.py)): half of the printed size +2.24; only what printed 2 bp beyond our price +2.33; a hedge at 5 bp each way +1.46. Openings bring 392 dollars, closes cost 18; every winter month is above zero (+117, +18, +49, +69, +38, +30). Both coins held at once, over 2,000 dollars: seven thousandths of a per cent of the time, never over 4,003.
- **First tries said less, and they were wrong.** A price aged L to L + 1 second gave +0.12 at 0.3 s; a copy with half the orders missing gave +1.96. The copy was then completed in rounds until every order had its exact price.
- These are the days of the read, looked at again: they set the page of the rehearsal, they do not confirm anything.
- **The clocks.** While Binance moves, Paradex's prints (43,379) sit closest to Binance's price 150 ms earlier, those of people's orders 100 to 250 ms. That is the makers' reaction plus any gap between the two clocks; a reaction cannot be negative, so Paradex's stamps are late by at most about 150 ms. In the worst case the 300 ms of the table asks a loop of 150 ms; the other way is not bounded.
- **Where the servers are.** From one machine on 29 December, Paradex answered in 139 ms, Binance's servers in Tokyo in 153, Hyperliquid in 140: consistent with Paradex near Tokyo; its page says so ([server location](https://docs.paradex.trade/ws/general-information/server-location.md): AWS Tokyo).
- **The road, timed without an account the same evening** ([program](results/loop.py), [output](results/loop.txt)). From Binance's stamp on a trade to its arrival here, plus half a round trip to Paradex: 142 and 143 ms in the middle from two GitHub machines in the central United States (150 and 155 with both parts at their slowest of twenty), 154 (185) from our container. The clocks of the two venues agree within 5 ms. **Not in it:** our computing (Paradex's page: 0.2 to 0.4 ms to sign in Rust or C++, more in Python) and the time an order spends inside Paradex, which only a real order shows. So the road alone leaves about half of the 300 ms; a server in Tokyo would leave nearly all of it. A sign that the inside is not long: the makers already there follow Binance with a whole loop of 100 to 250 ms (the clocks, above), road included.

## The months when it earns nothing (after the read)
Bitcoin from April to August 2026 had been opened for another question (R1437, orders far from the price); this rule was replayed on it only now, at a steady 300 ms ([program](results/spring.py), [output](results/spring.txt)). I had written about +1 dollar a day beforehand.
| 1 April to 31 August, 153 days | Bitcoin | Ether (known before) | Both |
|---|---|---|---|
| Dollars a day | +0.25 (t 2.5) | +1.12 (t 3.5) | **+1.37 (t 3.8)** |
| Services | 100 | 227 | 327 |
| Worst day, best day | −7.5, +6.1 | −4.6, +25.1 | −9.2, +29.3 |
| By month, dollars | +27, +9, −3, 0, +6 | +49, 0, +10, +2, +109 | **+76, +9, +7, +2, +115** |

So May, June and July 2026 gave 18 dollars in all, less than cash. People traded more then (8.1 million dollars a day) than in the autumn that gave 5.8 a day: the gain follows the prints far from the price, that is how thin the book is, and not the crowd. In those months nothing is lost either: few services, no bad day.

## Why only people? (after the read, spent autumn)
Open to everyone, the same order looks better on the public trades (+7.52 dollars a day against +5.07). Make a robot hit it at each jump of Binance larger than our distance within a second, and it loses 7.42 ([pilot](results/everyone.txt)). The trades of the past cannot show that robot: our order was not there.

## Would the hedge have been there?
Lighter still gives its old minutes. With its own closes 60 to 120 seconds after each order, the winter gives +2.13 a day (t 2.32, worst −33.4) and Ether 2026 +1.26 (t 2.30); Binance at the same delay +2.11 and +1.28 ([output](results/after.txt)). Lighter had 532 minutes without a trade in 348,480, and on 10 October 2025, a seen day, none.

## What could make this wrong
1. **The weakest link: the loop.** Our order moved in time, day and night. The road takes 0.14 to 0.16 second from the United States (timed on 29 December); the time inside Paradex is unknown, and nobody here has run the robot.
2. The queue: counted only beyond our price; as frozen, with half of what printed, +1.68; only 2 bp beyond, +1.39.
3. **The payers are leaving.** People's trades on Paradex, Bitcoin: 285 million dollars a day in November 2025, 39 in March 2026, 2.5 in December; Ether: 76, 13, 1.1. The gain did not fall with them (it follows the thinness of the book, and May to July 2026 gave almost nothing), but Ether's months at a steady 300 ms go +112, +77, +42 from October to December 2026. If the venue empties, nothing is left to earn.
4. Ether's 15 December 2026 has no mark in the venue's file: its gain could not be computed and counts as nothing (not in the winter).
5. Paradex and Lighter do not name France among the excluded countries ([Paradex's list](https://www.paradex.trade/restricted-persons)); no French regulator covers either.

## What the critic changed
The table by age (its first two versions were refused), the figures without October and without ten days, the sentence on patient closes, 15 December, and the word NOT CUT said plainly. The range given: **0.5 to 2 dollars a day** at a steady 300 ms, after queue, hedge and clock; a rehearsal at that delay ends above zero with probability 0.75, above its bar 0.3. May be said: "PAYS as frozen, with a price 0 to 1 second old; nothing staked; our loop has not been measured." Must not be said: that we found a rule that earns 2 dollars a day, that the losses are cut, that patience pays, that Ether confirms it, that half a second of delay is safe.

## What follows
As the page says: no stake; a rehearsal on days that do not exist yet (January to 31 March 2027), on its own page, at **a constant age written in milliseconds** and Lighter's recorded best prices ([recorder](../../scripts/record_lighter_best.py), started on 29 December). Then the smallest real orders, the owner's act, after `lab.money.decide`.
