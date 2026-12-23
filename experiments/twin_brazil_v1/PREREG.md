# R582 `twin_brazil_v1`: the rare share of a company, bought only when it is far under its habit, at the exchange's own bid and ask

**Status: frozen when `PREREG.sha256` exists.** Written 2026-12-23. Code `scripts/run_twin_brazil.py`, tests `tests/test_twin_brazil.py`. Method M610, register row TWIN2, dossier [twin_prices.md](../../docs/methods/twin_prices.md).
The owner's message of 2026-12-23: strategies that move with the market, and price gaps. A critic read this page and the code before the freeze (3 blocking, 6 to fix, 5 minor findings); all are fixed or written below.

Names used here: the **common** share of a company is its most traded class, whether it votes or not (in Brazil it is most often the preference share); the **rare** share is any other class.

## 0. What is already known
- **Here.** R581 ([findings](../twin_shares_v1/FINDINGS.md)): among 56 companies with two shares, the gap comes back, a tenth in a month, but for a holder of the common share the gain is not proven, +0.67 bp a day (error 0.91). What seemed to pay on those same years is the rare share only when it stands 800 bp or more
  under its habit: +2.10 (1.31) since 2020, +0.40 (0.31) before. Chosen after the read, so not evidence. This test reads that rule on a market nobody here has looked at, with real bids and asks.
  `seen_rounds.py --pages` (2026-12-23) on Brazil, Bovespa, COTAHIST, voting share, preferred stock: R581's own pages and seven that name Brazil for something else.
