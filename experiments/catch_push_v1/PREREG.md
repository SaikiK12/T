# PREREG: `catch_push_v1` (R1449). A small robot that waits further away once a coin is being pushed: 82 days never opened

- **Registry id:** R1449. **Family:** micro. **Method:** M669 (parents M668, M644; rounds R1448, R1425).
- **Written:** 2026-12-31 (UTC). Never edited after the freeze. **Trials:** one rule; about 60 settings were seen on the read year before it (below). At most two looks.
- **Owner:** « tu profites du compute de GitHub… tu pourrais l'utiliser à donf… il peut y avoir des réponses là-bas » (31 December).

**In plain words.** The day's first calculation ([R1448](../whole_tape_v1/PREREG.md)) says that on Hyperliquid, on ordinary coins, who waits 8% away from the last hour's price is paid by those who push. Nobody with 2,000 euros can leave orders on 190 coins and two sides. A robot can: it listens to the public trades, and when a coin has moved 3% within the hour it leaves **one** order at 8%, three seconds later. This page asks whether that robot, on one account, earned on days that nobody here has opened.

**What it is for (rule 24).** On the read year: +4.02 euros a day on 2,000 (cash 0.24), and only +1.82 in its last quarter. If PAYS, the robot is written and run on paper on live books. Answer: today, or at the end of March. Access: Hyperliquid accepts French residents and is authorised by nobody; settled before any stake.

## The rule (nothing free)
- Every coin of Hyperliquid's own perpetual contracts that traded in the hour before (CRO, CSPR, MNT, ZIG, USDT, TREAD left out). **Anchor:** its last trade of the hour before.
- **Wake:** the first trade of the hour more than 300 bp from the anchor. **Order:** three seconds later, at 800 bp from the anchor, on the side that catches the push; refused if the last trade known then is already at that level or beyond; taken away at the end of the hour.
- **Served** when takers going that way trade 700 dollars or more strictly beyond our price after the order stands. Price: the level. The robot cannot know this in advance: a single dollar beyond would serve it too. On the read year the 412 orders left out for that earned more than the others, so the filter works against the rule; the count with one dollar is printed beside.
- **Way out:** the coin's last trade four hours after the end of the hour. Costs 12 bp (one resting leg, one taken, and the slip).
- **Account:** 2,000 euros, lines of 50, the first served is the first taken, 40 lines at most, one a coin. Euros are counted on the day of the way out.

## The data
[Hydromancer's copy](https://huggingface.co/datasets/Hydromancer/hyperliquid-reservoir) (CC BY 4.0). **Fresh: 30 September to 20 December 2026, 82 days,** weeks 45 to 56 of `scripts/run_catch_push.py week K`, never opened for any question of this kind on these coins (R1446 read sliced orders on BTC, ETH, SOL and HYPE there; other lanes hold funding of the same weeks: nothing but gains of orders is printed here). The read year, 19 November 2025 to 29 September 2026, chose everything. The program refuses to read if a day is missing.

## One word, two looks
t is the mean of the daily euros over its standard error, days without an order counting zero.
- **Look 1, today:** PAYS if t ≥ 2; LOSES if t ≤ −1; else CONTINUE.
- **Look 2, only after CONTINUE,** once the copy (or the venue's own record) holds every day to 31 March 2027, on the 183 days from 30 September: PAYS if t ≥ 1.75; LOSES if the mean is not above zero; else UNDECIDED.
- Printed beside, without a word: without the five best coins, costs twice and three times, 10 seconds, 12 hours, 500 and 1200 bp, ten lines of 200, purchases, sales, months, and the money rule.
- `python scripts/run_catch_push.py read DIR 1`, once. For look 2: `later K OUT` for weeks 45 to 71, then `read DIR 2`.

## What was seen first ([output](results/seen.txt), [chances](results/power.txt))
- The rule above is R1448's main cell (800 bp, four hours) with the wake, the delay and the account added. The 3% and the delays were in the program before it ran, and no other wake was tried; ten lines of 200 was the first account looked at (+12.48, t 3.39), 40 lines of 50 the second (the smaller line, so that one crash is shared out), then 100-dollar lines, 1, 12 and 24 hours, 0 and 10 seconds, 500 and 1200 bp. Twelve hours looked better (+5.50, t 4.6); it is not taken, because it was chosen by looking.
- Read year: 205 wakes a day; 4,367 orders served, 2,714 taken; +4.02 euros a day, t 3.40; costs three times +2.98; without the five best coins +2.51; worst day −103, deepest fall −228; **by quarter 5.25, 4.97, 4.00, 1.82.** Six days with 60 orders or more brought 28 euros in all: crashes are not where the money is.
- A critic's own program rebuilt three days from the raw trades: the same 257 orders of this robot, the same gains. Among R1448's served orders on those days, the median push took 64 seconds from 4% to 8%, and 6% of the dollars beyond were liquidations.

## Blind zones
1. The way out is a last trade; on the smallest coins the book may be 10 to 50 bp wide after a crash (costs twice and three times are printed). 2. Our own order is not in the past: 50 dollars in front of 700 traded beyond is small. 3. Margin: 40 lines of 50 are the account's money once; the venue checks the margin when an order is opened and again when it is served (its order book page). 4. The venue allows 10,000 requests, then one for each dollar traded: 205 orders and their cancels a day fit the first month and the volume afterwards; not tried for real. 5. Funding of four hours is left out (a few bp on a pushed coin, usually paid to who catches it: assumed). 6. One venue: it can close, delist, or refuse French residents. 7. Large robots may do the same faster: at 8% the first in the queue at that price is served first, and 700 dollars traded **beyond** the price means the whole queue at it was served.

## Forecast
Family base rate 9% (micro), but the parent held on 22 weeks it had not chosen. Against: gains here fade by the quarter, and the slope 5.2, 5.0, 4.0, 1.8 points to 1 to 2 for the next. At the last quarter's level look 1 says PAYS 13 times in 100 and the 82 days end above zero 77 times. Mixed with the chance that nothing is left: **look 1: PAYS 0.17, LOSES 0.09, CONTINUE 0.74; above zero 0.70; ever PAYS 0.36.**

## It failed because…
1. The autumn was calm: few pushes. 2. Others came: the price stops at 5 or 6%. 3. Pushes went on (news) instead of coming back. 4. One crash took forty purchases at once. 5. The small coins that paid are gone.

## What it changes
PAYS: a paper robot on live books (GitHub cannot hold a listener for hours without a break: said here), an entry in the [notebook](../../docs/CALEPIN.md), nothing staked before the money rule on forward days. LOSES: orders far away on crypto are closed for this venue; the share week-ends stay a case apart. CONTINUE: nothing is touched until April. UNDECIDED at the end (the likeliest end if the gain stays at its last level): the rule is not traded; it stays in the notebook's reserve with its three numbers, and is asked again only with a year of new days or live books.
