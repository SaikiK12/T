# R581 `twin_shares_v1`: two shares of one company, always hold the one that is cheap against its own habit

**Status: frozen when `PREREG.sha256` exists.** Written 2026-12-23. Code `scripts/run_twin_shares.py`, tests `tests/test_twin_shares.py`. Method M609, register row TWIN1, dossier [twin_prices.md](../../docs/methods/twin_prices.md).
The owner's message of 2026-12-23: strategies that move with the market, and price gaps.

## 0. What is already known
- **Here: nothing.** `seen_rounds.py --pages` (2026-12-23) on dual-class, share class, twin shares, preference share, Vorzugs, voting premium, holding discount, same company, dual-listed, Royal Dutch, Heineken, LVMH, Trade Republic, Lang & Schwarz: no page. Near: `experiments/pairs_v1/PREREG.md`, pairs of
  different coins.
- **In the field.** Abe de Jong, Leonard Rosenthal, Mathijs van Dijk, 2009, twelve companies listed twice, 1980-2002: long the cheap one, short the dear one, 0.718% a month of abnormal gain after costs, 0.382% with one more day of delay. John Paul Broussard, Mika Vaihekoski, draft of 2010, Finland
  1988-2004: 4.465% a month filled the same day, 1.171% a day later, costs not counted. Carl Westerberg, Fabian Zetterberg, thesis of 2024, 24 Swedish pairs 2003-2023, before costs: the six pairs one can sell short made 9.46% in 21 years in all; the others, thousands of percent, which I take for
  stale prices. Paul Schultz, Sophie Shive, 2010 (abstract only): "one-sided trades correct most of them". **None of the texts read shows that someone who never sells short gains.**
- **Learning years: looked at freely, about seventy variants.** The rule below, net: **+0.97 bp a day (error 0.65, t 1.5)** on 1,085 days, 2015-09-24 to 2019-12-31; by year -3.88, +2.90, -0.18, +1.13, +1.33; before costs +1.40 (0.66). Without 2016 +0.37 (0.65); without Sixt +0.62 (0.64).
  The 13 pairs of the European Economic Area +0.36 (0.50). Of the 25 ordinary pairs (section 4) seven exist before 2020, too few for five places; with one place -0.07 (0.32). With the spreads of the hours when the home market is closed: +0.63 (0.60).
- **Seen of the years to be read:** dates and counts of quotes; the half spreads of 2026-12-23; yearly gains before costs of the Swedish thesis to 2023; from the readers, that BMW's two classes became one in 2026 (not in the list) and that Vend's and Oriola's did in 2025. From memory: Volkswagen's ordinary
  share ran far above the other in March 2021. No price after 2019 has been opened.

## 1. Question, mechanism, worth
- **Question.** Someone holds companies that have two listed shares. Do they gain, after costs, by always sitting in the shares that are furthest under their usual price against their twin, and moving when others are further?
- **Who pays (assumed):** those who must hold the class of the index, the liquid one, or the one with votes, and buy it whatever its price against the twin; and those who sell one line in a hurry. Who brings the gap back: mostly holders who switch, says the abstract of Schultz and Shive.
- **What keeps it open:** no date closes the gap; selling the dear class short costs a loan and can lose for years (Volkswagen, 2008); the thin class takes a few thousand euros. A holder of the shares needs no loan.
- **Size by the formula** (dossier): a place earns k x distance / 2 a day, k the speed of return. Learning years: distance held 449 bp, k = 0.93% a day: 2.1 bp a day before costs by the formula, 1.40 measured, 0.43 of costs.
- **Worth.** 1 bp a trading day is 0.20 € a day on 2,000 €, about 50 € a year, beside 0.24 € a day at the bill; the deciding book needs 10,000 €, and what 2,000 € can do is read beside it (section 6). Before tax: in an ordinary account each move makes the gain of the line sold taxable that year (31.4% in 2026),
  in a share plan (PEA) none does. **It comes on top of what the shares themselves do, good or bad:** it is a gain for a holder of shares, not a reason to hold two companies instead of a world fund.
- **Why now, against what** (P x € a day on 2,000 € / hours left, assumed): this one 0.21 x 0.20 / 2; French capital increases, rights sold too cheap (RIGHTS1) 0.20 x 0.20 / 4; losers sold for tax (TAX1) 0.10 x 0.15 / 2; two gold tokens 0.15 x 0.10 / 3. The data are here.

## 2. Data
- **Quotes.** Lang & Schwarz TradeCenter (ls-tc.de), the German market maker's own site: one value a day and line, the middle of its bid and ask (checked on three wide lines). **The value of a day is the last of the dealer's day, about 23:00 in Frankfurt, when the home markets are closed:** on the evening of 2015-07-16 Alphabet
  published after New York's close; New York shows +4.4% that day and +16.0% the next, the site +14.0% and +6.0% (eight evenings of results out of nine show the same, 2015 to 2019). Seen on Alphabet; that the European lines keep the same hour is inferred. Its terms allow a private copy: **the quotes stay in the ignored folder `data/twin_shares/`, only statistics are committed.** Weekends dropped,
  cut at 2026-09-30 when written.