- **In the field.** Richard Saito, 2003 ([paper](https://periodicos.fgv.br/bre/article/view/2732), tables I to VI read): 53 Brazilian companies with both shares, July 1994 to June 2002. Middle premium of the votes over the preference share: −5.0% (1994), −0.1, −3.0, −5.6 (1997), −16.9, −22.1 (1999), −17.4, −4.8, −6.7 (2002).
  Marcelo Perlin, 2007 ([paper](https://mpra.ub.uni-muenchen.de/8308/1/MPRA_paper_8308.pdf), read): pairs by distance among the 100 most traded Brazilian shares, 2000-2006, long and short, 0.1% an order: between −2% and +38% in all for entries at 1.5 to 2.0 deviations, a loss at every wider entry; he does not say which pairs.
  **None shows what someone gains who never sells short.**
- **Learning years, 2003 to 2007, looked at freely** (five looks, about fifty variants; `results/learn.txt`). The rule below: **+3.01 bp a day of a whole place out (error 2.74, t 1.10)**, 72 trades, 41 companies, 19 quarters; by year −2.9, +9.9, −0.8, +6.5, +1.0; without 2004 +1.01 (3.12); before costs +6.74 (3.04). In those years
  all the rare classes rose together: the average one, always held, made +2.24 (1.26) before costs; the rule less that average, +4.04 (2.71).
- **Seen of the years to be read:** Saito's and Perlin's figures above; the number of lines, quotes, costs and calls by year and the size, never the direction, of the moves of a gap above 1,500 bp (`results/count.txt`). And one figure of the worlds of section 5: with the direction of the real moves drawn at random by blocks of twenty
  days, the rule still makes about 0.6 bp a day before costs. A block keeps what happens inside it: so gaps, or their quotes, do come back a little within twenty days there.

## 1. Question, mechanism, worth
- **Question.** Someone owns the common share of companies that have two. Do they gain, after costs, by moving into the rare share when it is 800 bp or more under its habit, and back when the distance is gone?
- **Who pays (assumed):** holders of the rare class who sell in a hurry, and those who must own the class of the index whatever the gap. **Who brings it back:** holders who switch ("one-sided trades correct most of them", Schultz, Shive, 2010, abstract).
- **What keeps it open:** a change costs 150 to 580 bp there and back; no date closes the gap; the law can move it for good. In May 1997 Law 9457 ended the right of small voting holders to sell with the owner in a change of control; Law 10303 of October 2001 gave it back, at 80% of the owner's price; preference shares get 10%
  more dividend unless the by-laws say otherwise (Saito, p. 83-85 and 92).
- **Size, by the formula of the dossier:** a place out earns speed × distance. Learning years: the rare class 800 bp or more under its habit stood 2,011 bp under it on average and took back 173 in twenty days (`results/side.txt`), 8.7 bp a day; the rule, which asks for quotes that pay, 6.7; costs 3.7.
- **Worth.** 1 bp a day is 0.20 € on 2,000 €, beside 0.24 € at the bill. In the learning years **one place of 2,000 €** was out 29% of the time and made +1.52 bp a day (error 1.35), 0.30 €; five places, 10,000 € in all, +0.97 (1.02). Half of that after the usual shrinkage. **It comes on top of what the shares do, good or bad.**
  Nobody here would trade in São Paulo: the market is a laboratory, its answer decides whether the rule goes on paper on the owner's European pairs.
- **Why this one now.** P from the base rates, value assumed on 2,000 €, hours left:

| Work | P | € a day if true | hours | P × € ÷ hours |
|---|---|---|---|---|
| **This read** | 0.29 | 0.15 | 2 | 0.022 |
| RIGHTS1, rights of French capital increases sold too cheap | 0.07 (events) | 0.20 | 8 (no data yet) | 0.002 |
| TAX1, losers sold for tax | 0.14 (calendar) | 0.15 | 4 | 0.005 |
| Rung b, sell the dear class short | 0.14 | 0.20 | 10 (cost of loans unknown) | 0.003 |

  All small: the case for this one is that the data are here, it is what the owner asked about, and it closes or opens a lead already written down.

## 2. Data
- **B3's own yearly files** (`COTAHIST_A{year}.ZIP`, layout of 2017-04-17): for each share and day the last trade, the best bid and the best ask at the close, number of trades, value traded, issue number (it changes when a dividend or another right goes off). One file every 45 seconds, private copy in the ignored folder `data/b3_twins/`; only statistics are
  committed. **Every company listed in its year is there, dead ones included.** Petrobras is left out (it was in R581).
- **Codes.** On 16 March 1998 the exchange changed them all ("TEL 4" became "TELB4"). Old and new ones are joined by the ISIN of each share, one to one for 318 companies (`old_codes.csv`). Before that day the digits 5 to 8 also named receipts, warrants and rights: a line is kept only if the file calls it the class its digit stands for.
- **Worth of a share at the close:** its last trade, moved to the closest closing quote when it lies outside them. **Gap:** 10,000 × ln(worth of one class / worth of the other).
- **Which lines can be chosen:** the rare class traded 100,000 reais a day on average over the last 125 days, and both classes on 63 of them at least. The common share is the company's most traded class of those 125 days, known the day before the order; it stays the one left until the place comes back.
- **Years.** Read: 1995-01-03 to 2002-12-31 and 2008-01-02 to 2019-12-31, 80 quarters. 1994 only teaches the habits; the first day read is the first whose 125 days are all in the new money of July 1994. 2003 to 2007 are the learning years. 2020 to September 2026: fetched and opened only for the last look (section 4); nothing after
  2026-09-30 is written to disk.
- **How many:** 13 to 53 lines can be chosen in a year, about 119,000 line-days; on 18,800 of them the rare class is 800 bp or more under its habit, on 14,100 half of that pays the round trip. Middle round trip, fee included: 350 to 580 bp from 1995 to 2002, 461 in 2008, 150 to 250 since 2009.
- **Checked, sizes only:** 365 moves of a gap above 1,500 bp in lines that fit, on the years to be read, none the size of a change of quotation (10, 100, 1,000 for one), three within 300 bp of a tripling (ARCZ3 2009-11-17, CTAX3 2010-06-24 and 25). They count as they are, and are printed apart (section 6).

## 3. The rule: an adaptive policy in four parts
- **What is understood:** a gap far from its habit comes back.
- **What is believed, renewed each day:** gap of the day = median of the last 5 closes; habit = mean of three moving means, over 125, 250 and 500 closes; distance = gap less habit. As in R581.
- **What it costs:** two orders of 1 € on 2,000 € (10 bp of a whole place, the same euros for a part of one), the ask of the class bought, the bid of the class sold, line by line, that day's.
- **How much goes in:** the part 300 ÷ swing of the place, one at most; swing = usual size of a move of the gap in 20 closes, over the last 230. This is the part of the rule that moves with the market: half a place when the gap usually moves by 600 bp a month. It sharpened the answer on the three data sets already seen (t from 0.78 to 1.10 here;
  from 1.22 to 2.03 and from 1.60 to 2.39 on the owner's pairs before and since 2020, there with the fee cut like the place; `results/side.txt`). Learning the habit did not: the fixed one did better on the learning years.
- **In,** at the closing quotes of day t: at the close of t − 1 the rare class stood 800 bp or more under its habit, the change costs 500 bp at most, and half of the distance pays the way in and the usual way back. **Out:** the distance is gone at the close of t − 1, and the change costs 500 bp at most. Every call has its own place, one a
  company.
- **Ends that are not trades.** No two quotes for sixty days (a share that dies, is exchanged or changes its code): closed at the last worth less 500 bp; the real end may have paid more or less. Still held on the last day: closed at the last worth and the usual cost of the way back. The number and the sum of both kinds are printed.
- **Gain** of a place out: what the rare class does less what the common one does, less the costs. The 10% of extra dividend is not in it: about 0.1 bp a day, against the rule when it holds the votes.

## 4. Measure and words
- **The number:** net gain in bp a day of a whole place out: sum of the gains over sum of the parts out, all calls. Error: quarters of the year as independent pieces (ratio of sums).
- **First look:** the years of section 2. **PAYS:** the number is above zero by 2.10 errors. **DOES NOT PAY:** +1 bp a day (0.20 € on 2,000 € while the place is out) is excluded by the same margin. **UNDECIDED:** neither.
- **Last look, only after UNDECIDED:** 2020-01-02 to 2026-09-30 are fetched and added; same words at 1.85 errors. Then nothing more is read.
- **A word must stand twice:** with every day, and without the days on which the gap takes in a dividend or another right that went off one of the two classes. Two different words make UNDECIDED.
- **The word is about money, not about the cause.** To send the rule to paper three things are asked together, and the code prints yes or no: PAYS; the rule less the average rare class held all the time, both before costs, above zero; five places net above zero.

## 5. False alarms and power
The years to be read, with the direction of every move of the gaps drawn at random by blocks of twenty days (`results/worlds.txt`): dates, quotes, costs and sizes are the real ones, what follows a distance is lost. In others, a share of the distance comes back each day.

| What comes back of the distance each day | Net, bp a day | Its spread from world to world | Error given | First look: PAYS | DOES NOT PAY | PAYS at one of the two looks |
|---|---:|---:|---:|---:|---:|---:|
| nothing | −1.09 | 0.86 | 0.93 | 0% | 53% | |
| nothing, moved to a net gain of exactly zero | 0 | 0.86 | 0.93 | 2.0% | | 4.1% |
| the same, one draw a line | 0 | 0.77 | 0.83 | 1.5% | | 4.7% |
| 0.25% | +1.47 | 0.76 | 0.97 | 19% | 0% | 42% |
| 0.50% (this market's learning years: 0.43; the owner's pairs: 0.49) | +3.52 | 0.76 | 1.02 | 95% | 0% | 100% |
| 0.75% | +5.33 | 0.82 | 1.06 | 100% | 0% | 100% |

- **The marks.** Alone, 1.85 at the first look and 1.90 at the last would give the 5% promised in these worlds. The first is kept at 2.10, for the reason that follows; the last stays at 1.85, and the two together give 4.1 to 4.7%.
- **Real gaps drift longer than these.** On the learning years the error of the real book was 2.74, that of such worlds 1.74. With an error 1.6 times that of the worlds, about 1.55: a true gain of +3 PAYS at the first look a little less than one time in two, at one of the two looks seven times in ten; a true +1.5 one time in eight, then three in ten.
  **A rule worth nothing would be called DOES NOT PAY less than one time in ten at the first look, one in six in all: then the most likely word is UNDECIDED.** The last look here borrows the lines of 2013 to 2019 for 2020 to 2026: with fewer lines it would see less.
- Checked on the learning years (`results/side.txt`): with blocks of 60 or 125 days, which keep long drifts, the 97.5% mark of the worlds goes from 1.55 to 2.12, as with 20 (1.80 and 2.07); two quarters that follow go against each other (−0.34) in the real book. The error by quarter is honest there.

## 6. Read beside it, deciding nothing
- By year; without its best year, its best company, the moves above 1,500 bp in a day; before costs; the average rare class always held, and the rule less that average; number of trades, winners, skew, the six best and the six worst.
- Whole places whatever the swing; a habit that does not learn (mean of all the past); in at 600 and 1,000 bp; two and five days late; costs of the quotes twice and three times.
- **What a holder lives:** five places and one place of 2,000 €, bp a day of all the money, share of the time out, trades a year, deepest fall against the common shares.
- What the rare class does in the twenty days that follow, by its distance.

## 7. It failed because (written before)
1. **The law moved the gap.** From 1997 to 1999 the votes lost 17 points against the preference shares, and the rule bought them all the way down; the way back came in 2000 and 2001.
2. The gain of the learning years was the rise of all the votes together, +2.24 of the +6.74.
3. An offer for one class only: rare, large, on the wrong side. The two worst trades of the learning years bought the votes of Tele Centro Oeste in August 2003 and of AmBev in April 2005, after the buyer of the company had made the offer the law asks for, for the votes alone (decisions of the regulator of
   [14 July 2003](https://conteudo.cvm.gov.br/decisoes/2003/20030714_R1/20030714_D03.html) and [5 October 2004](https://conteudo.cvm.gov.br/decisoes/2004/20041005_R1/20041005_D05.html)): the offer had lifted the habit, and nothing brought the price back to it. The next two were still open on the last day.
4. The closing quotes stand for a few hundred shares; 2,000 € would have moved them.
5. +3.01 was found after five looks and has an error of 2.74: halved, it is seen one time in eight.

## 8. Forecasts (`registry/forecasts.csv`)
Three states of the world, by my judgment: a true gain near +3 (0.25), near +1.5 (0.35), nothing (0.40); the families of the lab pass 14 to 25% of the time. First look: 0.25 × 0.45 + 0.35 × 0.13 + 0.40 × 0.02 = 0.17. Both looks: 0.25 × 0.70 + 0.35 × 0.28 + 0.40 × 0.045 = 0.29.

| Event | P | Why |
|---|---|---|
| F652: the first look PAYS | 0.17 | the sum above; what lifts it: the gap comes back at the same speed in three places (this market's learning years, the owner's pairs, Britain 1955-1970) |
| F653: the final word, first or last look, is PAYS | 0.29 | more years, a lower mark |
| F654: at the first look, places cut by the swing have a higher t than whole ones | 0.65 | so on the three sets seen |
| F655: at the first look, the habit that learns nets more than the fixed one | 0.40 | it lost on the learning years, tied in R581 |

## 9. What each answer changes
- **PAYS, and the two other conditions of section 4 hold:** the rule goes on paper on the owner's 56 pairs with Lang & Schwarz's bids and asks, read once a day from the day of the freeze of that lane. No stake before paper proves it (AGENTS.md).
- **PAYS, but one of them fails:** no paper. The dossier says which one, and why.
- **DOES NOT PAY:** moving between two shares of one company without selling short is closed at real prices, near or far from the habit. Left: selling the dear class short, orders that wait inside the spread, classes about to merge.
- **UNDECIDED after the last look:** no paper, no other market. The dossier keeps the numbers.
