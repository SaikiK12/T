# R575 `trend_age_v1`: does following a move pay less as a market gets older?

**Status: frozen when `PREREG.sha256` exists.** Written 2026-12-22. Code: `scripts/run_trend_age.py`, tests `tests/test_trend_age.py`. Method M593, register row AGE1. Two tests, one reading.

## 0. What is already known
- **Here.** R573 and Kiro's R800: following the moves of 1 to 8 weeks paid a lot on Bitcoin before 2020 and little since. Nobody here asked whether age or the calendar did it. R570 (T1 and T2): the *funding gap* of a new
  contract is not wider. R237 read 23 currencies, funds and bonds from 2001 to 2012 with 12-month trends: nothing beyond luck. R516, R571: first weeks of a listing; no test of trend by age.
- **Searched** (`seen_rounds.py --pages`, both names): `currency,trend`; `currencies,momentum`; `FX,momentum,1971`; `DEXJPUS`; `coin,age,momentum,perp`; `trend,1973`; `age,momentum,listing`. Hits read:
  `experiments/fxindex_v1`, `experiments/chartxm_v1` (intraday or chart rules on currencies), `tsmom_v1`. None before 2001, none by age. The other agents' branches are included in the search.
- **In the field.** Neely, Weller and Ulrich 2007 (St. Louis Fed 2006-046, read: abstract, table 9 discussion): simple rules on the ten large currencies earned a Sharpe of about 0.8 to 1.0 in the 1970s and 1980s and
  nothing by the early 1990s, a loss of 0.08 to 0.34 points of yearly return each year. Neely and Weller 2011 (2011-021, read: abstract, sections on emerging currencies): the gains "have migrated to
  emerging markets to a considerable degree". So the sign on currencies is half known. **What is not known: whether it is age, once the month is held fixed, and whether the same line fits coins.**
- **Seen data.** The currency files have been opened for dates and sizes of moves only (which months count), never for a trend. The coins' prices (2020 to September 2026) were read by dozens of rounds, never by age.

## 1. Question, mechanism, barrier
- **Question.** At the same moment, does the same rule earn more in a market freed 3 years ago than in one freed 30 years ago?
- **Mechanism (assumed).** A trend is news that enters the price slowly. Traders who follow it use up the slowness; they arrive over years. If so the gain falls with the market's age, whatever the year.
  Rival: the calendar (computers, cheap trading) killed it everywhere at once. Second rival: the central bank, whose purchases slow the price; it holds young currencies more often than old ones.
- **Formula.** Gain a month, in units of a usual day = (what that month gave to all) + (a constant for the currencies freed after 1990) + b x log2(1 + age in years). b below zero: each doubling of age costs the same slice. If b is the same on currencies (0 to 56 years)
  and on coins (0 to 7), one line serves for the next market. Why log: a crowd arrives fast at first, then slowly (assumed; the tables by age show the shape).
- **Worth.** It says where "arriving early" may pay. If young coins trend and old ones do not, the next test is a book on young coins only, on coins never read. If not, that hunt closes. No money follows from this round.

## 2. Data
- **Currencies:** FRED, Federal Reserve H.10 noon rates against the dollar, 20 series to 2026-09-30, sha256 in `inputs.json`. Left out: the euro (the Danish crown follows the mark, then the euro), the Hong Kong dollar
  (pegged since 1983), the bolivar.
- **Two groups.** Thirteen currencies were freed from 1970 to 1985, seven from 1993 to 2005. Without a constant for the second group, "young" would mostly mean "emerging", and the field already knows that emerging currencies
  trend more (section 0). The group constant takes out 62% of the spread of age inside months. What is left comes from New Zealand and Australia (39%), then Brazil, Mexico, Korea and Thailand (28%), and from 1980 to 2009 (83%).