- **Do these quotes carry the real gap?** Checked before 2020 against New York's closing prices (`newyork`): the gaps of Alphabet and News Corp agree at 0.96 and 0.90, the same day, neither early nor late; the difference is a noise of one day that does not last, 10 to 18 bp to 2017, 27 to 64 bp in 2018 and 2019. For the
  thin European lines nothing free exists to compare with.
- **56 pairs, 112 lines** (`PAIRS` in the code): Germany 7, the Netherlands 1, Spain 1, Denmark 2, Finland 3, Norway 2, Sweden 17, Switzerland 4, America 18, Brazil 1. Listed today with both classes: companies that merged their classes (BMW in June 2026, inside
  the years read) or left are missing. A merger pays the cheap class, an offer often pays the votes more: which way the list leans is not known.
- **How many can be chosen:** 26 at the start of 2020, 34 in 2021, 36 in 2022, 41 in 2024, 50 in 2026; 71,645 pair-days, 1,721 days, 27 quarters.
- **Costs.** 2 orders of 1 € on 2,000 € = 10 bp (assumed: Trade Republic's price as many sites give it; its own page did not open), plus half the spread of the class sold and half that of the class bought, line by line, as read on 2026-12-23 while the home market was open (`spreads.csv`: once
  for Europe, at 13:40 UTC; twice for New York, at 16:37 and 16:51, middle of the two). One line without a page gets 10 bp; one seen only while its market was closed keeps that wider spread. Spain's tax on share purchases (0.2%, from memory) is not charged: one pair, Grifols.
  A move inside a pair costs 64 bp in the middle of the 56 pairs, fee included: 42 for the 25 ordinary Nordic and Dutch ones, 119 for the 19 of New York; 20 pairs are under 40 bp. The hour matters: New York's half spreads fall from 97 to 42 bp when it opens, Europe's rise from 10 to 39 bp when it closes.

## 3. The rule
Three parts, as `adaptive_policy.md` asks.
- **What is understood:** the gap between two shares of one company comes back towards its habit.
- **What is believed, renewed each day:** gap = 10,000 x ln(price of the first class / (exchange ratio x price of the other)). Gap of the day = median of the last 5 closes. Habit = mean of three moving means of that median, over 125, 250 and 500 closes (all there is when less; 112 closes at least).
  Distance = gap less habit.
- **What it costs:** a place expects `back` x |distance| / 2 with `back` = 0.20, minus the same if it holds the dear class. Each day the move that brings the most after its own cost is made, then the next, until none brings anything.
- **Five places of 2,000 € each, 10,000 € in all**, chosen among at least ten pairs. A pair holds one place at most.
- **Time.** Decided on the evening value of day t. The order goes in the next day while the home market is open, at the spread of those hours. No price of that hour is known: the evening value of day t + 1 stands for it. The first purchases and the last sales are paid too. Trading at the hour of the
  values would cost the wide spreads of a closed market: read beside it.
- **Access.** Trade Republic's public list for France holds both classes of 55 of the 56 pairs; Roche's shares without votes are not in it. They stay in the book, and the table by pair says what they bring.
- **Gain** of a place: half of the change of the gap, in the direction held: what the class earns above half of each class of its company.
- **Every move of a gap counts, however large,** but one: a move in a day by the logarithm of 2, 3, 4, 5, 10, 20, 25, 50 or 100, give or take 300 bp, is a split of one line written before the other; it is not counted and the pair starts its history again. Three
  for two is left out of the list on purpose: Volkswagen's squeeze of 28 October 2008 moved the gap by exactly that, 4,055 bp, and back the day after.
- **A day without quotes** moves nothing: a class trades only when both are quoted, the last distance stands for ten days, then the place is worth nothing to the rule but stays until it can be sold. A pair whose quotes stop keeps its place at zero gain (only Rush, three weeks before the end).
- **Where the settings come from:** `back` is what came back in 20 days before 2020 (17%), rounded up; its neighbours 0.10, 0.12, 0.15, 0.24, 0.30, 0.40 give +0.93, +0.90, +0.93, +0.98, +0.75, +0.75: flat. The habit is an average of three lengths so that none is picked: alone +1.23 (125), +0.91 (250), +1.06 (500).
  Five places: 3 give +2.17 (0.77), 8 give +0.38 (0.26), 10 give +0.32 (0.31); fewer places sit in wider gaps, with more risk.

