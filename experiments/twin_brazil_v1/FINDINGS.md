# R582 findings: in Brazil, going into the rare share only when it is far under its habit paid after costs, mostly in shares that trade little (both looks read, 2026-12-23)

**Final word: PAYS.** 1995-2002 and 2008 to September 2026, every company with two listed classes, at the exchange's own closing bid and ask: **+2.76 bp a day of a whole place out, after costs (error 0.76, t 3.6)**, on top of what the most traded share does. Without the days a dividend or right goes off: +2.34 (0.79), PAYS too.
Counted on all the money, idle days included, 2,000 € in five places made **+0.80 bp a day (0.35), 2.0% a year** on top of the shares.
The first look, on 1995-2002 and 2008-2019 alone, had said UNDECIDED: +1.80 (0.95). The last look added 2020 to 2026, which R583 had read one minute before; rule and code were frozen before either.

**The word holds for whoever reads both quotes before sending the orders, or puts one price on the pair. For whoever trades at any price it falls to UNDECIDED, and nothing shows before 2020** (point 1 below; found by the second reader, after the read).

**With 2,000 €: no stake.** Brazil can be reached since December 2025, but the broker takes 5 dollars a month from whoever holds a share there by its price list, 20 by its help page: 2.6% or 10.6% a year of 2,000 €, against a gain of 2.0 to 3.5%.
On the owner's 56 pairs the same rule made +1.7% a year on top of the shares with five places of 400 €, +3.2% with two of 1,000 € (the best t of eight sizes looked at), in 2 to 3 calls a year; but its 800 bp line and its cut places were chosen on those very years. The three conditions for paper hold (the code prints "yes"): it goes on paper first.

## By year
Net, bp a day of a whole place out, and whole places times days out.

| | 1995 | 1996 | 1997 | 1998 | 1999 | 2000 | 2001 | 2002 | 2008 | 2009 | 2010 | 2011 | 2012 | 2013 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| net | +1.3 | −0.3 | −1.7 | −6.1 | +8.2 | +13.0 | +12.2 | −5.5 | +0.6 | +3.3 | +0.5 | −0.8 | +10.0 | +2.0 |
| days | 100 | 536 | 900 | 1,467 | 980 | 537 | 174 | 543 | 1,633 | 1,684 | 1,066 | 533 | 368 | 938 |

| | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| net | +5.6 | +0.5 | +5.0 | +5.1 | +2.3 | −1.9 | +5.3 | +5.8 | +3.6 | +3.9 | +7.2 | +11.5 | +7.6 |
| days | 622 | 773 | 935 | 873 | 700 | 691 | 1,278 | 1,099 | 1,031 | 1,226 | 424 | 195 | 519 |

- 21 years of 27 above zero, 17 of the 19 since 2008. The best year, 1999, makes 13% of the sum; without it +2.50 (0.78).
- **Half of the sum (51%) comes from 2020 to 2026,** at +5.34 a day. The gain has not faded since the first years.
- 1997-1998: the votes kept losing against the preference shares and the rule bought them all the way down, as the protocol feared.

## What the rule did
A call is a way in and a way back: two changes, four orders.

| | |
|---|---|
| Calls | 434 in 106 companies, 16 a year (21 since 2020); 110 days of trading; part of a place 0.44 |
| Their gain, bp of the money put in | mean +385, middle +438, 69% above zero; best +8,488, worst −10,628, **skew −0.7: the losers are fewer and larger** |
| How they ended | the distance was gone 404 times (+71,757 bp of a place); still held on the last day 14 (−4,609); no quotes any more 16 (−6,955) |
| Before costs | +5.09 (0.79) |
| The average rare class, always held, before costs | +0.83 (0.55) |
| **The rule less that average, same days, before costs** | **+4.27 (0.88), t 4.8:** it is the distance that pays, not the rare class |
| The rare class is the one with votes (348 calls) | +1.94 (0.80); to 2019 +1.27 (1.01), since 2020 +3.98 (0.91) |
| The rare class is a preference share (87 calls, 37% of the sum) | +9.46 (2.64); to 2019 +6.75 (2.72), since 2020 +14.73 (6.08) |
| The ten best calls / the ten worst | 25% of the sum / −22% |

- **Six best,** bp of a place: BPAC5 2026 +2,168; GGBR3 2015-17 +1,861; RCSL4 2023 +1,647; CESP3 2000 +1,595; OIBR3 2013 +1,478; PMAM4 2008 +1,409.
- **Six worst:** BBAS3 1997-98 −1,677; TLSP3 1997-99 −1,619; GETI4 2002 −1,413, still held; BRAP3 2013-14 −1,398; TEPR3 1997-98 −1,332; BBDC3 1999-2000 −1,303.

**The curve.** What the rare class does over the next twenty days, by its distance, before costs, bp a day: at −2,709 bp +17.2; −1,125 +4.2; −573 +2.4; −183 +0.6; +177 +0.6; +577 −1.2; +1,137 −1.9; +3,083 −7.1. It falls all the way (two middle points tie), as a gap that comes back must.

