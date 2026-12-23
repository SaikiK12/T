# R577 `market_rule_v1`: hold the stock market always, or by one of eight rules made from published ones?

**Status: frozen when `PREREG.sha256` exists.** Written 2026-12-22. Code: `scripts/run_market_rule.py`, tests `tests/test_rulebook.py` (second half). Method M602.

## 0. What is already known
- **Here.** The lab compares its books with cash, never with the payer everybody can hold: the stock market. No page measures it. `seen_rounds.py --pages`: `Faber`, `MSCI World`, `CW8`: no page; `PEA`: two scouts' notes on wrappers;
  `volatility-managed`: a scout's line "refuted out of sample", from a summary of one paper; `200-day`: rounds on coins. R237 read 23 futures of 2001-2012 with 12-month trends, long and short, null. R472, R242: calendar rules on stock indexes, null.
- **In the field.** Mebane Faber 2007: in above the mean of 10 month-ends, else in bills; half the deepest fall for the same return. Valeriy Zakamulin 2014 (abstract): a large part of that gain comes from the choice of the rule on the same years.
  Alan Moreira and Tyler Muir 2017: size by last month's variance, +4.9% a year at equal risk in America. Cederburg, O'Doherty, Wang and Yan 2020: in real time the market managed that way does no better (Sharpe -0.04). Pedro Barroso and Andrew Detzel 2021
  (summary): after costs only the market portfolio gains, and only when sentiment is high. Tobias Moskowitz, Yao Hua Ooi and Lasse Pedersen 2012: 12-month sign. Goulding, Harvey and Mazzoleni 2023: half on 12 months, half on 1. Sanford Grossman and Zhongquan
  Zhou 1993: hold less as the fall deepens. Michael Gayed and Charlie Bilello 2016: twice the market above its 200-day mean, bills below.
- **Seen data.** Dates and counts only. The history of American stocks since 1926 is known to every author above and, roughly, to me: the choice window is not blind. Europe, Japan and Asia-Pacific were opened for their dates only.

## 1. Question, mechanism, worth
- **Question 1 (the test):** is there a rule that beats holding, per unit of risk, on markets where it was not chosen?
- **Question 2 (measured beside, no verdict):** what does holding pay a day over a bill, with which fall, in each region? It is the number to put beside the carry.
- **Who pays, and why:** whoever sells shares to be rid of the risk of a year like 2008; the premium is the wage of bearing it. It is the largest payer known, open to all, and it comes with the fall. No secret, no barrier: the price is the fall itself.
- **Why a rule could beat holding:** (a) volatility moves a lot and is known a month ahead, the premium moves less; (b) news enters slowly, so falls last. **Why not:** falls of 1987 and 2020 were over within weeks, and each exit costs the rebound.
- **Worth** (assumed until measured here): 3 to 5% a year over a bill is 0.8 to 1.4 bp a day, 60 to 100 € a year on 2,000 €, against 0.5 bp over cash for the carry after its cut (`docs/reviews/allocator_20261222.md`). A rule worth +0.10 of yearly Sharpe
  adds about a fifth to that, or takes as much from the fall.

## 2. Data
Kenneth French's library, daily return of the whole market (dividends in) over the one-month bill, in dollars, files and sha256 in `inputs.json`: United States from July 1926, Europe, Japan and Asia-Pacific without Japan from July 1990; read to 30
September 2026. The first 12 months of each are only used to start the rules; after that a rule remembers every earlier day of its market (the United States of 2000 remember 1926 to 1999).

## 3. Rules
Decided at a close, held from the next day. The rest is in bills; what is held above one is borrowed at the bill plus 1% a year. 0.10% per unit changed.

| Rule | Share held in the market |
|---|---|
| `vol` | usual volatility so far / volatility of the last 21 days, at most 1 (usual: median of month-ends), each month |
| `variance` | mean variance so far / variance of the last 21 days, at most 1.5, each month |
| `faber` | 1 when the index is above the mean of its last 10 month-ends, else 0 |
| `momentum` | 1 when the last 12 months beat the bill, else 0 |
| `two_speeds` | half on the last 12 months, half on the last month |
| `cushion` | 1 - fall from the top / 50%, each month |
| `faber_vol` | `faber` times `vol` |
| `average200` | 1 when the index is above the mean of its last 200 closes, looked at every day |

