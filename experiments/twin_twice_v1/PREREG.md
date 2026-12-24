# R586 `twin_twice_v1`: a rare share bought with cash when it is cheap twice, on Brazilian shares nobody here has looked at

**Status: frozen when `PREREG.sha256` exists.** Written 2026-12-24, before any gain of these shares was computed; a critic and a second program, written from these words alone, come before the freeze (section 11).
Code `scripts/run_twin_twice.py`, which uses the market of `scripts/run_twin_brazil.py` (R582, frozen); tests `tests/test_twin_twice.py`. Method M614, register row TWIN8, dossier [twin_prices.md](../../docs/methods/twin_prices.md).
The owner's subject: strategies that move with the market, and price gaps.

Names: a company with several listed classes has an **ordinary** share, the most traded one, and **rare** shares, the others. A **place** is a fifth of the money.

## 0. What is already known
- **The rule paid in Brazil, but little; Korea is undecided.** A rare share 800 bp or more under its habit, given back at the habit: Brazil +2.76 bp a day of a whole place out (error 0.76) on 1995-2002 and 2008-2026 ([R582](../twin_brazil_v1/FINDINGS.md)); Korea +2.70 (2.36) ([R585](../twin_korea_v1/FINDINGS.md)). A habit of 125, 250 and 500 closes beat all the past on 2020-2026 ([R583](../twin_memory_v1/FINDINGS.md)).
  On all the money of five places cut by the size of their moves, Brazil gives **+0.80 bp a day (0.35), 2.0% a year**: the places stand empty or half empty most of the time, and each call pays four orders.