## 4. Measure and words
- **The number:** mean net gain, bp per trading day and place, 2020-01-01 to 2026-09-30, all 56 pairs.
- **Error:** quarters of the year as independent pieces (ratio of sums), Student's law with quarters − 1 degrees of freedom. Months would give an error a fifth too large: a wrong quote is a gain and then the same loss, and months cut many in two.
- **PAYS:** the mean is above zero at 5%, one side. Beside the word stand the number without its best pair and without its best year. **DOES NOT PAY:** a gain of 0.5 bp a day (0.10 € on 2,000 €) is excluded at 5%. **UNDECIDED:** neither.
- **A word must stand twice:** with every day, and without the moves above 1,500 bp in a day of a gap held (counted as zero). Two different words make UNDECIDED. A split the code does not see (two for one on the day of a real move) would put 728 bp on one day of the book, 0.4 bp a day over the whole read. Each such move is printed, to be checked. Learning years:
  thirteen in all pairs since 2008, none a missed split, one of them held (Sartorius, 2016-01-14, +1,886 bp, real); without it +0.80 (0.56).
- **A second number has a word only if the first PAYS,** same rule, same words: the 25 pairs of ordinary shares of companies in the European Economic Area (Nordic and Dutch), which a French share plan (PEA) takes without a doubt. The tax office bars "actions de préférence" of French law from it (BOFiP,
  BOI-RPPM-RCM-40-50-20-20, § 583); whether German "Vorzugsaktien" pass is not settled by any page I read. The fixed order keeps false alarms at 5% in all.

## 5. False alarms and power
- **Made-up worlds** (`worlds`): 40 pairs, gaps of the size of the real ones, wrong quotes of a day, the real spreads. Where nothing comes back (200 worlds), PAYS comes out 2% of the time before costs, 3.5% when shocks are common to all pairs, for 5% promised; after costs 0 and 0.5% (`results/worlds.txt`). Where half of a gap comes back
  in 250, 120, 90 or 60 days, the net is +0.05, +0.70, +1.28, +2.29 bp a day and PAYS comes out 0, 70, 100, 100% of the time (60 worlds each).
- **Real gaps are wilder.** The error of the learning years, 0.65 on 1,085 days, gives about 0.52 on the 1,700 days to be read, so PAYS needs +0.89.

| True gain, bp a day | -0.4 | 0 | +0.3 | +0.5 | +0.7 | +1.0 | +1.5 |
|---|---|---|---|---|---|---|---|
| PAYS | 1% | 5% | 14% | 24% | 37% | 59% | 88% |
| DOES NOT PAY | 52% | 24% | 10% | 5% | 2% | 0% | 0% |

- **So the likely answer is UNDECIDED.** I read all the same: these are the only years with enough pairs, nothing is left to pay but two minutes, and the same read says whether gaps come back at all (section 6), which has more power and which the next rungs need.

## 6. Read beside it, deciding nothing
- **Learning against not learning:** the same rule with the habit = mean of all the past; the difference on the same days, with its error.
- The other 31 pairs; before costs; by year and by pair; without the best pair, the two best, the best year, the best day; share of days above zero, skew.
- Filled at the close that decides, two and five days late; spreads x2 and x3, spreads of the closed hours; habit over 125 and over 500 closes; `back` 0.10 and 0.40; 3 and 10 places; how many days a place had no quote.
- **With 2,000 € in all:** one place, and three of 666 € at 30 bp a move, on all pairs and on the 25; there also the full return of the shares held, its swing and its deepest fall, beside all pairs held half and half.
- **Does the gap come back?** Share of the distance back after 1, 5, 20, 60, 120 days, one day skipped, pair by pair, without cost or choice.
- The higher dividend per euro of the class at a discount, left out of the gain: +0.04 bp a day in the learning years if every company pays 3%.

## 7. It failed because (written before)
1. The quotes of thin lines are not prices: the gap "came back" when a sleeping quote woke up. The reads two and five days late speak to that: what is left there is not a quote that slept a day or two.
2. A gap moved for a reason that lasts (an offer, a merger of classes, an index that changes its rule) and the rule sat on the wrong side.
3. The new pairs are Nordic, calm and well arbitraged; the gain of the learning years was a few wild German pairs.
4. The spreads of one quiet day of 2026 are not those of March 2020.
5. +0.97 was found after seventy looks and hangs on a few pairs: halved, it is not seen.

## 8. Forecasts (`registry/forecasts.csv`)
| Event | P | Why |
|---|---|---|
| F644: the first number PAYS | 0.21 | centre +0.48, spread 0.45 after halving the learning years, error 0.52: 0.28; pulled down by the family (14%) and by the second condition |
| F645: the second PAYS too | 0.05 | nothing seen on seven such pairs before 2020 |
| F646: over 20 days more than 10% of the distance comes back, middle pair of all | 0.70 | 17% before 2020, 8% on the Nordic and Dutch ones |
| F647: the moving habit beats the fixed one | 0.52 | -0.23 (error 0.45) before 2020; but the fixed one ages as the past grows longer |

## 9. What each answer changes
- **PAYS:** a card in the strategy book that says how much is left without the best pair, and the rule on paper from the day of the freeze. No stake: AGENTS.md asks for paper first.
- **DOES NOT PAY:** moving between twin shares without selling short is closed at these costs. Rungs left: selling the dear class short, orders that wait inside the spread, events with a date (mergers of classes).
- **UNDECIDED:** no stake, no second look at these years; the rule can run on paper from the day of the freeze, which costs nothing.