Where ours depart from the papers: no short position (Moskowitz, Ooi, Pedersen and Goulding, Harvey, Mazzoleni sell); the caps of 1 and 1.5, the 50% and `faber_vol` are mine; Grossman and Zhou follow the fall of one's own wealth, ours the fall of the market;
Gayed and Bilello hold twice the market, ours once (twice is read beside).

## 4. Measure and words
- **Gain:** yearly Sharpe under the rule minus Sharpe of holding, averaged over the markets of the window. Error: 2,000 redraws of the months in blocks of 12 on average, the same months in all markets; half the width of the middle 68%, read with Student's law (34 degrees of freedom).
- **One pick,** on the United States from July 1927 to December 1999: the largest gain. When no rule gained there, nothing is read: **NO RULE.**
- **One read:** the mean of four gains: United States from January 2000, Europe, Japan and Asia-Pacific from July 1991.
- **HOLDING STAYS:** a gain of 0.05 or more is ruled out at 5%. **RULE WINS:** else, and the gain is above zero at 5% (one side). **OPEN:** neither. The words speak of the picked rule only.

## 5. Power
Made-up markets, 200 of each kind, same dates, same code: four markets with a shared part, moving volatility, fat tails, 6% a year over the bill.

| Kind | Mean gain of the rule picked | RULE WINS | OPEN | HOLDING STAYS | NO RULE |
|---|---|---|---|---|---|
| nothing beats holding (the premium moves with the variance) | -0.03 | 2 | 36 | 47 | 115 |
| steady premium: holding less in wild times is worth a little | +0.04 | 37 | 136 | 15 | 12 |
| falls and rises last (a slow part of 15% a year, half-life 8 months) | +0.16 | 111 | 88 | 0 | 1 |

The error of the mean gain is 0.06 to 0.09 there: a gain is seen 4 times in 5 from 0.16 to 0.23 up. A false win comes once in a hundred. **Below 0.15 the honest word will most often be OPEN,** and 26 years do not decide it.

## 6. Read beside it, deciding nothing
- All rules in all markets; no charge; 0.30% a change; the four gains one by one. **If the mean of the three other gains is zero or less, the page says "in the United States only".**
- The gain by period (1991-1999 for the three others, 2000-2012, 2013-2026, and the four from 2000: the years that share no month with the choice), and the smallest gain when one calendar year is left out.
- For holding and each rule, in each region, from the start, from July 1991, from 2000 and from 2013: growth a year, volatility, deepest fall, days and months up, skew, best and worst month, and **bp per calendar day over the bill with its error** (the unit of the yield table; before fund fee and tax).
- Twice the market, held always, above 10 month-ends, and above the 200-day mean: the form sold to French retail investors (daily leveraged funds). Its growth and fall, no verdict.

## 7. It failed because (written before)
1. Eight rules, one history: the best of 1927-1999 rests on 1929-1932. Hence the read elsewhere.
2. Twenty-six years hold three long falls (2000-2002, 2008, Japan's); one more or less changes the sign. Hence OPEN is the likely word.
3. Four markets fall together: they are not four proofs. The redraw keeps the months together.
4. Europe and Japan in dollars mix the currency in: a euro holder sees another path.
5. The data end in September 2026 and say nothing on whether prices are high today; the premium over the next ten years may be lower than any past mean.
6. Europe, Japan and Asia-Pacific in 1991-1999 moved with the American market on which the rule was chosen: those years are not wholly fresh.

## 8. Forecasts (`registry/forecasts.csv`)
- RULE WINS: 0.15 (base rate of timing rules here: 6 to 14%; above it because long falls did follow the choice window).
- The pick is `average200` or `faber_vol`: 0.65.
- Holding since July 1991, simple mean of the four markets, pays between 1.0 and 2.5 bp a calendar day over the bill: 0.85.

## 9. What each answer changes
- **RULE WINS:** the rule is the way to hold the market, in the rulebook, with its yield beside holding.
- **HOLDING STAYS:** the rulebook says "hold, and choose the size by the fall you can bear", and that the picked rule was worth less than 0.05.
- **OPEN:** the rulebook says "not decided", with the largest gain that may still hide. Holding is then the default, not a finding.
- Whatever the word, the yield table gets a line for the stock market, and the carry is judged beside it. **No order, no stake: buying a fund is the owner's act,** and a 5-year plan is not a trade of this lab.