- **Age of a currency:** from the day its dollar rate was let go, in `FLOAT`. Source: Ilzetzki, Reinhart and Rogoff, *Country Chronologies*, update of 2021-08-27 (sha256 of the file read: ebd931e6…), read for Britain, Canada,
  Switzerland, Japan, Norway, Sweden, Singapore, Australia, New Zealand, Sri Lanka, Thailand, Korea, Mexico, Brazil. Denmark: the mark's own float, 19 March 1973. **From snippets only:** Malaysia (June 1973),
  Taiwan (February 1979), India (1 March 1993; the chronology says managed since 1979), China (21 July 2005). South Africa: January 1979 (its central bank's statement).
- **A month counts** when, before it opens, the median daily move was above 0.10% over 250 days and over 60 (a peg is under it). So a peg after a float (Malaysia 1998-2005) drops out within three months, and the yuan
  counts from 2017 only. 8,598 months, 20 currencies.
- **Coins:** hourly candles of Binance futures held here (`klines_1h_fresh`, `klines_1h`), 601 contracts with at least 150 days, listed from 2020 to 2026; 133 of them stopped before 2026-09-25, so the dead are in, all
  or in part (not counted against the exchange's own list). Age: from the file's first hour. Left out: Bitcoin and Ether (old when the file opens), baskets, stable coins, every stock, index, metal or energy contract, files that begin on 1 January
  2020 or 2021 (the archive's first day, not the coin's), and whatever follows a hole of more than 30 days (the name may be another coin's).

## 3. The rule and the measure
- Signal z: R573's, unchanged. The moves of the last 7, 14, 28 and 56 days (5, 10, 20, 40 trading days for currencies), each over its usual size, cut at 2, averaged. Usual daily move s: last 30 days.
- Gain of a day: z x r / s, with r the next day's return after a delay (a full day for currencies, an hour for coins), the ratio cut at 10.
- **The market's own drift, m.** *Currencies:* taken out, z x (r - m) / s, because a currency that slides pays for it in interest. m is the mean of 60 to 250 daily moves, each cut at 4 usual moves, that end before the signal's
  eight weeks and start 90 days after the float (the devaluation itself is not a drift). *Coins:* left in, because whoever is short a sliding coin keeps the slide. Each is also given the other way (section 5).
- Costs, interest and funding are not counted: this measures a property of the market, not a book.
- **Test 1, currencies:** b in the formula above. **Test 2, coins:** the same without the group constant, with the log of the dollar volume of the month before held fixed (young coins trade less). Every market-month weighs the
  same. Errors grouped by month and by market at once; the largest of the three variances is used. t against the 5% one-sided limit with (smaller number of groups - 1) degrees of freedom.
- **Words.** AGE: b below zero at that limit. NOT AGE: a fall of 0.30 a month per doubling (currencies) or 0.26 (coins) is ruled out at the same limit. Else OPEN. A monthly gain has a deviation of 4.2 (currencies) and 5.3
  (coins) on random walks, so these are falls of 0.25 and 0.17 of yearly Sharpe per doubling. The first is what the field saw: 0.8 at two years, nothing at eighteen, is 0.30 per doubling. Two tests at 5%: one false AGE in
  ten if nothing is true.

## 4. Power, on made-up prices with the true dates (`power.py`, `powerc.py`, the runner's own `market` and `fit`)
| Made-up truth | Runs | AGE | OPEN | NOT AGE |
|---|---:|---:|---:|---:|
| Currencies, no effect of age | 300 | **5%** | 16% | 79% |
| Currencies, no effect, but a crash of 40 days at each late float, then a slide | 100 | 3% | 12% | 85% |
| Currencies, yearly Sharpe falls by 0.30 per doubling, to zero at 19 years | 120 | **68%** | 22% | 11% |
| Currencies, by 0.17 | 100 | 28% | 42% | 30% |
| Coins, no effect | 60 | **2%** | 0% | 98% |
| Coins, no effect, thirty days of rise then the same slide for all | 40 | 0% | 0% | 100% |
| Coins, by 0.17 | 40 | **93%** | 0% | 8% |

Moves have fat tails and a shared factor (0.4 to 0.75 for currencies, 0.65 for coins). **Blind zones:** on currencies a fall of 0.17 is missed 7 times in 10, and called NOT AGE 3 times in 10; a true fall of the field's size
is called NOT AGE once in 10. So NOT AGE on currencies means "not of the size the field saw", no more. Real moves have calm and wild years, which the made-up ones do not: the true error rates are a little worse.
Each line of the formula was broken once on a copy (39 ways); the tests caught all of them.

## 5. Read beside it, deciding nothing
Yearly Sharpe by age, by calendar, and by both; b with the drift the other way; b without the group constant or the volume; b with one constant a market as well as one a month; for currencies, b without each one and without
the six held in a band by their central bank (`HELD`).
- **If currencies say AGE but b is at or above zero without the held ones,** the page says "the central bank, not age".
- **If currencies say AGE but b is at or above zero with the drift left in,** the page says "depends on how the drift is counted", and claims nothing.
- **If coins say AGE but b is at or above zero with the drift taken out,** the page says "young coins slide, they do not trend": still a payer, of another kind.
- **If currencies say AGE without the group constant only,** the page says "emerging currencies trend more", which was known.

## 6. It failed because (written before)
1. Young currencies are held ones: intervention, not age. Hence the line above.
2. Young coins of 2025-2026 are a different kind of coin (launch prices set by insiders, long slides). Hence the second reading with the drift out.
3. The archive misses some dead contracts: their last fall, a trend to follow, is absent. This hides AGE more than it creates it.
4. A coin's first 76 days and a currency's first nine months are not seen (the signal and the drift need them). If age acts within weeks, this test is blind to it.
5. Noon rates of the 1970s were quoted, not always traded, and holes in the tape make false trends. Same month, same source for old and young: the constant takes most of it.

## 7. Forecasts (`registry/forecasts.csv`)
- **Currencies AGE: 0.30.** The field saw the fall in the first group, but with the month held fixed only Australia, New Zealand and South Africa can show it there; prior 0.45 that a fall near 0.25 exists, power 0.6, 5% by luck.
- **Coins AGE: 0.15.** R800's small coins of 2018-2019 showed little; charts and patterns pass 0 to 15% here; prior 0.15, power 0.9, 2% by luck.

## 8. What each answer changes
- **Coins AGE:** a new protocol, a book on coins aged 3 to 18 months, with costs, funding and coins never read (dead contracts, other venues).
- **Coins NOT AGE:** "arrive early" closes for trends as it closed for funding gaps (R570). The register says so.
- **Currencies AGE, coins not:** the line is slow, in decades; it says why R574's gain should keep fading, and nothing to trade.
- **OPEN:** nothing is claimed.