- **What I looked at to get more out of it, all on years already read** (Brazil 1995-2026, Korea 2020-2026, the owner's pairs 2010-2026): about 190 versions in eight scratch programs, on 2026-12-24. Four changes were kept: whole places instead of cut ones; money that comes from cash, so two orders a call and not four; a place held until the distance is gone; and **only rare shares that also stand under the ordinary one, "cheap twice".**
  The version written down before the first look (cut places, moves to wider gaps, the three markets together, 2020-2026) made +4.99 (1.52); that figure is in no file of the repo. The rule below, by its own code (`results/learn.txt`):

| Brazil, lines already read, bp a day of all the money (error) | |
|---|---:|
| **the rule: whole places, cheap twice, held to the end** | **+5.98 (0.98)** |
| 1995-2002, 2003-2007, 2008-2019, 2020-2026 | +5.11 (1.71), +5.79 (1.77), +4.72 (1.18), +9.35 (3.31) |
| without the moves of a gap above 1,500 bp in a day | +4.38 (0.90) |
| every rare share 800 bp under its habit | +5.24 (1.19) |
| only those that stand above the ordinary one | −0.23 (0.88) |
| the average rare share, before costs | +1.08 (0.49) |
| the rule with the ordinary share at its last trade, as the versions were measured while choosing | +6.21 (0.99) |

  These numbers choose the rule; they prove nothing. "Cheap twice" was found by looking (a regression first, then the grid), so part of the step from 5.24 to 5.98 is luck.
  Two faults were found while writing this page, and the measure corrected before any look at the new shares. The last line shows the first: in a share worth 0.03 real one step of the price is 29%, and the last trade of the ordinary share can sit at its ask the day a place is opened and at its bid the day it is sold. Nobody gains that. The yardstick is now the middle of its quotes (section 3, point 7). The second: when the ordinary share stopped trading, what the rare one did alone afterwards was not counted (one place on the lines read, VALE3 in 1998: −5,866 bp).
- **Why it can be true.** Two things pull a gap: its habit (0.35% of the distance a day, t 6.3, all markets read) and the price of the ordinary share (0.06%, t 4.3; by side of the habit, 0.12% for a rare share 400 bp or more under it, t 4.0, and 0.17% for one 400 bp or more above it, t 6.7: the second price pulls on both sides, not more on ours; `results/gap_law.txt`). The two shares are paid nearly the same dividend. A rare share under both is pulled the same way twice; a rare share far above the ordinary one carries a premium, which the second price wears away while the habit pulls the other way.
- **In the field.** Ingolf Dittmann, 1998 ([paper](https://www.econstor.eu/bitstream/10419/77326/2/1998-40.pdf), read; published 2001): ten German companies with voting and non-voting shares; the gap has a long memory (d 0.5 to 0.8: it comes back, but around no fixed level); always holding the cheaper class of two companies, on years kept aside, beat the better class held by 43% in 6.4 years and 45% in 4.4 years, with 1% a change (14 and 15 changes; the narrower of two rules).
  Jörg Breitung, Christian Wulff, 2001 ([abstract](https://ideas.repec.org/a/bla/germec/v2y2001i4p419-434.html)): little evidence that a wide gap comes back faster in proportion than a narrow one. Nobody found who splits the gaps by the side of the ordinary share.
- **In the lab:** `seen_rounds.py --pages` (2026-12-24) on voting premium, dual class, parity, tag along, Novo Mercado, unification, 1986, COTAHIST: only the pages of R581 to R585.
- **Seen of the shares to be read, before this page:** dates, numbers of lines, quotes, costs, sizes of moves without their sign, sizes and dates of the largest moves, numbers of calls, how long places stay out and how many end back at the habit, shut, without quotes or still held (`results/count.txt`). No gain and no sign.
  A scratch run of R582's learning (2026-12-23, in no file) had tried a lower limit of 30,000 reais on 2003-2007: only errors were printed.

## 1. Question, mechanism, worth
- **Question.** On shares never looked at, do five whole places that buy with cash the rare shares cheap twice, and sell them at the habit, gain more than the ordinary shares of the same companies, after the two orders at the exchange's own closing quotes?
- **Who pays (assumed):** holders of a share without market maker who sell in a hurry, on days when nobody is there. **Who brings it back:** the same company's holders who switch, and buyers who look at the dividend.
- **What keeps others out:** the size. The rare share trades 15,000 to 100,000 reais a day here (2,500 to 17,000 €): nothing for a fund, room for places of 400 €.
- **Size, from measured inputs.** Rare shares gave back 0.30 to 0.64% of their distance a day on every window read. Put at 0.5% in the real dates, costs and sizes of moves of these very shares, the rule makes **+3.87 bp a day of all the money**; at 0.25%, +1.99 (section 6).
- **Worth.** 1 bp a day is 0.20 € on 2,000 €, added to what the ordinary shares do; it is not a gain over cash. Brazil at Interactive Brokers costs 0.10% an order in all, no minimum ([prices](https://www.interactivebrokers.ie/en/pricing/commissions-stocks.php)), and 5 or 20 dollars a month to keep shares there, its pages disagree ([other fees](https://www.interactivebrokers.ie/en/pricing/other-fees.php), [Brazil](https://www.interactivebrokers.ie/en/accounts/fees/B3Brazilstkfee.php)): 1.05 or 4.2 bp a day of 2,000 €. **It is not in the numbers below;** at 20 dollars it takes most of what a small account could gain.
- **What a small account can reach.** The broker's public list (read 2026-12-24) has 14 of the 24 thin rare shares that could be chosen in 2026. On the lines already read, with only the rare shares of that list, the rule makes +3.01 (1.65) since 2020 instead of +9.35, and +2.28 (0.83) on 2008-2019 instead of +4.72 (a list of today holds living shares only; `results/access.txt`). So this read is about the law, for every market; the money in Brazil is a third to a half of its number (measured on the lines read, assumed for the thin ones).
- **Why this one now** (P: my own, near the family's record; € a year on 2,000 €, assumed):

| Work | P | € a year if true | hours | P × € ÷ hours |
|---|---|---|---|---|
| **This read** | 0.46 | 60 (−60 to 150: +2.9 bp a day less 53 or 211 € of keeping) | 6 | 5 |
| TWIN4, the paper lane with R582's small places | 0.30 | 40 | 6, then three years | 2 |
| Scrip dividends with a discount in France (Isabel Feito-Ruiz, Luc Renneboog, Cara Vansteenkiste, 2020) | 0.15 | 60 | 7 | 1.3 |
| Rights issues, the last days of trading of the right | 0.07 | 100 | 8, no data | 0.9 |

  The lane needs its rule fixed first, and this read fixes it.

## 2. Data
- **Prices:** the Brazilian exchange's yearly files, 1986 to 1993 fetched on 2026-12-24, one every seven to fifteen minutes (the site refused that of 1988 at each try), 1994 to 2026 held since R582: last trade, best bid and best ask at the close, value traded, number of the current dividend right. Private copy in the ignored folder `data/b3_twins/`; only statistics are committed. Companies that died are there.
- **From a line of the file:** record 01, market 010 (cash), code of exactly five characters (inner spaces count, outer ones do not) ending in a digit from 3 to 8; prices are divided by the number of shares they are quoted for. The first word of the class field (a star read as a space) must be ON for 3, PN for 4, PNA for 5, PNB for 6, PNC for 7, PND for 8. A company is the first four characters. PETR is left out once the codes are linked (Petrobras, in R581's list); in set A its older code, PET, is kept.
- **Two sets, never read:**
  - **A, 1990-01-02 to 1993-12-31:** every line of two classes whose rare share trades at least 0.8 ten-thousandths of the market. Prices rose by 1 or 2% a day and the money of the country changed four times in those years, so in this set the **value** a share trades on a day is always its part, in ten-thousandths, of what all the kept shares trade that day (companies with one class included).
    0.8 is 15,000 reais of 1995. The file of 1989 only teaches the habits. Nothing starts earlier because the closing quotes are not there: in 1987 the rare shares have them on 4% of their days, and no place could be opened. Codes are those of the day, not linked.
  - **B, 1995-01-03 to 2026-09-30:** the line-days on which the rare share trades from 15,000 reais a day to just under 100,000, below what R582 and all that followed asked for. The files of 1994 only teach. Codes of before 16 March 1998 are linked to today's by R582's `old_codes.csv`.
- **Shut line-days.** A line read while it traded more than 100,000 reais may trade less later, with a place still in it. So a line of set B is shut from the day a place already looked at was opened to the eve of the day it was sold: the lists of trades of R582 and R583, every version printed by `learn`, and, wider than all scratch versions, every call of 600 bp or more on a line then read, in a place of its own (`results/learn_seen.csv`). On a shut day nothing is bought, and a place already there is sold.
  R583's learning also printed totals for other memories, 60 closes to all the past; their days are not shut: they pointed to a rule that was then dropped.
- **What is missing:** dividends (a preference share under the ordinary one yields more, so this counts against the rule, 0.5 to 1 bp a day assumed); how many shares stand behind the closing quotes.

## 3. The rule in full
Each set is played alone, with its own five places, empty on its first day. Where these words and the code differ, the code holds. A **day** is any day on which a kept share has a line in the files.
1. **Worth** of a share on a day it has a line: its last trade; raised to the bid if it is under it (when there is a bid), then lowered to the ask if it is above it (when there is an ask, not under the bid). A share has **quotes** when there is a bid and an ask not under it. **Cost to buy** = 10 bp + 10,000 × ln(ask ÷ worth); **to sell** = 10 bp + 10,000 × ln(worth ÷ bid).
2. **Gap** of two classes of one company = 10,000 × ln(worth of one ÷ worth of the other), on days both have a line; between such days the last one holds.
3. **Habit.** Every known gap gives the median of the last five. Habit = mean of three means of these medians, over the last 125, 250 and 500 (all there are when fewer), today's included. **Distance** = today's median less the habit, known from the 112th gap on; on a day without a gap the last one holds, ten days at most.
4. **Which share, which line.** Over the last 125 days, today included (a day without a line counts as zero, the sum is always divided by 125), the ordinary share is the company's class that traded the most value (a tie: the lower digit). A line may be chosen when one of its two classes is the ordinary one, the other's value is in the limits of its set, and each of the two traded (a value above zero) on 63 of those days at least, not always the same ones.
5. **In,** at the close of day t, never on the last day: at the close of t − 1 the line may be chosen, the rare share's distance is −800 bp or less, and the last known gap, however old, has it **under the ordinary share** (at the same price is not under); on day t the line is not shut, both shares have a line in the file, the rare share has quotes, buying costs 500 bp at most, and half of the distance of t − 1 is more than that cost plus its usual cost to sell. **Usual cost,** on the last day it had quotes: the middle of the 125 known ones before that day (all there are when fewer, 20 at least).
   The calls are taken from the one that leaves the most (half the distance less both costs) to the one that leaves the least (a tie: the order of the codes), while a place is free; one place a company at a time. It is a whole place, bought at the ask.
6. **Out,** at the close of day t: at the close of t − 1 the distance, seen from the share held, is zero or more, and on day t both shares have a line and selling costs 500 bp at most. The share held stays the same even if it becomes the ordinary one. On the 61st day in a row without quotes: sold at the last worth less 500 bp. On a shut day, and on the 61st day in a row on which the two shares do not both have a line (one of them is gone): sold at that day's bid, or at the usual cost without quotes, 500 bp if none is known. On the last day no order is sent: what is still held is closed at the usual cost, 500 bp if none is known.
   When two of these fall on one day: shut, then without quotes, then without a common line, then back. Places are emptied before calls are taken, so a company sold on a day can be bought again that day.
7. **Gain** of a day: the sum over the places held since the day before of the move, in favour of the share held, of 10,000 × ln(worth of the share held ÷ yardstick), on days both have a line (between such days the last value holds). Under one ending only, the 61st day without a common line, what the share held did since the last common day is added that day: the yardstick stays where it was. **Yardstick** = the other share of the line: the middle of its closing quotes, √(bid × ask), when it has quotes and the ask is at most 1.5 times the bid; its worth otherwise.
   The signals (points 2 to 6) keep the worths of both. The cost to buy is charged on the day it is bought, the cost to sell on the day it is sold.

## 4. Measure and words
- **The number:** bp a day of all the money = sum of the gains of both sets ÷ (5 × all their days, a place out or not). Error: the quarters of the year as independent pieces (ratio of sums, n ÷ (n − 1)).
- **PAYS:** the number is above zero by 1.75 errors. **DOES NOT PAY:** +2 is excluded by the same margin (0.40 € a day on 2,000 €). **UNDECIDED:** neither. **The word must stand twice:** with every day, and without the gains of the first day on which both classes have a line after the number of the dividend right of either has changed from its line before; two different words make UNDECIDED. **PAYS also needs set B alone, with every day, one error above zero,** so that the old moneys cannot carry it. One look; the shares are then spent.
- **What a PAYS would say:** the rule beats the ordinary shares of the same companies, at closing quotes, in the sizes of set B, which a small account can trade where its broker lists the share (a place of 400 € is 2,400 reais). Not that it beats cash: the market's own move stays with whoever holds shares.

## 5. Counts, no gain (`results/count.txt`)
| | A, 1990-1993 | B, 1995-2026 |
|---|---:|---:|
| line-days that may be chosen | 19,631 | 106,666, of them 8,338 shut (7.8%) |
| places opened, companies | 53, 21 | 262, 110 |
| places out, of five | 3.12 | 3.08 |
| ends: distance gone / shut / without quotes / without a common line / still held | 46 / 0 / 2 / 0 / 5 | 203 / 48 / 5 / 4 / 2 |
| ordinary share on the days of purchase and sale: a middle of its quotes, half of its spread | 54%, 250 bp | 97%, 110 bp |
| moves of a gap above 1,500 bp in a day, above 6,000 bp | 583, 7 | 1,471, 31 |

- **48 places of set B are sold on a shut day,** before the distance is gone: they pay two orders for a part of the way, which counts against the rule. They are not printed apart: leaving them out would choose on their path.
- **Errors in the file.** The largest move a place sits through is one day long: RAPT3 against RAPT4, 15,897 bp on 2013-02-14 and back the next day. The signals use medians of five gaps, and the two moves cancel in the gain. A move of 40,221 bp (TEL, September 1990) meets no place.

## 6. False alarms and power
The shares to be read, with the direction of every move of the gaps drawn at random by blocks of twenty days, one draw for all the lines (`results/worlds.txt`): dates, costs and sizes of moves are the real ones, what follows a distance is lost. In others, a share of the distance from the habit comes back each day.

| World | worlds | number (spread) | error it gives itself | PAYS | UNDECIDED | DOES NOT PAY | above zero |
|---|---:|---:|---:|---:|---:|---:|---:|
| nothing comes back | 300 | -0.91 (1.15) | 1.23 | 0% | 27% | 73% | 22% |
| nothing comes back, one draw a line | 300 | -1.01 (1.16) | 1.21 | 0% | 24% | 76% | 18% |
| 0.25% of the distance comes back a day | 100 | +1.99 (1.00) | 1.20 | 33% | 67% | 0% | 98% |
| 0.50% of the distance comes back a day | 100 | +3.87 (0.97) | 1.16 | 97% | 3% | 0% | 100% |
| 0.75% of the distance comes back a day | 100 | +5.38 (0.91) | 1.15 | 100% | 0% | 0% | 100% |

- **The mark, 1.75 errors.** Worlds where nothing comes back, moved to a net gain of exactly zero: PAYS comes out 3.3% of the time with one draw for all the lines and 3.3% with one draw a line; the first number alone passes the mark 4.0% and 4.3% of the time.

- **What it cannot see.** Real errors can be larger than those of such worlds when gaps drift longer (1.6 times in Brazil's learning years). Coarse old prices, quotes for a few shares and a bonus given to one class only are in the worlds as sizes, not as traps. In set A the ordinary share has a middle of its quotes on 54% of the days a place is opened or sold; on the others its last trade stays the yardstick, and its jumps between bid and ask can still favour the rule there.

## 7. Read beside it, deciding nothing
Each set alone; by year; without the best year, without the best company; before costs; a whole place out; the average rare share that may be chosen and the rule less that average, with every move and without those above 1,500 bp in either; the rule without those moves (what is added for a share left alone is not one of them); shares without quotes for sixty days sold 5,000 and 10,000 bp under their last worth instead of 500; the trades, their ends and the six best and worst; every rare share under its habit; only those above the ordinary one; places that move to a wider gap; places cut by the swing; three and ten places; in at 600 and 1,200 bp; two and five days late; the quotes' costs twice and three times; the ordinary share at its last trade instead of the middle of its quotes; four orders instead of two (the ordinary share sold at its bid for each purchase and bought back at its ask, 10 bp each, 500 bp instead of the half spread when its quotes give no middle); the error with the years as independent pieces; the deepest fall; the rule without shut days, which is not a test.

## 8. It failed because (written before)
1. "Cheap twice" was luck: on these shares the ones above the ordinary share do as well.
2. The quotes ate it: a thin share gives back its distance, and the bid of the way out takes half of it.
3. Places filled up with shares that never came back: a company in trouble whose ordinary share is held up by its owner.
4. In 1990-1993 prices have one or two figures and inflation ran at 1 to 2% a day: the gap is noise, the file has errors.
5. A few jumps made it: a quarter of the gain on the lines read comes from moves above 1,500 bp in a day.
6. Set B belongs to the same companies and years as the lines read: a common wave (1999, 2020 to 2022) would be in both, so it is less new than it looks. Set A alone is free of that.
7. It passed, and nobody can trade it: the closing ask was for a hundred shares.

## 9. Forecasts (`registry/forecasts.csv`)
True speed near the one measured (0.5), half of it (0.3), nothing (0.2); error a third larger than the worlds'.

| Event | P | Why |
|---|---|---|
| F672: the read PAYS | 0.46 | 0.5 × 0.75 + 0.3 × 0.28 + 0.2 × 0.02; the family passes 14 to 43% of the time; what lifts it: R582's frozen read paid on the same market, and four windows out of four are above zero on the lines read, by the same code |
| F673: the number is above zero | 0.82 | 0.5 × 0.99 + 0.3 × 0.9 + 0.2 × 0.25 |
| F674: the rule makes more than the same rule on the rare shares above the ordinary one | 0.75 | the second price is what is new here |
| F675: before costs, the rule less the average rare share is above zero | 0.86 | it was at each look on three markets |
| F676: with the ordinary share at its last trade, the number would be higher by 0.2 bp a day or more | 0.70 | the fault of section 0: +0.23 on the lines read, where spreads are narrower |

## 10. What each answer changes
- **PAYS:** the paper lane (TWIN4, R584) takes this rule as its main book on Brazil, Korea and the owner's pairs, if two numbers beside it agree: the rule less the average rare share, with every move, is above zero before costs (else the class drifted, and holding rare shares would do), and the number stays above zero with dead shares sold 5,000 bp under their last worth. "Under the ordinary share" stays in the rule only if it makes more here than every rare share under its habit. No stake before paper proves it (AGENTS.md).
- **UNDECIDED:** the lane still carries it beside R582's small places if the number and set B alone are above zero (paper costs nothing); the dossier keeps the number and its error.
- **DOES NOT PAY:** the lane keeps R582's rule; the dossier says that +5.98 does not carry to these shares. The read does not tell how much of it was choosing and how much is their higher cost.

## 11. Before the freeze
- **A critic of the design** (a model given the page, the program and the old results; 14 points). Taken: set B must stand alone for a PAYS; a place whose other share is gone leaves after sixty days; moves above 1,500 bp read apart, in the rule and in the average; dead shares sold 5,000 and 10,000 bp under their last worth; R582's first look added to the shut days; what PAYS does not say; wording.
  Refused after a check at the source: "the habit restarts at splits" (`run_twin_brazil.py:231`: this habit knows no split).
- **The same critic on this page, just before the freeze:** nothing blocks; six remarks of wording, taken. On the lines read the yardstick carries no lean: the limit on the ask at 1.05, 1.1, 1.25, 1.5, 2 or none gives +6.16, +6.06, +6.02, +5.98, +5.98, +5.98; the ordinary share at its bid +6.01, at its ask +5.94.
- **A second program,** written by another model from sections 2 to 4 alone, run on made-up prices (real dates, costs and sizes of moves, directions drawn at random): the same 177 places as mine, the same gain for each to 0.2 bp, the same number (+9.00, error 6.20: noise). It named the sentences with two readings, now settled, and found that the loss of a share left alone was not counted.
  It had read R582's program in an earlier job, so it is not blind on the shared part.
- **My own check of the measure** found the ordinary share's jump between its bid and its ask (section 0).
- **Tests:** 39, every expected number worked out by hand; 115 faults planted one at a time in a copy of the program, 115 seen by the tests.
- No gain of a share to be read has been printed by anyone.
