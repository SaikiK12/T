# FINDINGS: two_clocks_v1 (R1405)

**Verdict: PAYS by the frozen rule, on a replay.** Trading against the distance that opens during New York's day between a Seoul contract and its New York line earned +26.4 bp a night after costs and payments (t 3.33, weeks as blocks), 103 nights from 18 March to 29 September 2026. All of it comes from Korea's fund; SK hynix's receipt gave nothing. No fill is proven, and the gain is smaller since May.

**Yield (seen nights, one dollar over all legs per dollar of capital, 2,000 €, cash 0.24 € a day):**

| Book | € a calendar day | From June | Worst night | Nights won (June on) | Largest fall |
|---|---|---|---|---|---|
| Both pairs (the frozen rule) | 2.76 | 1.15 | −23 € | 64% (52%) | 68 € |
| The fund alone (chosen after the read) | 3.27 | 1.98 | −20 € | 70% (58%) | 41 € (26 €) |

Run: `python scripts/run_two_clocks.py read`, 2026-12-25 06:21 UTC, once, after the freeze pushed in the merge `7b3d0de1d` (page sha `d0d9ff4a…`). Output: `results/read.txt`. Description after the read: `results/after.py`, `after.txt`.

## Numbers
| Nights | n | After costs, bp | t | Won |
|---|---|---|---|---|
| Both pairs (decides) | 103 | +26.4 | 3.33 | 64% |
| at twice the costs | 103 | +22.8 | 2.89 | 62% |
| without the three best nights | 100 | +22.0 | 3.46 | 63% |
| Fund against Samsung and SK hynix | 92 | +35.0 | 4.43 | 70% |
| SK hynix's receipt against its Seoul share | 28 | −4.8 | −0.45 | 43% |
| Fund, March and April | 25 | +67.7 | 4.01 | 96% |
| Fund, from May | 67 | +22.8 | 3.14 | 60% |
| Fund, from June | 53 | +22.6 | 2.57 | 58% |

- **Costs 3.5 bp, payments 0.0.** Real books since 17 November: 3.8 bp there and back in the middle, 4.5 at most (27 nights, no price read).
- **Share given back:** 45% of the distance; for the fund, slope −0.55 between the distance and what follows.

## What draws this curve
- **Formula.** Distance = mistake of the sleeping contract + real news of the fund's other companies. Only the first comes back, so the share given back is σ²(mistake) / (σ²(mistake) + σ²(news)). At 0.55 the two are about equal in size for the fund; for the receipt, whose premium is a price of its own, it is near zero.
- **The clock agrees.** Hour by hour from June, the fund's pair has earned 8 bp by 23:00 UTC and 20 by midnight: the jump falls in the hour when Seoul's pre-market opens (08:00 in Seoul). Entered at 00:00, all months, the pair still earns +13.1 (t 2.0).
- **Which leg.** The Seoul contracts move (+48 bp a night before costs); the fund loses about 10. The night traders of Samsung and SK hynix had gone too far or not far enough, and Seoul corrects them.
- **It is not R468's fade.** On the same nights, fading the Seoul contracts' own move gives +9.4 (t 0.2); on the 36 nights where the two rules disagree, the pair keeps +38.5. The fund strips the news out.
- **It is not a bet on Korea.** The fund is bought on 54% of the nights; both sides earn (+38 bought, +31 sold).

## What could make it false (critic with a second program, same day; every figure above confirmed)
1. **Fills.** The contracts move 60 to 96 bp within the hour of the entry. Paying a quarter of the hour's adverse range on every leg, both ways, turns the gain from June into −3.3 bp. That is harsher than a market order of 5,000 dollars, but only recorded quotes can answer.
2. **It weakened.** +90 bp in March, +55 in April, +17 to +29 a month since May. From June, without the best week and the best month, +11.8 (t 1.3).
3. **The fund was chosen after the read,** one pair of two. Sign flips by week, two pairs counted: 0.00003 for all months, 0.016 from June.
4. **Speed.** Entered one hour later, +18 before costs instead of 26.
- Prices one hour old at the decision change nothing (+24.6 from June); fixed shares neither (+36.0, t 4.3).
- **Not checked:** fills on raw trades; margin rules for three legs; tax; failure of the exchange.

## What this changes
- **M632 TESTED, first rung.** Next: R1406 (`experiments/two_clocks_fwd`), the fund alone, on 27 nights of October and November never looked at for it, then on recorded quotes from 17 November (looks 9 February and 11 May 2027).
- **For the class:** a contract whose home market sleeps, against a contract on the same thing whose market is awake. The awake one must be nearly the same thing (a fund of the same shares), not a price with a life of its own (a receipt with a premium).
- No money. No order.