## Hunting for the error
1. **How the order is passed** (`results/fills.txt`, after the read). The code reads the closing bid and ask, tests the cost on them and trades at them.

   | | Net, bp a day | Without right days | Word |
   |---|---:|---:|---|
   | Frozen: the quotes of the close are read, then traded | +2.76 (0.76) | +2.34 (0.79) | PAYS |
   | Decided the evening before, worst price written on the order | +2.95 (0.72) | +2.53 (0.76) | PAYS |
   | Decided the evening before, nothing done above 500 bp of cost | +2.62 (0.71) | +2.23 (0.75) | PAYS |
   | **Decided the evening before, traded at any price** | **+1.92 (0.84)** | **+1.52 (0.87), t 1.74** | **UNDECIDED** |

   The protocol's sentence can be read both ways. **Traded at any price, nothing shows on 1995 to 2019: +0.71 (1.04), and +0.27 (1.09) without right days;** 2020 to 2026 make it up, +5.33 (1.05). Quotes here can be 1,000 bp apart, and a day later they are others.
   The price written is one price for the difference between the two shares, both filled at the quotes of the close. Two orders with a price each, one of them filled alone, or an order filled during the day: not tested, and nobody knows on which side the error falls. With five places, the choice among several calls uses the quotes of the day of the trade: a small look ahead for the ways decided the evening before.
2. **The gain sits in shares that trade little** (`results/after.txt`, after the read). By what the rare class trades a day, million reais: 0.1 to 0.3 +4.05 (1.41); 0.3 to 1 +2.48 (1.11); 1 to 5 −0.03 (1.10); above 5 +2.52 (1.54). **All above 1 million: +0.98 (0.90), not proven;** to 2019 −0.09 (1.02), since 2020 +4.42 (1.69).
   A place of 2,000 € (12,000 reais), cut as the rule cuts it, is more than a tenth of the rare class's trade of that day in 15% of the ways in and 24% of the ways out; a place of 400 €, in 4% and 11%. The file gives no size for the quotes. **This is the weakest point.**
3. **A third of the sum is made on 183 days when a gap moved by more than 1,500 bp** (+64,484 bp on 116 of them, −44,796 on 67). Without them +1.86 (0.73), t 2.55: still above zero.
   Three moves near a tripling, announced in the protocol: ARCZ3 on 2009-11-17, held, −708 bp of a place; CTAX3 on 2010-06-24 and 25, not held.
4. **A few companies?** No. Without the best, OIBR, +2.51 (0.76); without the five best, 33% of the sum, +1.95 (0.78). Without Telebras, whose break-up of 1998 the file does not follow, +2.70 (0.78).
5. **Late or dear.** Two days late +2.19 (0.77), five +1.64 (0.73). Costs of the quotes twice +2.31 (0.75), three times +2.51 (0.79): the number does not fall in line, perhaps because dearer quotes also refuse more calls (not checked). In at 600 bp +1.94 (0.62), at 1,000 +3.36 (0.91).
6. **Whole places** +3.82 (1.07); **a habit that never forgets** +2.58 (0.53): see [R583](../twin_memory_v1/FINDINGS.md).
7. **Chance.** Two looks let 4 to 5% of worthless worlds through. With the family's pass rate as prior (14%), the chance that this is nothing is at least 5.7%, and at least 26% on the weaker of the two numbers that had to pass (t 2.97); with half of that prior, 11.5% and 43% (Campbell Harvey's floor, −e·p·ln p). The result is likely, not certain.
8. **Done again by somebody else.** An agent given the protocol and the prices wrote its own program ([its report](../../docs/reviews/room_20261222/twin_critic_and_second_program.md); I ran again only the order at any price and the line without Telebras). With its own reading of the words: +2.17 (0.87), 438 calls. With the code's reading: 434 calls of 434 the same, 432 within 1 bp, +2.76 (0.77). What moved it: the moment the cost is tested (+0.79, point 1); the swing as a root of a mean square rather than a middle value (−0.29); the rest under 0.15 each.
   Of the thirty calls that weigh most, 26 could have been done, one is doubtful, three not: two losses without a trade or a quote at the end (GETI4 2002, TCSL 2010-11) and one gain larger than the day's trade (ALPA 2013, +1,096).

## What a holder lives
On top of what the shares do; bp a day of all the money in the places, idle or not. A year is 252 days of trading: 1 bp a day is 2.5% a year, 50 € on 2,000 €. The three-month bill pays about 4.4% a year in dollars. Orders at 1 €.

| 2,000 € in all | Net, bp a day | A year | Calls a year | Money out | Deepest fall against the common shares | Years below zero |
|---|---:|---:|---:|---:|---:|---:|
| **Brazil 1995-2026, five places of 400 €** | **+0.80 (0.35)** | **+2.0%** | 8.1 | 39% | −21% | 8 of 27 |
| Brazil 2020-2026, five places of 400 € | +1.40 (0.59) | +3.5% | 8.7 | 39% | −8% | 1 of 7 |
| Owner's 56 pairs 2010-2026, five places of 400 € | +0.69 (0.24) | +1.7% | 2.9 | 17% | −5% | 3 of 17 |
| the same, two places of 1,000 € | +1.26 (0.42) | +3.2% | 2.2 | 33% | −10% | 3 of 17 |
| the same, one place of 2,000 € | +1.53 (0.63) | +3.8% | 1.4 | 43% | −19% | 5 of 17 |
| the same, one place, never cut | +0.78 (1.72) | +2.0% | 1.4 | 69% | −65% | 5 of 17 |

