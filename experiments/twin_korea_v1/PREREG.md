# R585 `twin_korea_v1`: the rule that paid in Brazil, on a market nobody here has looked at

**Status: frozen when `PREREG.sha256` exists.** Written 2026-12-23. Code `scripts/run_twin_korea.py`, which gives Korea to `scripts/run_twin_brazil.py` (R582, frozen); tests `tests/test_twin_korea.py`. Method M613, register row TWIN5, dossier [twin_prices.md](../../docs/methods/twin_prices.md).
The owner's subject: strategies that move with the market, and price gaps.

Names, as in R582: the **common** share of a company is its most traded class, here nearly always the ordinary share; the **rare** share is any other class, here nearly always a preference share (no vote, about 1% of par more dividend).

## 0. What is already known
- **The rule paid once.** [R582](../twin_brazil_v1/FINDINGS.md), Brazil, 1995-2002 and 2008 to September 2026, the exchange's own bid and ask: **+2.76 bp a day of a whole place out (error 0.76)**. By period: 1995 to 2019 +1.80 (0.95), undecided; 2020 to September 2026 +5.47 (1.03). Mostly in shares that trade little, a third of it on days when a gap jumped.
  Two findings weaken it: decided the evening before and traded at any price it made +1.92 (0.84), and nothing before 2020. On the owner's 56 pairs, years already seen, the same rule: +5.38 (1.96) since 2020.
