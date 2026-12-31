# PREREG: `whole_tape_v1` (R1448). On every trade of a whole venue for ten months, where is patience paid, and which way of trading earns?

- **Registry id:** R1448. **Family:** micro. **Method:** M668 (parents M644, M667; rounds R1425, R1447).
- **Written:** 2026-12-31 (UTC). Never edited after the freeze. **Trials:** 240 cells for table A and 42 ways for table B, all counted; one read.
- **Owner:** « tu profites du compute de GitHub… tu pourrais l'utiliser à donf… il peut y avoir des réponses là-bas peut-être » (31 December); « Qu'est-ce que les personnes qui réussissent font justement ? » (24 December).

**In plain words.** Hyperliquid writes every trade of everyone in public. A free copy exists, about 130 GB for ten months. We always looked at slices of it. Here twenty of GitHub's machines read all of it once, and answer two questions: when a coin is pushed far within an hour, who is paid on ordinary coins: the one who waited there, as on shares when New York is shut, or the one who follows the push? And among small accounts, which way of trading goes on earning?

**What it is for (rule 24).** Table A, if a cell holds: the program prints its euros a day on 2,000 (ten lines of 200 at most). Under 1 euro a day it stays a fact. Table B, if a way holds: a rule to write for that way, and one more reason to copy or not to copy. Answer: today. Access: Hyperliquid does not refuse French residents and is authorised by nobody; to be settled before any stake.

