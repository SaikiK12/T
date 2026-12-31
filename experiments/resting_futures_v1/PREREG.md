# PREREG: `resting_futures_v1` (R1452). Orders left waiting 1% away on indices, metals and currencies while the futures market is shut

- **Registry id:** R1452. **Family:** calendar. **Method:** M672 (parents M644, M640; rounds R1422, R1417).
- **Written:** 2026-12-31 (UTC), before any gain of the winter was looked at. Never edited after the freeze. **Trials:** 1. One read.
- **Owner:** « Vasy continue à chercher les autres marchés fermés » (31 December).

**In plain words.** On trade.xyz the S&P 500, the Nasdaq, gold, silver, copper, the euro trade all week-end while Chicago and the currency market are shut. Whoever must trade then has nobody but the crowd in front. Orders left 2% away have paid on share contracts ([R1422](../resting_weekend_v1/FINDINGS.md)); nobody here had left one on these contracts. This page asks whether an order 1% away is paid there too.

## What was known
- **The Sunday bet does not carry.** The move of the whole week-end is not given back on these fourteen contracts together: +2.7 bp (R464), copper apart (R1417, undecided). That is another question: a push that heals on Saturday leaves nothing for Sunday.
- **The rule of the venue** ([oracle price](https://docs.trade.xyz/protocol/mechanics/oracle-price), read 31 December): with no outside price, the reference follows the venue's own book with a 30-minute memory, inside bounds of 2 to 10% around the last outside price. Outside prices stop on Friday 17:00 and come back on Sunday 18:00, New York ([list](https://docs.trade.xyz/consolidated-resources/specifications-and-schedules/specification-index)).
- **Who pays, and why must they:** a holder closed by force, or in a hurry on a day when nobody can hedge in Chicago. **What the thesis forbids:** the same orders must not pay while futures are open.
- **An older copy of the idea** ([output](results/older.txt), [program](results/older.py.txt)): the same runner on Binance's tokenised gold, 300 week-ends from 2021 to September 2026, at Binance's fees (22 bp in and out): 51 fills, +38.9 bp each, t 3.6, above zero each year but 2026 (8 fills, −9). Tokenised euro: 21 fills, +33.5, t 2.7. On Fridays with the market open: −51.7 and −0.2. Weak point: gold served only when the price goes 20 bp past, t 1.1. R947 had read the week-end moves of these years, not waiting orders; four distances were printed (30 to 100 bp).

## The rule (nothing free)
- **Contracts:** trade.xyz's on indices (SP500, XYZ100, JP225), metals (GOLD, SILVER, PLATINUM, PALLADIUM, COPPER) and currencies (EUR, GBP, JPY), from the seventh day after their first trade in the data, and only if they traded in the six hours before Friday 17:00. **Oil and gas are left out of the word and printed beside:** ministers and wars speak at week-ends, and on the pilot a fill there earned a third of the others'. It was dropped after the fifteen contracts had been seen together, where it raises the mean (+67 to +101) and the worst week-end (−80 to −217). I also remember from the news that oil moved violently at some week-ends of early 2026: the reader must know that leaving it out is not blind.
- **When:** from Friday 17:00 to Sunday 18:00, New York. Every four hours, from the last trade, one order to buy 100 bp under it and one to sell 100 bp above it. The first fill of a side ends it.
- **Served** at the order's price, in the minutes that trade more than 5 bp beyond it, from the second minute on, once those minutes have traded 1,000 dollars in all (the candle does not say how many beyond the order). **Out** at the last trade before Sunday 20:00, New York.
- **Account:** 2,000 euros, half of the capital in each fill, the first eight fills of a week-end (margin apart for each contract). **Cost in and out: 5 bp** (0.3 to wait and 0.9 to cross at the [reduced fees](https://docs.trade.xyz/protocol/fees), 3.8 for the spread); **gold 15**, which has no reduced fee (3 and 9); **JP225, GBP and PALLADIUM 10**: at the way out of eight week-ends already read, 1,000 dollars crossed cost 8.1, 6.0 and 4.2 bp on average there, 0.1 to 2.6 elsewhere ([books](results/way_out.txt), [program](results/way_out.py.txt)).
- **Data:** one-minute candles of [Hydromancer's copy](https://huggingface.co/datasets/Hydromancer/hyperliquid-reservoir) (CC BY 4.0), 21 November 2025 to 13 April 2026: 20 week-ends, Saturdays 29 November to 11 April. First Saturdays: XYZ100 November; gold, silver, euro, yen 27 December; copper 17 January; platinum 31 January; palladium 7 March; SP500 21 March.
- **What had been read of that winter:** the moves of copper (R1417), of the euro and the yen (R1401) and of pairs (R1402) over whole week-ends; never an order waiting inside them, never the Nasdaq, gold or silver alone.
- **What the press had told me,** by search titles and extracts on 31 December: that gold moved at a week-end after strikes on Iran and [kept part of it on Monday](https://cryptoslate.com/hyperliquid-gold-perps-front-ran-cme-after-iran-strikes-and-the-monday-gap-exposed-a-new-weekend-leader/), and a silver crash. So one or two week-ends of this winter carried real news: against the rule, and not a reason to leave any out.

## The word
One number a week-end, bp of the capital after costs, 0 without a fill. **PAYS:** t at or above Student's one-sided 5% bar. **LOSES:** mean zero or less. Else **UNDECIDED.** PAYS or UNDECIDED: a page for the closures of 2027 is frozen before any of them is opened. LOSES: closed at this rung. No word leads to money.
Printed without a word: costs twice and three times, served 20 and 50 bp beyond, the worst price of the last minute, out later, 75, 150, 200 bp, the control, oil and gas, by kind, by contract, by week-end, without the two best contracts and the three best week-ends.

## Seen first: 29 week-ends, 25 April to 7 November 2026 ([output](results/pilot.txt))
| Bp of the capital a week-end | mean | t | halves | worst | euros a day |
|---|---|---|---|---|---|
| **the rule** (76 orders reached, 71 taken under the limit of eight, +54.9 each, 70% won) | **+67** | 3.8 | +69, +65 | −80 | 1.92 |
| costs three times | +48 | 2.9 | +42, +53 | −130 | 1.36 |
| served only 20 bp beyond; 50 | +44; +32 | 3.4; 2.6 | | −83; −161 | 1.24; 0.91 |
| 75 bp away; 150; 200 | +63; +72; +57 | 4.2; 3.3; 2.4 | | −91; −111; −69 | 1.81; 2.06; 1.63 |
| without the two best contracts | +31 | 2.5 | +29, +34 | −158 | 0.89 |
| **futures open** (Thursday 20:00 to Friday 14:00, out 17:00) | +4 | 1.0 | 0, +7 | 0 | 0.11 |
| with oil and gas | +101 | 4.4 | +65, +135 | −217 | 2.88 |

**Tries counted:** six distances and two references on all fifteen contracts, then four distances without oil. 100 bp was kept because both halves pay alike, not because it pays most. **Its weak point:** 35 of the 71 fills are on the Japanese index and palladium, thin contracts that hardly existed last winter; silver earned 5 bp a fill. **A second program,** written from the rule alone by a critic, gives the same fills, mean, sum, t and worst (before the cost of the three thin contracts was raised from 5 to 10: +70, t 3.9). Its harder cases, then: out at the next minute that goes against us +59 (t 3.5); 30 bp of costs everywhere +40 (2.5); served only if the minute closes beyond the order +46 (2.7), second half +24. In 38% of the fills the price came back within the minute, and those earn most: a queue may not have been served there.

## Power ([output](results/power.txt))
The pilot's week-ends drawn on the winter's calendar: about 19 fills. All of the gain real: PAYS 57%, LOSES 4%; half: 29%, 22%; none: 10%, 55%. A winter wilder than the summer would give more fills, and worse ones.

## Forecast
Calendar family: 13%. For: three reads of the same idea on shares, the older gold, the control. Against: a few fills, other contracts than the pilot's, gold of 2026. All real 0.35, half 0.35, none 0.30: A critic says 0.30. **P(PAYS) 0.30, P(LOSES) 0.27; P(oil and gas would have lowered the week-end's mean) 0.60.**

## It failed because (written before)
1. A week-end of war or of metals in free fall ran over three orders at once. 2. The Japanese index and palladium made the pilot. 3. Large contracts are watched by robots that heal pushes before 1%. 4. The candles show prices nobody waiting could have had. 5. Twenty week-ends are too few.
