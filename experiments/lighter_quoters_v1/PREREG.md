# PREREG: `lighter_quoters_v1` (R1433). What is a served waiting order worth five minutes later on Lighter, for everybody who leaves small orders there?

- **Registry id:** R1433. **Family:** micro. **Method:** M655 (parent M654; rounds R1432, R700, R702).
- **State:** written on 2026-12-29, its power on 30 December from the one design day (29 December). No other file of `claude/lighter-quoters-data` was opened before the freeze.

**What it is for.** [R1432](../prize_quoters_v1/FINDINGS.md) followed the small accounts that Lighter's prize had paid: two in three gain, and five make nearly all the gain. Their profit mixes orders, bets and money kept elsewhere. Here the question loses all of that: **an order was served; what is it worth a little later?** The answer does not depend on who owns the order or on his wealth, so nobody is chosen, neither by prize nor by profit. If it is all true, a robot with 2,000 dollars of orders on a platform that does not exclude France earns at least a euro a day; answer on 20 January 2027.

**Who pays, and who is against us.** The one who crosses pays the spread to the one who waited. The danger is that he crosses because he knows: the price then goes on against the order. The gain is the first less the second.

## The measure
- **Record:** [the recorder](../../scripts/record_lighter_quoters.py) hears every trade and the best prices of the 38 rewarded markets ([list](markets.csv)), whole hours only. For each account, hour and market: dollars served while waiting, the fee, and the value of those fills at the middle price 10, 60, 300 and 1,800 seconds later less the price they got. Its book, every five minutes, gives the dollars each account leaves within 50 bp of the best price.
- **Small:** an account whose resting dollars, both sides and all recorded markets together, average 10,000 or less over the hours in which it rested. *Columns left out:* the money of the account, its orders farther than 50 bp, its other markets. An account never seen resting is not in the class; its share of the dollars is printed.
- **e, in bp a served dollar** = (Σ value after 300 s − Σ fees) ÷ Σ dollars served, over all waiting fills of all small accounts. A quoter who buys and sells while waiting earns e on each side, so nothing is added for the way out.
- **v** = dollars served a day for each dollar resting. **Gain** of 2,000 dollars resting = 2,000·v·e/10,000 dollars a day, without any prize (R1432: 0.3 bp of capital a day for the middle account).

## The answer, one read of 30 December 2026 to 18 January 2027
Bounds: 5% and 95%, accounts drawn again, then days drawn again; the wider of the two on each side.
- **PAYS:** e is above zero at the lower bound, still above zero without the five accounts that made most, and the gain is one dollar a day or more. **TOO SMALL:** the same with less than a dollar. **LOSES:** e is under zero at the upper bound. **UNDECIDED:** anything else. Fewer than 240 whole hours heard of the 480: no word, and the record goes on under a new page.
- Printed beside, no word: the other horizons, the same accounts when they cross, the large accounts, the two kinds of markets, the middle account.
- **PAYS opens one page, a paper robot with its own orders; it is not a stake.** LOSES closes quoting on Lighter for this lab.

## What can make it wrong
- The average small account is a robot already there. A newcomer waits behind it in the queue and is served when the price goes through, so he does worse.
- Twenty days, year-end holidays among them.
- The recorder keeps 250 orders a side: where a book is deeper within 50 bp, the resting dollars are too low, the speed and the dollars a day too high, and some larger accounts pass for small ones.
- "Small" is known on the same days as the gain. An account that grows after winning leaves the class with its earlier fills; that would push e down (not measured).
- The middle price of a thin market can be moved by the trade itself for some minutes: the 1,800-second line shows it.
- A served dollar is valued as if one more order would not change anything.

## Power and forecast
- **From the design day** (29 December, 18 whole hours, no value of a fill printed: [output](results/design.txt)): 3,737 accounts were served while waiting, 2,489 of them small, for 18% of 383 million dollars. The error of one day is 0.78 bp a served dollar; over twenty days about 0.17, more if days differ. The five largest small accounts are served 29% of the dollars.
- **What it can see.** A resting dollar is served 165 times a day, so 2,000 dollars resting would be served 330,000 a day and one dollar a day is only 0.03 bp. PAYS needs e at about 0.35 bp or more, that is some 11 dollars a day at that speed. **A smaller gain, still worth having, will read UNDECIDED; TOO SMALL can hardly be said.** Our own order would be served far less often than these robots' orders.
- **Forecast,** before 30 December's files are opened: P(PAYS) 0.15, P(TOO SMALL) 0.01, P(LOSES) 0.40, P(UNDECIDED) 0.44. Reasons: from September to December R1432's paid accounts made +0.22 bp for each dollar traded and the never-paid −1.25, all roles together; R700 and R702 lost on crypto; the family passes 9% of the time.
