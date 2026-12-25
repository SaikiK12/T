# R1413: is the right that comes with a take-over sold too cheaply on the last day?

- **Registry id:** R1413. **Family:** events. **Method:** M638 (no parent; no round has touched take-overs with a right).
- **Written:** 2026-12-25, before any price of these deals and before any missing payout was looked up.
- **Lens:** who must sell, and at which hour; a small loss often, a large gain sometimes (rule 17).

## The question in plain words
A buyer of a company pays cash today and adds a **contingent value right** (CVR): so many dollars more if a drug is approved or a
sales figure reached, usually within two to seven years. The right cannot be sold or moved. Buy the share on its last day, get
the cash back within days, keep the right. Does the right pay more than the few cents it costs that day?

## What is known
- **The lab:** `seen_rounds.py --pages` finds no page on "CVR", "contingent value" or "biotech" (2026-12-25); "merger arbitrage"
  appears only in lists of ideas.
- **A manager's count** (Julian Klymochko, Accelerate, [2 November 2025](https://accelerateshares.com/research/alpharank-merger-spac-monitor-cvrs-unlocking-hidden-upside-in-ma-deals/)):
  the last-day price is "typically valued around 15 cents on the dollar"; the rights "that have reached their logical conclusion …
  have paid out on average 54 cents". The table names 70 deals; the average counts only the filled lines. Many old lines are blank.
- **A law firm's count** (Cleary Gottlieb, [May 2024](https://www.clearygottlieb.com/-/media/files/clearys-pharma-bites/clearys-pharma-bites-contingent-value-rights-in-pharma-deals.pdf), p. 6 and 16):
  of 30 concluded deals since 2008, 4 paid in full, 6 in part, 20 nothing. With 45 cents for a part (assumed) that is about 22 cents.
- **So the two counts disagree by more than the price itself.** No academic paper gives the return (two searches).

## Mechanism (status: assumed until the prices are read)
Funds that must price and be able to sell what they hold cannot keep a right that nobody can buy, so they sell the share before the last day.
Arbitrage funds that report a net value each month do not want an asset marked at zero for years. **Barrier:** no size (a few
million dollars a deal), no resale, years of waiting. **Payer:** the holder who sells on the last day. Rule read: the rights are not
transferable, or they would have to be registered as securities (Cleary, p. 19).

## Deals
`list.csv`: every line of the manager's table with a closing date from July 2013 to December 2023, 46 deals. None is added, none removed for its result.
Deals closed from January 2024 on are **not read here**: their prices are the reserve for a later page.

After the freeze, readers fill `terms.csv`, one line per deal, from the companies' own filings or releases:
- the day the deal took effect, the ticker, cash per share, shares of the buyer per share, the most the right can pay;
- each payment with its day; the last day on which the right could still pay.
- **state:** `closed` if the last day has passed, the most has been paid, or the buyer has announced that the right ended; `open` otherwise; `listed` if the
  right itself trades on an exchange (it can be sold, so the mechanism does not hold; shown apart, not in the word); `excluded` only if the share did not
  trade in the United States, or the price paid beside the right cannot be computed from cash and one listed share. The reason is written.
- A right whose last day has passed, with no payment found after a search of the buyer's later filings, has paid **zero**; same if the buyer went
  bankrupt. `evidence` is `record` when a filing, release or report says what was paid or that the goal was missed, `none` when the zero rests on silence.
- **Payment:** what holders were sent per right, before their own tax, on the day it was paid; a payment announced and not yet sent counts on its due day; a
  settlement of a lawsuit counts when paid to holders; a payment in shares counts at the value the payer states.
- **Cash and shares:** what one listed unit (share or ADS) bought on the last day receives if its holder makes no choice, dividends paid at the closing included.
- **Order:** `terms.csv` is committed before any price file is downloaded. After that only a ticker may be corrected, once, when `check` shows no row; the change
  is committed before the read. `check` prints the name found, never a price.
- Where the table and the filing differ, the filing wins and the line says so.

## Rule and measure
- **Buy** at the last close before the deal took effect. Source: the PRICE field of the SEC's fails-to-deliver files ("closing price on
  previous day"), the last row dated the effective day or earlier, at most 3 settlement days old; the buyer's price comes from a row of the same day. A deal without such a
  row is left out and named.
- **Gain of a deal** = (payments, each brought back at 4 % a year − (price − cash − value of the buyer's shares)) ÷ price − 0.25 % of costs
  (one dollar on a thousand, half a spread, a change of currency; assumed), 0.35 % when the buyer's shares must be sold. The same stake goes into every deal, made smaller in
  proportion when the right can pay more than 25 % of the price: a right worth up to 100 % gets a quarter of a stake. The gain is counted per whole stake.
- **A right still open** is taken at what it cost, or at what it has paid if that is more: it says nothing yet. Early payments are counted and coming
  failures are not, so this leans a little towards the rule. The same mean with open rights at what they have paid (often zero) leans against it; both are shown.

## The word, one read
- **PAYS:** mean gain over all deals (open rights at cost) with t ≥ 1.2, still above zero without the best deal, and above zero too when open rights count
  only for what they have paid.
- **NOTHING:** mean gain at or below zero (open rights at cost). **UNDECIDED:** the rest.
- Shown, not deciding: cents per dollar (price and paid), closed rights alone, prices one day old at most, with the listed rights, zeros without a record, by year, without the best and the best three.

**Power** ([table](results/power.txt), made-up rights, 44 deals): if the right costs 15 cents, PAYS comes 14 % of the time when it pays 20 cents, 59 % at 29
and 91 % at 37. False alarms when the price is fair: 2 to 5 %; the bar of 1.2 was chosen for that on made-up rights, whose rare large gains keep t low. Blind zone: a right that pays 20 for 15 cannot be told from a fair one here.

## Forecast
Family pass share 7 %. What lifts it: a forced seller, a manager's published count, and a price that half the sample can test. What lowers it: the
blank lines are probably zeros. **P(PAYS) = 0.28** (F833), **P(NOTHING) = 0.35** (F834): 15 cents with probability 0.6, a payout of 20, 29 or 37 cents with 0.45, 0.35, 0.20.

## It failed because… (written before)
1. The blanks are zeros and the true payout is near 20 cents. 2. The price is not 15 cents: the arbitrageurs already pay 25.
3. One deal (Tobira, up to 176 % of the cash) makes the mean. 4. The last price in the file is stale or belongs to another day.
5. The table leaves out deals its author did not follow: read as a sample of one manager's list.

## Money
- **Fermi, before the read (assumed sizes):** the right promises 24 % of the cash (median, [Sidley](https://corpgov.law.harvard.edu/?p=183828)); at 15 cents it costs 3.6 %. About 25 deals a year. With 800 € in each for a
  few days: 14 cents more than the price is 3.4 % a deal, about 670 € a year, 1.8 € a day on 2,000 €; 6 cents more is about 0.7 € a day;
  the cost sunk in rights is about 720 € a year, lost if none pays. Cash: 0.24 €.
- **After PAYS:** no stake. The deals closed from 2024 are listed and frozen, their prices read, their payouts read as they fall due; the
  access (does a French client's broker keep the right?) is checked on the broker's own page. **After NOTHING:** the idea is closed for this list's kind of right.
- **What could make it wrong:** the payouts already published for 21 of the 46 deals (51 cents on average) were seen before this page; the prices were not. One of them is known
  from memory: Abiomed's last close, about 381 dollars against 380 in cash.
