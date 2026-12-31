# PREREG: `resting_asia_weekend_v1` (R1454). The same waiting orders on Asian shares, at week-ends

- **Registry id:** R1454. **Family:** calendar. **Method:** M674 (parents M672, M648; rounds R1452, R1426).
- **Written:** 2026-12-31 (UTC). The lab has already seen how far these contracts moved over whole week-ends (below); nobody has looked at orders inside them. Never edited after the freeze. **Trials:** 1. One read.
- **Owner:** « Vasy continue à chercher les autres marchés fermés » (31 December).

**In plain words.** Orders left waiting far from the price have paid at week-ends on American shares ([R1422](../resting_weekend_v1/FINDINGS.md)) and, narrowly, on indices, metals and currencies ([R1452](../resting_futures_v1/FINDINGS.md)). On Asian shares they were tried on weekday nights only, and lost ([R1426](../resting_asia_v1/FINDINGS.md)); its page named the reason to fear: New York is open during those nights. At the week-end New York is shut too. Nobody here asked. On the middle Saturday SK Hynix alone trades 19 million dollars there.

## The rule: nothing chosen on these contracts
- **Contracts:** R1426's eight on trade.xyz: SKHX, SMSN, HYUNDAI (Seoul), SOFTBANK, KIOXIA (Tokyo), MINIMAX, ZHIPU (Hong Kong), GIGADEV (Shanghai). From the seventh day after their first trade in the Friday-to-Monday files; only if they traded in the six hours before Saturday; not when their exchange keeps the Monday as a holiday. CXMT, UNITREE and SHEIN, listed since July, are printed beside.
- **Orders:** from Saturday 00:00 UTC (R1453's clock), every four hours, from the last trade: one to buy **200 bp** under it, one to sell 200 bp above (the distance of every share page). The first fill of a side ends it. None after Sunday 23:00 UTC, when Tokyo comes back.
- **Served** as in R1452: at the order's price, in the minutes that go more than 5 bp past it, once they have traded 1,000 dollars. **Out** at the last trade before Monday 01:00 UTC (Seoul, Tokyo) or 03:00 (Hong Kong, Shanghai), R1426's hours.
- **Account:** 2,000 euros, 30% a fill, the first eight fills of a week-end (240% of the capital at most, with leverage; the worst week-end says what that means). **Cost in and out:** R1426's, taken from the recorded books at 1,000 dollars: 2.8 bp (SKHX) to 29.5 (SOFTBANK).
- **Data:** minutes of [Hydromancer's copy](https://huggingface.co/datasets/Hydromancer/hyperliquid-reservoir) (CC BY 4.0), from the first Asian contracts (Saturday 21 February 2026) to Monday 9 November: about 37 week-ends, three contracts until June and eight after. Later openings belong to R469.

## What was already seen near it
Hourly prices of SKHX, SMSN and HYUNDAI from 30 May (R1405, pairs), the nights of all eight from June (R1426, R468). **The whole moves of their week-ends were seen too:** R468's openings after a week-end or a holiday gave back part of the move, +119 bp from May to August (p 0.004) and +58.5 from September to 9 November (p 0.27), on trade.xyz and Lighter together. That is a reason to expect something, and it means these dates are not fresh. The New York fund of Korean shares (EWY) is one of the 76 names of R1422, whose best line was a Brazilian fund: a cousin has been read on the same week-ends. So neither the dates nor the size of the moves are new; what happens inside, order by order, is.

## The word
One number a week-end, bp of the capital after costs, 0 without a fill. **PAYS:** t at or above Student's one-sided 5% bar. **LOSES:** mean zero or less. Else **UNDECIDED.** PAYS: a page for 2027, frozen before any closure of January is opened (R469's openings, to 29 January, are left to it), and the count of dollars really traded past each order. LOSES: closed at this rung. UNDECIDED: « not seen », and the same rule goes once to the week-ends our recorder keeps in 2027. No word leads to money.
Printed without a word: costs twice and three times, 20 and 50 bp past, 10,000 dollars in the minutes, the worst price of the last minute, 100 and 300 bp, Friday's price, without the two best contracts and the three best week-ends, by contract, by month; and the control: the same orders on Seoul's and Tokyo's shares on Friday from 01:00 to 09:00 UTC, their exchange open for most of it, out by 11:00.

## Power and forecast
Nothing was measured, so this is assumed: R1422 had 0.16 fill a contract and a week-end, worth +130 bp with a deviation near 350. Eight contracts would give one or two fills a week-end, t near 2 if all of that gain is real. The family passes 13% of the time; two sister pages have passed on fresh data and one, on these very contracts, has lost. So even a real gain is seen about once in two. **P(PAYS) 0.32, P(LOSES) 0.30** (the critic: 0.30 and 0.30). If all is true: about 40 to 100 bp a week-end, 1 to 3 euros a day on 2,000.

## It failed because (written before)
1. Chips have news at week-ends, and the crowd that trades SK Hynix reads it. 2. The nearest order is hit by the start of a long move. 3. Three contracts for half of the year. 4. SOFTBANK and GIGADEV trade so little that their last trade is not a price. 5. June to October 2026 was a wild season for these shares, in both directions.
