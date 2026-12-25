# FUNDWK1: a contract against its own recipe over the week-end (R1407)

- **Registry id:** R1407. **Family:** calendar. **Method:** M633 (parents R1400, R1402; rounds R462, R465, R530).
- **Date:** 2026-12-25, before any direction or gain of the cases below is looked at. **Trials:** 2 (part A decides; part B only chooses the next step).

## Question
Over a closed market the common move is news and stays; the relative move is mostly noise and comes back near the reopening (R1400, R1402). For two shares, part of the relative move is still news. **For a fund that pays two or three times a share, none of it is:** fair value = 1 + L × (the share's move). Does the contract that drifted from its recipe give the drift back by Sunday midnight, and does that pay the cost?

## What the lab knows
- Pilot of 2026-12-25 on trade.xyz, week-ends of May to September 2026, already read: the eight sets of part B give +24.4 bp of all legs a week-end after costs (21 week-ends, t 2.9, whole-window weights), 0.70 of the drift back ([`results/seen.txt`](results/seen.txt)). R1406 (this morning): a cousin of the same trade, week nights, had summer +22.6 and autumn −4.3.
- No round read a leveraged fund against its share, nor MEXC's stock contracts at week-ends (`scripts/seen_rounds.py --pages leveraged weekend`; register and methods searched for SOXL, KORU, TQQQ).

## Rule
1. New York's clock. **Reference:** last trade before Friday 20:00. **Decision:** last trade before Sunday 16:00 (each at most an hour old). **Entry:** first trade after 16:00. **Exit:** first trade after midnight, waited for six hours at most; a case still open then is counted and printed.
2. Drift = [fund's move − L × share's move] / (1 + |L|), in bp of one dollar over all legs. Trade against it, 1 dollar of the fund for L of the share. The fund's multiple is reset at Friday's 16:00 close; seen from 20:00 it is L(1 + a) / (1 + L a), with a the share's move between the two (part A).
3. **Part A (decides):** the eleven pairs of MEXC in `EXACT`, week-ends of 12 June to 6 November 2026, each from its listing. Trade when the drift is at least twice the pair's cost there and back. Prices: five-minute candles, close of the first one with volume after the instant.
4. **Part B:** trade.xyz, the eight sets of `COUSINS`, weights fitted on weekday candles to 29 September, trade at 10 bp or more, week-ends of 2 October to 6 November (six). Prices: first trade of the hour. The payments between contracts are left out (sealed after 22 October by R278).

## Costs
- **Part A:** `costs.json`: taker fee (0 to 4 bp by contract, read on the exchange's own list) plus the cost of 1,000 dollars in the book, the dearer of two readings today, New York shut. 5.9 bp there and back in the mean of the expected trades. **Assumed the same in summer.**
- **Part B:** Sundays of November and December, 1,000 dollars, 0.9 bp of fee (`SIDE_B`; ASML, QCOM, AMAT, MRVL, INTC assumed).

## Supply and power (sizes and counts only, `results/power.txt`)
71 trades of 194 cases in 21 week-ends, mean drift 24 bp, middle 18. With a noise of 15 bp a trade: PAYS 98% if 0.7 comes back, 58% if half does, under 1% if nothing. With 30 bp: 67%, 33%, 0%. **Part B: six week-ends pass at 32% even if the summer lives on;** so it gives no word that counts.

## Words (week-ends averaged, one number each; Student, one chance in twenty)
- **PAYS:** after costs above zero at that bar, and mean above zero at twice the costs. **ABSENT** (read before RETURNS): after costs under zero at that bar. **RETURNS:** above zero at that bar before costs only. Else **UNDECIDED**.
- **Part A, PAYS or RETURNS:** the law holds where the recipe is exact; next, the pairs a French resident can reach (Hyperliquid, Lighter) at recorded quotes. **ABSENT or UNDECIDED:** leveraged pairs are left.
- **Part B is a description; only the sign of its mean counts.** Mean after costs above zero: a forward page on the recorded books, read after R530's last look (30 July 2027), with the days New York is shut alone as rider (HOLI1). Otherwise the idea is left to R530.
- **No money on any word.** MEXC refuses French residents.

## Forecast
P(A PAYS) 0.40: the exact recipe lifts it above the calendar family's 14%; a robot that quotes the fund from the share lowers it (several of these contracts trade a flat 4,000 dollars an hour, day and night: the house's own prints). P(A PAYS or RETURNS) 0.68. P(B's mean above zero) 0.66.

## It failed because (written before)
1. The drift is the bounce of one last print, gone at the entry.
2. MEXC's fund contract follows its own index, frozen on Friday, until Monday morning in New York, not midnight.
3. The exchange's index for the fund and for the share come from two sources.
4. The gain sits in SOXL and SOXS against a SOXX nobody trades.
5. One week-end carries it.