- The protocol's own sizes, Brazil, 1995-2026: five places of 2,000 €, cut, +1.29 (0.36), never cut +4.13 (1.28); one place, cut, +1.50 (0.79), never cut +4.63 (3.64).
- **Its shape** (Brazil, five places of 400 €, cut): half of the days and 54% of the months above zero; worst day −643 bp, best +622, skew of days −0.1; worst month −635 (June 2013), best +732 (March 2017, 14% of the gain). Day by day it is even; call by call the losers are the large ones.
- The lines of the 56 pairs are **in sample**: middle quotes, the spreads of one day of December 2026, and the years on which the 800 bp line and the cut of the places were chosen. Two places are shown because the money is out twice as often, not because they were chosen before.
- **One whole place of 2,000 € in Brazil** fell behind the common shares by 218% of its size at the worst (days added up, not compounded). Cut places fell behind by 53%.

## Access, fees and tax, read on the broker's pages (2026-12-23)
- The protocol said that nobody here would trade in São Paulo. **Written without checking, and wrong on access:** Interactive Brokers opened it to clients outside Brazil on 11 December 2025 ([release](https://www.interactivebrokers.ie/en/general/about/mediaRelations/12-11-25.php)): 0.07% a trade, no minimum ([prices](https://www.interactivebrokers.ie/en/pricing/commissions-stocks.php)).
- **The monthly fee, on two pages that disagree.** Price list of the Irish branch, the one French clients deal with: "Custody Fee (Retail Investors) … USD 5.00", "charged to retail accounts with activity or open positions during the month" ([other fees](https://www.interactivebrokers.ie/en/pricing/other-fees.php)). Help page of the British one: "a flat monthly custody fee of USD 20 (Retail)" ([FAQ](https://www.interactivebrokers.co.uk/support/faq/content/trade-stocks-b3-brasil-bolsa-1187290199)).
  At 1.1355 dollars a euro (European Central Bank, 30 September 2026), 53 or 211 € a year: 2.6% or 10.6% of 2,000 €, 0.5% or 2.1% of 10,000 €.
- The 10 bp of a whole place counted at each change cover that broker's 0.07% an order and about 3 bp an order of exchange fees (assumed), at the usual part of 0.44.
- Residents outside tax havens pay no Brazilian tax on the gain; 10% is withheld on dividends since January 2026 ([FAQ](https://www.interactivebrokers.co.uk/support/faq/content/taxes-applicable-trading-activity-brazil-1199507998)). **French tax is not counted:** outside a PEA each change sells a share and brings forward the tax on its whole past gain.

## What it changes
- **For money: nothing yet.** Paper first (AGENTS.md), on the owner's pairs, at the bid and ask read just before the orders, with the two habits side by side.
- **For the lab:** a gap between two classes of one company, far from its habit, paid whoever never sells short, in a market where only 2003-2007 had been looked at, on 27 years between 1995 and 2026. Best evidence so far for a rule that compares shares. The number of chances is what is missing: since 2020, 38 calls on the 56 pairs, 6 a year. More pairs and more markets come first.
- **Forecasts:** F652 the first look PAYS, 0.17 → no. F653 the final word is PAYS, 0.29 → yes. F654 cut places have the higher t at the first look, 0.65 → no (1.89 against 2.08). F655 the habit that learns nets more than the fixed one at the first look, 0.40 → no (+1.80 against +2.95).

## What could invalidate it
- **The quotes of the close.** One price for a few shares, at the one moment of the day when the auction has just ended. Nobody checked how much could be bought there, nor that an order sent before the auction gets it.
- **Point 2:** without the thin lines there is no proof. How much money fits in them is not measured (assumed: a few thousand euros a call).
- **An offer for one class only** lifts the habit, and nothing brings the price back to it: rare, large, on the wrong side (the protocol's third fear). None of the six worst calls is known here as one; the others were not looked at one by one.
- **The common share is chosen from the past, but the holder is assumed to own it,** company by company, already. Whoever does not own Brazilian shares would first have to buy them: that is another bet.
- **Dividends:** the 10% extra of the preference share is left out, about 0.1 bp a day against the rule when it holds the votes.
- **Ends without quotes** (16) are closed at the last price less 5%; the real end may have paid more or less.

Sources: `results/last.txt` (final read), `results/run.txt` (first look), `results/after.txt` and `results/fills.txt` (after the read, deciding nothing), `results/worlds.txt`. Prices: B3's public yearly files, kept privately; only statistics are published. Papers: Richard Saito 2003, Marcelo Perlin 2007 ([protocol](PREREG.md), section 0).
