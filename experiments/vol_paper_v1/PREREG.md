# R593 / M621 `vol_paper_v1`: does selling a week's insurance on four coins still pay from October 2026 on? (paper)

Follows R592 ([findings](../vol_sale_v1/FINDINGS.md)), whose page promised this lane. Owner, 2026-12-24: « des frais qui sont hyper bas. Et au final, qu'est-ce qui marcherait ».

## What is known
- **R592, frozen, coins never read before:** SOL and XRP, half each, 94 weeks from December 2024: +57.4 bp of the coins a week after costs (t 2.97); XRP +101.0, SOL +14.2; +0.8 over the last 25 weeks.
- **The four coins, a quarter each, same weeks:** +34.4 (t 2.47, deviation 145). BTC and ETH alone +11.6 (t 0.92); these two come from R409's rows (coin-settled options, sold at 9.8 and 11.9 bp under the mark a straddle), not from this program. R411: bitcoin's premium was near nothing in 2026.
- **Nothing of SOL's or XRP's options, nor of any week's gain here, was looked at after September 2026.** Two other pages of this repository (R751, R755) read one-day options on BTC and ETH to November 2026, over announcements and week-ends; their verdicts are known to me, no weekly figure is.

## The rule: R592's frozen code, new weeks (`scripts/run_vol_paper.py`)
- **Weeks:** every Friday from 2 October 2026. The first 12 of them are already past at the freeze: nobody here has opened them, but the lane is not wholly made of days to come. **Coins:** BTC, ETH, SOL, XRP, all on Deribit's dollar-settled options, a quarter each (the others when one has no trade).
- **Entry, sale, hourly hedge, end:** as in R592, word for word: the strike nearest the index of the first hour with a trade from 08:00 UTC, sold at the volatility of its mark; the hedge at the end of every hour; the end at 08:00 of the next Friday; funding counted.
- **Costs, bp of the coin:** 6 under the mark an option (the middle taker sale was 2.5 on BTC, 3.5 on ETH, 5.7 on SOL, 4.8 on XRP), fees 3 an option, delivery 1.5, hedge at Lighter's measured cost (0.283, 0.312, 0.324, 0.77 a side).
- **Nothing is recorded meanwhile:** trades, prices and funding come from the public archives at the date of the look. The program stops if a Friday has no option trade at all on the server, if a price hour or a month of funding is missing; a coin without a trade near the money that Friday is printed and the others share its place. If the server has lost Fridays,
  the look is not made and the page says so: no other source replaces it.
- **Changed from what R592 announced: no bought far option in the number.** On the read weeks a call and a put 25 to 40% away cost 38 bp of the coin a week on SOL and 73 on XRP before fees, more than the whole gain of the four coins; three of the four traded on fewer than half of the Fridays. The loss is capped by size instead:
  at most one euro of coins, all four together, for one euro of capital.

## The looks (mean of the four coins after costs, t with 2 lags)
| Look | Fridays | Not before | Words |
|---|---|---|---|
| 1 | 38, to 18 June 2027 | 5 July 2027 | PAYS: t ≥ 2.3. STOP: t ≤ −1. GO ON: the rest |
| 2 | 77, to 17 March 2028 | 5 April 2028 | PAYS: t ≥ 1.75. GONE: mean at or under zero. UNDECIDED: the rest |

**Power** (`results/power.txt`, read weeks drawn at random in pairs): as good as the read weeks (+34): PAYS 65% by the second look; half as good: 28%; nothing: 6%, stopped at the first look 17%.
This drawing holds no crash worse than those of the read weeks: with one, PAYS is rarer. An answer PAYS or STOP at the first look is final, and the program refuses the second.
Printed beside, no word: before costs, costs twice, the hedge at 5 bp a side on one account, each coin.

**What follows.** PAYS: a strategy card for the owner, with the margin of both venues, after the lab's money gate; at most one euro of coins for one of capital, since such a sale would have lost about 19% in one week of November 2022 on SOL alone (volatility sold assumed). STOP, GONE: the family is closed for these coins. UNDECIDED: the figure is given with its error and joins the
older weeks; no third look.

**Checked before the freeze:** the program, asked for four Fridays of August 2026 that R592 had read, fetched them again and gave the same strikes, volatilities, gains and costs to the fourth decimal (`results/check.txt`).

## It failed because…
1. The premium has gone: sellers came once the market was known (R411 on bitcoin, the last half-year on XRP).
2. A crash week: one is enough to take away half a year.
3. 77 weeks are too few for half of the gain.
4. One archive closes or changes its form.

## Forecast
Chance that the four coins still pay something: 0.45, half of the read gain or all of it, alike. PAYS 0.24 by the second look (0.45 × 0.47 + 0.55 × 0.06); STOP at the first 0.11; mean above zero at the last look taken 0.67.
