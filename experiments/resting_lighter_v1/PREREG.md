# PREREG: `resting_lighter_v1` (R1423). The same waiting orders, rule unchanged, in another platform's book

- **Registry id:** R1423. **Family:** calendar. **Method:** M645 (parents M644, M515; rounds R465, R1422).
- **Written:** 2026-12-28 (UTC), before R1422 was read and before any candle of Lighter's share contracts was fetched for it. Never edited after the freeze.

**In plain words.** R1422 asks whether orders left waiting 2% away pay on trade.xyz while New York is shut. Lighter lists many of the same shares, has another crowd, another book, and takes no fee. If the gain comes from people in a hurry on a day when nobody can hedge, it must be there too. If it comes from trade.xyz's own candles, it must not.

## The rule
**[R1422's](../resting_weekend_v1/PREREG.md), word for word:** same distance (200 bp), same clock, same fill (5 bp beyond), same exit (Monday 04:00 UTC), same account, same charge of 7.85 bp, no hedge. The program calls R1422's functions.
- **Contracts:** R465's list of R462's shares on Lighter, 49 of 50 (IREN was listed on 4 November), from seven days after the first candle, with a trade in the four-hour bar that ends on Saturday 00:00 UTC. A bar without volume counts as no trade.
- **Prices:** Lighter's public four-hour candles. A candle opens at the last close: it cannot create a fill, but the printed line of the Sunday rule enters at the last price before the hour, which flatters it.
- **Cost:** Lighter's standard account pays no fee ([page](https://docs.lighter.xyz/trading/trading-fees)). Selling or buying 1,000 dollars at the market on Monday between 03:00 and 06:00 UTC cost 2.2 bp for the middle contract and 5.5 on average (46 contracts, seven Mondays of recorded books, costs only, [output](results/cost.txt)). 7.85 is above it.

## The answer
One number a week-end, bp of capital, on R1422's **26 week-ends** (5 December 2025 to 24 April 2026 and 18 September to 6 November 2026).
- **PAYS:** mean above zero at the one-sided 5% bar of Student's law. **LOSES:** mean zero or less. **UNDECIDED:** anything else.

The 16 week-ends that chose the rule on trade.xyz are printed with no word: Lighter's prices follow trade.xyz's (0.96 in R465), so they would mostly repeat what is known (counted in, they alone could make PAYS come out three times in ten).

Printed with no word: R1422's lines, three periods, the control while New York is open.

**The same week-ends as R1422 are not a second proof.** The two books hold the same shares on the same days, so a week-end of news hurts both. This read tells whether the gain belongs to one platform's book or to the closed market. Lighter's Sunday gain on these weeks has been read (R465).

## Power and forecast
No high or low of this book has been seen on any week. If it paid what trade.xyz paid on its learning week-ends, R1422's own figures hold: PAYS 80%; half of it, 32%; a quarter, 13%; nothing, 4%. Fewer contracts mean fewer fills: the winter holds 10 to 19, the autumn 49.
- All 0.10, half 0.35, a quarter 0.30, none 0.25: **P(PAYS) = 0.24, P(LOSES) = 0.24.**

## It failed because (written before)
1. From February to April Lighter's push was given back only on Monday between 04:00 and 10:00 New York (R465, whose most likely reading is that its outside prices came back then): the exit, at midnight New York or an hour before, is then too early. 2. Market makers copy trade.xyz's price, so there are few excursions. 3. Too few contracts last winter. 4. Quiet contracts: a print of a few dollars fills nobody, and the volume of the bar of the fill is not checked. 5. The gain was trade.xyz's summer, and nothing more.

## What each word changes
- **PAYS:** if R1422 also pays, its forward page takes both books; if not, the forward page is Lighter's alone, with a chance written lower.
- **UNDECIDED:** Lighter is printed beside trade.xyz on the forward page, with no word.
- **LOSES:** the gain, if R1422 finds one, belongs to one book, and its page says so.

No stake from this page. Lighter does not name France among the places it refuses ([lab page](../../docs/reviews/venue_access_fr_20261110.md)) and has no authorisation in Europe.