- **Korea in the lab:** `seen_rounds.py --pages` (2026-12-23) on Korea, KOSPI, preference share, preferred stock: the pages of R581 to R583, one of trade.xyz's index contracts, Korean crypto venues, trading hours. No Korean share price was ever read here.
- **Seen of the years to be read, before this page:**
  - an article of September 2026: 114 preference shares, 79 under their ordinary share, by 41% on average ([Asia Business Daily](https://view.asiae.co.kr/en/article/2026091616445516646));
  - the mania of June 2020: Samsung Heavy's preference share went from 54,500 to 744,000 won in ten days at the limit, and was still 25 times dearer than the ordinary share in June 2023 ([Bizhankook](https://www.bizhankook.com/bk/article/25787));
  - counts without any gain (`results/count.txt`): 75 to 85 pairs can be chosen in a year. **On 28% of the days and pairs of 2021 and 47% of those of 2026 the rare share stands 800 bp or more under its habit, on 14 to 28% of those of the other years: Korean preference shares move together.**
- **In the field** (a reader, 2026-12-23): Jong-Bom Chay, Pan-Soo Moon, 2005, liquidity explains the gap beside votes ([abstract](https://www.earticle.net/Article/A238109)); Gi-Seok Nam, Chae-Chang Im, 2009, size, turnover and the share count explain it ([paper](https://koreascience.kr/article/JAKO200906755719486.page)). Nobody found who measures a trading rule after costs.
  Sujung Choi, 2024, measures how fast the gap comes back on these very years: known to exist, not opened before the read.

## 1. Question, mechanism, worth
- **Question.** Someone owns the ordinary share of Korean companies that also have a preference share. On 2020-07-01 to 2026-09-30, do they gain, after costs, by moving to the rare share when it is 800 bp or more under its habit, and back when the distance is gone?
- **Who pays (assumed):** private holders of a share without market maker who sell in a hurry, and funds that must own the class of the index. **Who brings it back:** holders who switch, and companies that buy their preference shares back.
- **What keeps it open:** a change costs about 210 bp there and back; no date closes the gap; nobody may sell short on that market from November 2023 to March 2025; and rules move it for good: listing rules of 2020 to 2022 that expelled small lines ([Bizhankook](https://www.bizhankook.com/bk/article/24939)), the company-law reforms of 2025 and 2026.
- **Size, by the formula of the dossier** (speed × distance): gaps gave back 0.43 to 0.50% of their distance a day on the two markets seen. A call at 1,800 bp makes 8 to 9 bp a day at first; about 250 bp of costs over 55 days take 4 to 5: **about +4 a day of a whole place out.**
- **Worth.** 1 bp a day is 0.20 € on 2,000 €, beside 0.24 € at the bill. Interactive Brokers opened this market on 2026-05-07 and takes 2.60 € an order at least, no monthly fee: at 2,000 € there is room for one or two places, not five. **The first use of the answer is the paper lane (TWIN4):** its 56 pairs give 6 calls a year, too few to prove anything before three years; Korea would give about fifty.
- **Why this one now.** The data and the frozen rule are here; value assumed on 2,000 €:

| Work | P | € a day if true | hours left | P × € ÷ hours |
|---|---|---|---|---|
| **This read** | 0.21 | 0.15 | 2 | 0.016 |
| TWIN4, the paper lane | 0.30 | 0.15 | 6, then two years | 0.008 |
| TAX1, losers sold for tax | 0.14 (calendar family) | 0.15 | 4 | 0.005 |

## 2. Data
- **Prices:** 한국주식데이터 ([aikstockdata.com](https://aikstockdata.com)), from the Financial Services Commission's public data: daily close and volume of 163 shares, 85 pairs of an ordinary and a preference share, 78 companies, 2020-01-02 to 2026-09-30, 1,655 days. Closes as printed, not corrected for splits. Fetched 2026-12-23, cut before being written, private copy in the ignored folder `data/twin_korea/`; only statistics are committed.
- **What is missing.**
  - 29 preference shares whose code ends in a letter are not in the source.
  - **Shares that died are not there.** A reader found 13 between 2020 and 2026 and thinks the list 50 to 70% complete: eight were expelled in July 2022 and July 2023 for having too few shares ([2022](https://www.bizhankook.com/bk/article/24939), [2023](https://dealsite.co.kr/articles/106779)), others were bought back or turned into ordinary shares, sometimes above the market. I take **20 deaths in 6.75 years among 105 shares, and that each lost all its holder had there: 1.1 bp a day**, which is taken off before the word PAYS is said.
  - Dividends: the preference share's higher one is not in the gain. Assumed up to 0.8 bp a day, against the rule.
- **Bid and ask do not exist in this source: the cost is guessed** (section 4).

## 3. The rule in full
R582's, by its own code, word for word. A **day** is any day on which one of the 163 shares trades; a share is **traded** on a day when its volume is above zero.
1. **Gap** of two classes of one company = 10,000 × ln(close of one / close of the other), on days when both are traded. Between such days it does not move.
2. **Habit.** Every known gap gives the median of the last five. Habit = mean of three means of these medians, over the last 125, 250 and 500 (all there are when fewer), today's included. **Distance** = today's median less the habit, known from the 112th gap on; on a day without a gap the last one holds, ten days at most.
3. **Swing** = root of the mean square of the moves of that median over 20 gaps, the last 230 such moves, known from 40 on; it holds ten days too.
4. **Which pairs.** The common share is the company's class with the most won traded over the last 125 days. A pair fits when one of its two classes is the common one, the other traded 26 million won a day on average over those 125 days (R582's 100,000 reais, about 17,000 €; a day without a trade counts as zero), and both were traded on 63 of them at least.
5. **Cost of a change** on a day, at that day's guessed quotes: half the spread of the class bought, half the spread of the class sold, 20 bp of tax on the class sold; plus 26 bp of a whole place, divided by the part that goes (two orders of 4,000 won, 2.60 €, on 2,000 €). Unknown when one of the two quotes is. **Usual cost** = middle of the last 125 known ones, today's left out, from 20 on.
6. **In,** on day t: at t − 1 the pair fits and the rare class stands 800 bp or more under its habit; at the quotes of day t the change costs 500 bp at most, and half of that distance is more than this cost and the usual one of the way back. The part that goes in is 300 ÷ swing (at t − 1), one at most. One call a company at a time: the pair where half the distance leaves the most.
7. **Out,** on day t: at t − 1 the rare class is back at its habit or above, and the change costs 500 bp at most at day t's quotes. After more than 60 days without a known cost, closed at the last gap less 500 bp. Still held on the last day: closed there at the usual cost.
8. **Gain** of a day: part × move of the gap in favour of the rare class. The way in is charged on day t, the way out on the last day the place was out.
9. **Days when a right goes off:** the last trading day but one of each quarter (the usual ex-dividend day), and the days a share's unit of price changed (the source's list): the first day from then on when both classes trade. If on such a unit day the gap moved by more than 1,500 bp since the last day both traded, the move is taken out and the gap goes on from where it was: one class was split, not the other.

## 4. The spread, guessed
- **The law.** Albert Kyle and Anna Obizhaeva, 2016 ([paper](https://pages.nes.ru/aobizhaeva/Kyle-Obizhaeva-ECTA-2016-Invariance-with-Supplement.pdf), equation 19 and table VI: exponent measured −0.35 on 434,920 American orders, −1/3 in theory): **spread = K × volatility × (volatility × euros traded a day)^(−1/3)**, one step of the price at least.
- **Checked where the quotes are real:** Brazil's closing bids and asks, 15,543 shares and pieces of 63 days, 13 years from 2005 to 2025: exponent 0.30 to 0.42 by year, 66 to 88% of the differences explained, usual error 40 to 55%. K was 15.3 in 2005 and 5.6 to 6.8 since 2020 (`results/spread.txt`).
- **Checked in Korea:** a study of the exchange's order books has, at the end of the 2020 sessions, 11.3 steps over the three best levels for the most traded shares, 12.7 to 13.4 for the others ([Korean Journal of Financial Studies 51(1), 2022](https://www.e-kjfs.org/journal/view.php?number=932), table 9): 1.8 and 2.2 to 2.5 steps for the first level if the levels are one step apart, less if not. With K = 6 the ordinary shares here get 2.7 steps in 2020: **a little too dear.** So K = 6.
- **Tried first, and left:** guessing it from high, low and close (Farshid Abdi, Angelo Ranaldo, 2017, as corrected for rare trades by David Ardia, Emanuele Guidotti, Tim Kroencke, 2024): on the quotes of 2023 it says zero for two shares in five (file with highs and lows not kept). From the days without a move (Kingsley Fong, Craig Holden, Charles Trzcinka, 2017): a third to two thirds of the real spread since 2020 (`results/spread.txt`).
- **In full:** for a share on a day, from the 63 rows of its file before that day (days without a trade included, 20 rows at least): volatility = root of the mean square of the moves of ln(close) from row to row, each cut at 0.30, the first day of a new unit of price left out, the first row of the file counted as a move of zero; euros = mean of close × volume, at 1,400 won a euro. Then 10,000 × 6 × the law, in bp; at least 10,000 × step ÷ close of the day. Unknown if nothing moved or traded.
  Steps, in won, for a close under 1,000 / 5,000 / 10,000 / 50,000 / 100,000 / 500,000 / above: 1, 5, 10, 50, 100, 500, 1,000 until 2023-01-24; since then, under 2,000 / 5,000 / 20,000 / 50,000 / 200,000 / 500,000 / above: 1, 5, 10, 50, 100, 500, 1,000 ([exchange](https://global.krx.co.kr/contents/GLB/06/0602/0602010201/GLB0602010201T3.jsp); the older table is from memory).
- **No quote** for a share that closes 29.5% or more away from its last close: it is at the daily limit.
- **What comes out:** middle spread 33 to 43 bp for ordinary shares, 76 to 97 for preference shares; round trip, fee and tax in, 200 to 223 bp in the middle pair, by year.

## 5. Measure and words
- **The number:** net gain in bp a day of a whole place out: sum of the gains over sum of the parts out, all calls, 2020-07-01 to 2026-09-30. Error: the 25 quarters as independent pieces (ratio of sums).
- **PAYS:** the number **less 1.1** is above zero by 2.0 errors. **DOES NOT PAY:** +1 is excluded by the same margin, the 1.1 not taken off. **UNDECIDED:** neither. **The word must stand twice:** with every day, and without the days when a right goes off; two different words make UNDECIDED. One look; the years are then spent.

## 6. False alarms and power
The years to be read, with the direction of every move of the gaps drawn at random by blocks of twenty days, one draw for all the pairs (`results/worlds.txt`): dates, costs and sizes of moves are the real ones, what follows a distance is lost. In others, a share of the distance comes back each day. The words are section 5's, the 1.1 taken off.

| What comes back of the distance each day | Net, bp a day | Its spread from world to world | Error given | PAYS | UNDECIDED | DOES NOT PAY |
|---|---:|---:|---:|---:|---:|---:|
| nothing | −0.99 | 1.84 | 1.77 | 0% | 84% | 16% |
| nothing, moved to a net gain of exactly zero | 0 | 1.84 | 1.77 | 0.3% | | |
| nothing, one draw a pair | −0.98 | 0.96 | 1.03 | 0% | 55% | 45% |
| 0.25% | +2.47 | 1.78 | 1.71 | 15% | 85% | 0% |
| 0.50% (Brazil's learning years: 0.43; the owner's pairs: 0.49) | +5.07 | 1.74 | 1.72 | 54% | 46% | 0% |
| 0.75% | +7.32 | 1.75 | 1.73 | 94% | 6% | 0% |
| 1.00% | +9.39 | 1.71 | 1.76 | 100% | 0% | 0% |

- **The mark.** At a net gain of zero the number passes 2.0 errors in 6.0% of the worlds, 4.0% with one draw a pair: close to the 5% of R582's two looks. With the 1.1 taken off first, a rule worth nothing PAYS three times in a thousand.
- **What this look cannot see.** Real errors are larger than those of such worlds when gaps drift longer (1.6 times in Brazil's learning years). At a true +5, PAYS comes one time in two at best, one in four with an error of 2.7. A rule worth nothing is mostly UNDECIDED. **So the most likely word is UNDECIDED, and section 10 says what is done then.**

## 7. Read beside it, deciding nothing
- All that R582 reads beside its own: by year; without its best year, its best company, the moves above 1,500 bp; before costs; the average rare share always held and the rule less that average; whole places; a habit that never forgets, and the paired difference; in at 600 and 1,000 bp; two and five days late; costs twice and three times; five places and one place of 2,000 €; what the rare share does by its distance.
- Orders that fill at the closing auction's price (tax and fee only). Bought with cash and sold for cash: two orders a call instead of four, the ordinary share changing hands for nothing, 13 bp of fee a way; its gain is still counted above the ordinary share. The size of the order against the day's trade.

## 8. It failed because (written before)
1. **They all move together:** two or three waves of the whole class (2021, 2026) decide the number, and 25 quarters see few waves.
2. The habit still held the mania of June 2020: a price back to normal looked cheap, and went on falling.
3. The reforms of 2025 and 2026 gave votes more worth: the gap moved for good, as in Brazil in 1997 to 1999.
4. The spread is guessed: at the real quotes the thin shares cost twice as much, or 2,000 € moved them.
5. Brazil's result was its jumps; here a daily limit of 30% and lines that trade every day leave less of them.

## 9. Forecasts (`registry/forecasts.csv`)
True gain near +5 (0.3), near +3 (0.35), near 0 (0.35); error near 2.

| Event | P | Why |
|---|---|---|
| F664: the read PAYS | 0.21 | 0.3 × 0.48 + 0.35 × 0.15 + 0.35 × 0.01 = 0.20; the family passes 14 to 25% of the time; what lifts it: the same rule, untouched, paid in Brazil and on the owner's pairs in these very years |
| F665: the number is above zero | 0.80 | |
| F666: R582's habit makes more than the one that never forgets | 0.62 | so in Brazil and on the owner's pairs since 2020; here the past is short and the two differ less |
| F667: the rule less the average rare share always held, before costs, is above zero | 0.85 | it was in Brazil at each look |

## 10. What each answer changes
- **The word is for the claim. The bar for the paper lane is lower, because paper is the proof and costs nothing:** Korea's pairs join TWIN4 if the number less 1.1 is above zero, and the rule less the average rare share, before costs, too. Its prices are then read from the same source at fixed dates.
- **PAYS:** the rule has paid on two markets out of two that it was not made on. No stake before paper proves it (AGENTS.md).
- **DOES NOT PAY:** Korea stays out, and Brazil's result is one market's: the dossier says so in its first line.
- **UNDECIDED:** the bar above decides for the lane; the dossier keeps the number and the error.
