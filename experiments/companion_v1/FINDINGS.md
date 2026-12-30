# R1442 `companion_v1`: which second strategy to hold with one that pays. Read once, 2026-12-30

**Words: A GOOD FIRST, B UNDECIDED, C HOLD ALL, D UNDECIDED.** No stake follows.

| Yearly Sharpe over the 36 months after the choice | Outside America, 10 starts, 1988 to 2015 ([read](results/read.txt)) | America, 18 starts, seen before ([learn](results/learn.txt)) |
|---|---|---|
| The strategy alone | 0.42 | 0.68 |
| With one other taken at random | 0.57 | 0.93 |
| With the most opposite of the past | 0.62 | 1.16 |
| With the one that gained most in its bad months | 0.66 | 1.60 |
| With the best one alone | 0.70 | 2.22 |
| With the best Sharpe of the two together | 0.76 | 2.12 |
| **With all of them (64 and 121 on average)** | **1.28** | **2.41** |

- **A** `together` less `opposite` +0.14 (t 4.4, 9 starts of 10). **B** `opposite` less `random` +0.06 (t 1.7). **C** `all` less `together` +0.50 (t 4.3). **D** `together` less `alone best` +0.06 (t 1.3).
- **A contrary fades:** a past link of −0.45 is −0.25 afterwards (−0.53 and −0.29 in America): a little under half of it is gone.
- **What it means.** The best pair by its past Sharpe beats the most opposite pair, and holding everything beats both. The formula says why: S = (S₁ + S₂)/√(2(1 + ρ)); at ρ = −0.25, a partner with no gain gives S₁ × 0.82, less than S₁ alone; a partner that pays as much gives S₁ × 1.63. (No arm of the test holds a partner that pays nothing: this part is arithmetic, not a measure.)
- In the bad months of the strategy held (its worst tenth), the most opposite partner cuts the loss from −1.73 swing to −0.55; a random one to −0.90, the best one to −0.86, all of them to −0.11.

## Beside: two of the lab's own leads on one account of 2,000 dollars, and what gains when they lose
**Days already read; a description, not evidence.** W: week-end orders (R1425). P: people-only order (R1440, lots of 1,000). K: forced-sale volunteer (R1435). [Program](results/desk.py), [output](results/desk.txt).

| 8 December 2025 to 9 November 2026, 337 days | $ a day | Worst week | Worst month | Weeks above zero |
|---|---|---|---|---|
| W alone, the frozen rule, 5x, whole account | +4.54 | −111 | −2 | 65% |
| W at 8x (chosen after seeing the loss of 30 May) | +4.38 | −66 | −61 | 63% |
| W at 8x + P | +5.24 | −66 | −50 | 76% |
| the same, W cut to what the queue would serve | +3.68 | −77 | −64 | 59% |
| the same uncut, half of each gain | +2.62 | −85 | −74 | 49% |
| **cut by the queue, then half of all** | **+1.84** | **−90** | **−81** | **47%** |

- The window stops before P's weaker December. K is not in it: K and P together, 28 September to 27 December (83 days), +4.57 a day, worst day −27, and their bad days are partly the same (link 0.39). Margin of the three: about 1,850 dollars of 2,000 at the leverage assumed, so nothing is left to move between venues: not to be held together as it stands.

**Who gains when they lose** ([program](results/contrary.py), [output](results/contrary.txt), to 26 September 2026; 2,000 dollars in each):

| | Own gain | Link with W, 36 week-ends | On W's 8 worst (W: −22 $) | Link with P, 229 days | On P's 15 worst days | On P's 15 best days |
|---|---|---|---|---|---|---|
| Slow trend | t 1.4 | **−0.60** | +10 | +0.10 | −3 | +12 |
| Volatility bought for the week-end (R597) | t 0.9 | **−0.42** | **+66** | +0.09 | −4 | +17 |
| A short on bitcoin and ether | t −1.2 at week-ends | −0.41 | +47 | −0.08 | −35 | −13 |
| Carry | t 3.0 | −0.29 | +7 | +0.15 | −1 | +3 |
| Break of the day followed | t 0.9 | −0.03 | +13 | +0.17 | +9 | **+46** |
| One-day straddle | t −3.4 | −0.02 | −11 | +0.20 | +5 | **+52** |

- **W has contraries: the slow trend and the volatility contract.** Neither has a gain of its own that can be seen on those week-ends. With 400 dollars of volatility the account makes 4.70 instead of 4.59 a day, worst week −57 instead of −66, but its deepest fall is 90 instead of 67.
- **P has none here.** The break and the straddle gain a little on its worst days (+9, +5) and far more on its best ones (+46, +52): P is paid by agitation. Its worst days are small (−1.5 dollar on average).

## What could be wrong
- Factors known because they worked; no cost; same years as America; ten starts that share long trends.
- The account: W counts fills from candles (the queue is guessed by one ratio); 8x was tried after seeing the loss of 30 May; 68 days without a copy of Paradex count zero; P fades (R1441), K is one autumn. Three venues, none licensed in France but Kraken.
- V was measured on Bitfinex's contract; its rule was chosen on part of these weeks. The straddle's price is assumed (1.05 × 0.8 × the 30-day implied volatility). Thirty-six week-ends and eight worst ones: each link has an error of about 0.15.
- The critic (Sonnet) checked the figures and corrected eight sentences, among them "V is the only contrary of W", which was false.
