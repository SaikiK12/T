# PREREG: `prize_quoters_v1` (R1432). What a small account paid by Lighter for leaving orders really keeps

- **Registry id:** R1432. **Family:** micro. **Method:** M654 (parents M644, M649; rounds R700, R701, R702, R1427).
- **Written:** 2026-12-28 (UTC), before any trading gain of the twelve weeks asked was opened (the prizes and the size of the accounts were looked at, all weeks). Read once. Never edited after the freeze.

**What it is for.** Lighter shares about 19,000 LIT a week (46,000 dollars in the week of 14 December) between those who leave orders near the best price on forty markets, buys and sales alike ([its rule](https://docs.lighter.xyz/programs/liquidity-partner-program.md)). That week 133 addresses were paid, the middle one about 4 dollars a day. A platform must pay for this: without orders nobody trades there. Lighter's terms do not name France among the countries left out ([lab's page of access](../../docs/reviews/venue_access_fr_20261110.md)). If small accounts keep the prize, 2,000 euros would earn more than a euro a day from January, with a program that quotes; if the faster traders who hit their orders take it back, nothing.

**What the lab knew.** Nothing on this prize: two scouts' lines name it ([November](../../docs/reviews/room_20261125d/scout_prediction.md)). Quoting without a prize lost on crypto (R700 to R702) and orders far from the price wait for R1425's look. The prize was never set against the losses of those who earn it.

## Why it could pay, and why not
**Who pays:** the platform, every Monday, by a published rule. **Who takes:** those who cross the spread knowing more. **The formula:** what an account keeps = (prize of the market ÷ 2 a side) × (its dollars near the best price ÷ everybody's) − dollars served × (loss after service − half spread) − fees of 0.4 bp. More quoters come until the last one keeps nothing: from 60 paid addresses in August to 133 in December, for a pot that fell from 99,000 to 46,000 dollars a week. That is the reason to expect little.
**What the prize alone is worth** (payments and sizes, all seventeen weeks): on the 293 account-weeks of paid accounts with 200 to 10,000 dollars, 8 bp of their money a day for the middle one (0.5 dollar in ten thousand traded, about the fee of 0.4 bp), 29 for the upper quarter. The middle one trades 240 times its money a week: one bp lost a trade more or less weighs more than the prize.

## The measure: their own accounts
Every account's profit series is public, a point a day ([rule](https://docs.lighter.xyz/api/account/pnl.md)). On three accounts checked, money in − money out + this profit gives to the cent what the platform says they own; so the profit holds fees, hourly payments and open positions.
- **Who:** every address paid in a week is followed the **next** week, paid again or not: 412 of the 414 ever paid were found, those who left included. Its contracts accounts together held **200 to 10,000 dollars** when the week started. Public pools are left out.
- **Net of a week:** profit of its contracts accounts from Tuesday 00:00 to Tuesday 00:00 UTC (the prize week starts Monday 17:00) + the prize of that week, in dollars at LIT's last price before that Tuesday.
- **Money:** the most it had there on a day of the week, so that money added on Wednesday counts.
- **The number:** the class as one account: all the net ÷ all the money ÷ 7, bp a day.

## The answer
Twelve weeks, 28 September to 21 December 2026.
- **PAYS:** 5 bp a day or more (1 euro on 2,000), the middle account over zero, and two lower bounds at 5% over cash (1.21 bp): addresses drawn again, each with all its weeks, and the twelve weeks as twelve witnesses. **LOSES:** zero or less, and the weeks' upper bound under 5. **UNDECIDED:** the rest.
Printed with no word: each week, prize and trading apart, without the account that made most and the one that lost most, larger accounts by size, addresses of 1,000 to 3,000 dollars one by one.

## What the learning weeks say ([output](results/design.txt))
Four weeks, 31 August to 28 September 2026: only 21 account-weeks of 17 addresses are small. Net +68 bp a day (prize 11, trading 57), and +11 without the one address that made most; the middle account +11.5; bounds from −9 to +202 by address, −49 to +222 by week. Accounts of 10,000 to 100,000 dollars: +3.4, the middle one zero. Nothing is chosen from this: the rule was written before.

## Forecast
The weeks asked hold 237 small account-weeks (counted, gains unopened). With weekly swings like those of the learning accounts under 100,000 dollars (12% of the money), the page says PAYS 95 times in 100 if the truth is 50 bp a day, 4 if it is 20, none at 5; at a true zero it says LOSES 16 times. **So it sees only a large gain or a large loss; between −30 and +40 bp a day it will say UNDECIDED, and the record of real fills (January) answers there.** A subsidy open to all that left 40 bp a day would not last: **P(PAYS) = 0.08, P(LOSES) = 0.17.**

## It failed because (written before)
1. Fast traders take back the prize: each order served is served when it is wrong. 2. These accounts also bet on direction, and the noise of the bets hides the prize. 3. They hedge on another platform and we see half of the book. 4. Two or three large winners make the class. 5. The pot shrinks, or LIT falls, before January.

## What each word changes
- **PAYS:** a second page looks at how the ones who keep it quote (markets, distance, hours), on the record started on 28 December (`claude/lighter-quoters-data`), then a paper quoter. **LOSES:** the row is closed; the record still ends its three weeks. **UNDECIDED:** the record's three weeks say whether their fills lose more than the prize, on its own page; no new idea from this one.
No stake from this page.
