# FINDINGS: `people_only_v1` (R1436, PEOPLE1). On Paradex some orders can only be taken by people. What does a small one keep on Bitcoin?

**UNDECIDED, on the losing side: nothing to stake.** 1 October to 27 December 2026, read once: **−0.93 dollar a day on 2,000 (about −5 bp), t −0.53.** 405 lots, 56% won, 34% of days won, worst day −137, best +23, skew −6.7; October +51, November −15, December −118; last 28 days −4.42 a day. Cash gives 0.24 euro a day.

| | September (the days that suggested it) | October to December (unread before) |
|---|---|---|
| The rule, dollars a day (t) | +9.33 (2.12) | **−0.93 (−0.53)** |
| Kept, bp a dollar | +12.0 | −2.5 |
| Lots won | 86% | 56% |
| Always 20 bp | +9.33 (2.12) | −0.92 (−0.49) |
| Always 30 bp | +1.74 (2.26) | +1.22 (1.08) |
| Always 10 bp | +1.74 (1.01) | −8.40 (−2.34) |

[The read](results/read.txt); the rows beside give no word. Forecast: UNDECIDED 0.48, PAYS 0.20.

## Reading
- **September was a moment, not a habit.** The page had the signs before the read: 42% of the gain on one day, almost nothing left by the month's end. At 20 bp, 262 dollars in September, then 36, 108 and −224.
- **One day makes the loss:** 5 December, 67 lots, −137. Without it the rule is at +0.6 dollar a day: not a gain either, and the day counts.
- **What people leave is real and small** ([after the read](results/after.txt)): the orders they take on Bitcoin keep 1.2, 1.1, 1.6 and 1.2 bp after five minutes from September to December (errors by day 0.2, 0.2, 0.4 and 0.7), before a fee of 0.5; the ordinary orders keep −2.2 to +1.4. It goes to those who stand near the price. Our own replay near the price, one to two seconds late, lost in September at 1.5 bp and closer ([pilot](results/near.txt)).
- **A trap in the rows beside.** "Every sale 5 bp worse" shows +3.04 a day (t 2.45), better than the rule. A dearer sale cannot pay more: it only pushed Monday's choice towards 50 bp on 16, 23 and 30 November, on a different set of lots. Always 50 bp gained 370 dollars from October to December (4.2 a day, t 2.8) in the description made after the read, 223 of them in December and 112 on the 4th alone. It is one distance of six, seen after the fact: worth nothing before fresh days.

## What could make this wrong
- **The page and the program differ on one word.** The page says that the resale's average is weighted by bitcoins; the frozen program weights it by dollars. By the page: **−0.24 dollar a day, t −0.14, UNDECIDED too** ([check](results/check.txt)). The two averages are a hair apart, but on 23 November 10 and 20 bp were tied to 0.002 dollar and the choice flipped. A second program written from the page found it. The rehearsal had not shown it: that program had made the same choice of weights.
- The queue is not seen, so even a gain would have been an upper bound.
- The power promised (0.48 to 1.00) held only if September lasted. It did not.
- 198 minutes of Paradex's mark are missing on 4 November; no trade happened in them.
- One contract, one venue in decline: 2.0 to 2.5 million dollars a day in such orders.

## What follows
- **The far order alone,** at 50 bp, was read once on five months never opened: ten lots, TOO FEW ([R1437](../people_far_v1/FINDINGS.md)).
- **Forced sales on Paradex** (spent days only): 2.5 million dollars in September on 36 coins, but 224 thousand at 2,000 a trade, and all of it together would have left about 90 dollars in the month. Under rule 24.
- **Not staked, not pursued as written.** Paradex's Bitcoin from 28 December 2026 on is unread.
- Open, not started: the same orders near the price, fed by the venue's own stream in tens of milliseconds. It needs a recorder of the book, a robot day and night, and a way to see the queue: no page before that.