## What is known here
- Week-end orders far from the fair price on share contracts are paid (R1422, R1425, R1447). On crypto: [R880](../x_deepbid_v1/FINDINGS.md) NULL (a daily bid 5 to 20% under Kraken's price); pilot SWEEP1 on Kraken, two weeks of July 2026: nothing at 50 to 200 bp, +130 bp on 107 fills at 500 bp, chosen among several.
- Accounts: [R560](../hl_winners_v1/FINDINGS.md) described the winners of one month among accounts of a million; [R931](../x_revhl_v1/FINDINGS.md) NULL: the 100 steadiest went on at Sharpe +0.71, not separable from zero. Nobody here has looked at small accounts, nor at all of them.
- Papers: fewer than 1% of day traders earn steadily ([Barber et al.](https://faculty.haas.berkeley.edu/odean/papers/day%20traders/Day%20Trading%20Skill%20110523.pdf)); past winners do keep a part of it.

## The data
[Hydromancer's copy](https://huggingface.co/datasets/Hydromancer/hyperliquid-reservoir) (CC BY 4.0), Hyperliquid's own perpetual contracts, 19 November 2025 to 29 September 2026: 45 weeks from Wednesday to Tuesday. **Weeks 0 to 22 choose; weeks 23 to 44 (from 29 April 2026) answer.** Six names kept unread on Kraken are left out (CRO, CSPR, MNT, ZIG, USDT, TREAD). `scripts/scan_tape.py week K` reads seven days and keeps only sums: each coin's hours, each account's week by coin (an account is a number). Looked at before the freeze: the choosing half of table A, whole ([output](results/first.txt)); nothing of the answering half, and nothing of table B.

## Table A: the level far away, and the two sides of the bet
- Every hour, on every coin that traded in the hour before, two levels: 100, 200, 300, 500 or 800 bp under and over the last price of the hour before.
- **Who waits** has an order there for that hour, served when takers traded 700 dollars or more strictly beyond it; its price is the level. **Who follows,** the contrary (rule 25), trades with the push at the first price beyond the level, whatever the dollars.
- **Way out:** the coin's last trade one hour, or four hours, after the end of that hour. Simple returns. Costs: 12 bp for who waits (one resting leg, one taken), 25 for who follows (two taken legs and the slip). *Hedged*: the same less Bitcoin's move from the end of the hour, never from its start (nobody knows during the hour that the order will be served), 10 bp more.
- **Coins** by dollars of the seven days before: the ten largest, the next fifty, the rest. **When:** all days, or Saturday and Sunday UTC.
- One value a cell and day (mean of its hours, an hour being the mean of its orders); t from the days.
- **Chosen:** on the first half, 20 days or more, t of 3 or more after costs. **Held:** a chosen cell whose second half has t 2 or more after costs. **Word A: HELD** if one cell or more holds, else **NONE**.
- **Main cell, named now:** the highest t of the choosing half, who waits at 800 bp on the next fifty coins, every day, out after four hours (+210 bp before costs, t 5.7 after them, 133 days). The page's headline is this cell on the answering half; the others say whether it stands alone.
- Printed beside each chosen cell, without a word: euros a day on 2,000, the same without the five best days, the worst day.

## Table B: the way of trading
- An account's week: its trades at their prices, fees paid, and what it holds, valued from the week's first to its last price, including weeks where it only held. Accounts with four such weeks and 1,000 dollars traded in the first half. Payments between holders (funding) are left out.
- **Way,** from the first half only: waits (80% or more of its dollars served as maker), takes (under 20%) or both; keeps the same day, some days or long (dollars held at midnight, on the days it traded that coin, over dollars traded: under 5%, under 50%, above); usual size, the mean over its weeks of the largest position of each coin, summed: under 2,000 dollars (small), under 20,000 (middle) or above; past: t of its weeks 2 or more, above zero, below.
- **Result,** second half: dollars a week for 1,000 of that usual size, cut at ±1,000 (the uncut figure is printed beside it), a week without trade counting zero; the share of accounts above zero. An account that stops stays in, at zero.
- **Word B: A WAY** if one way of small accounts (42 asked, 50 accounts or more) has t 3.5 or more over 22 weeks and more than half of its accounts above zero, else **NO WAY**.

## What it changes
- **HELD:** the best cell in euros a day (first half) gets a card with its two halves, and a forward page on days that do not exist yet; nothing is staked before. **NONE:** SWEEP1 and every "order far away on crypto" row are closed for one-hour orders, and so is the breakout of one hour; the share week-ends stay a case apart, and the reason (a shut market gives the true price later) is strengthened.
- **A WAY:** what these accounts do is described, then written as one rule with its own frozen page. **NO WAY:** copying ways of small accounts leaves the list.

## Blind zones
1. An order left for an hour, not moved each minute: a robot that follows the price does better or worse. 2. The way out is a last trade, which on small coins stands at the bid or the ask; one crash can serve hundreds of orders at once (the euros count ten lines). **An order on every coin and both sides needs far more margin than 2,000 euros:** a robot would have to place each one as the price comes near, which this read does not try. 3. Funding is absent from table B: holders of carry look worse than they are. 4. A person with several accounts is several accounts; a hedge held elsewhere is not seen. 5. Kraken's windows on the same coins stay unread, but are no longer independent of this read. 6. The first hour of each week has no order (the program starts each week afresh).

## Forecast
Family base rate 9% (micro). Short returns after a push are the oldest fact of small prices, and 700 dollars traded beyond our price removes the invented fills; costs and the crashes work against. The choosing half is loud: 23 cells of 240 chosen, all of them waiting, none following; the gain grows with the distance in the three groups of coins, and is better after four hours than after one. That is the shape of a real price for service, or of an error that grows with the distance. Against: R880 found nothing on Kraken (a level set once a day), gains anyone can copy fade by the quarter here, and the two halves are one winter and one summer. **P(HELD) 0.80; P(main cell held) 0.60; P(a held cell with 1 euro a day or more in the second half) 0.70; P(A WAY) 0.25.**

**A critic read the page and the program before the freeze:** the first hedge started with the hour and saw the future (20 to 27 false cells on made-up prices); accounts that stop had left the count. Both repaired, each with a test.

## It failed because…
1. In a crash every coin is served at once and none comes back within four hours. 2. The gain lives on the smallest coins, where the last trade lies. 3. Fast makers already stand at these prices: only the bad pushes reach us. 4. Past gains of accounts were luck. 5. The copy lacks hours: the program refuses a missing week.
