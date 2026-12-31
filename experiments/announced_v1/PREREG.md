# PREREG: `announced_v1`. Follow the large sliced orders that traders announce on Hyperliquid

- **Registry id:** R1445. **Family:** flow. **Method:** M665 (parents M517; rounds none on this mechanism).
- **Owner's words (31 December 2026):** "tu recherches mal… avec des mots qui sont par défaut"; "sois sûr que la façon dont tu le fais sera la meilleure et que la chose que tu as choisi soit la meilleure."
- **Status:** written on 31 December 2026; data in [this record](../../docs/provenance/hl_twap_20261231.json). The orders of July to September 2026 have been counted by date, size and length; no price, move or gain of these three months has been looked at for them.

## The question
On Hyperliquid a trader can ask the venue to buy or sell a large amount in small slices, one every 30 seconds, over 5 minutes to 7 days (a TWAP order). The order is public from its first second: coin, side, size, length. When it is large for its coin, does the price go on moving its way long enough for someone who starts a minute later, on a venue without fees, to be paid?

## Who pays, and what keeps others out
- **Who pays:** the one who announces. They need the size, they accept a worse price for it, and they show their hand so that others bring the other side. Davide Barone and Fabrizio Lillo measured it on 465,000 orders ([arXiv 2606.15715](https://arxiv.org/pdf/2606.15715), read in full): on orders of 23 minutes or more taking over 12% of the volume, the price is 20.7 bp further at the end, 15.6 are kept.
- **The rule of the venue** ([order types](https://hyperliquid.gitbook.io/hyperliquid-docs/trading/order-types.md), read 31 December 2026): a slice every 30 seconds at least, 3% of slippage at most a slice, trigger and limit prices since 2 August 2026.
- **The barrier:** weak. Each order feeds a few thousand dollars, too little for a fund; the followers are robots. A Japanese trader who did it says he was hunted several times for tens of thousands of dollars ([おーい磯野](https://note.com/_aaakk_/n/n3b2223a02246)). The paper came out in June 2026: the three months read here are those after it.

## The rule
1. **Order.** An announced order on a coin with a perpetual contract on Binance and on Lighter, planned for 15 to 240 minutes, whose dollars asked a minute are at least **3% of what Binance's contract traded a minute the day before (UTC)**; the dollars are its size times Binance's last price of that day.
2. **In.** At the first full minute after the announcement, its way, 1,000 dollars, at the average price of Lighter's trades in the first minute that has any; if none trades within five minutes, nothing.
3. **Out.** At the first full minute strictly after the order's end, whichever comes first: its planned length, its cancellation, its stop. An order that ended before our entry minute is not followed. Average price of the first minute with trades. If nothing trades for an hour the line is counted lost whole.
4. **At most** one line a coin and four at once, a place being free from its exit minute on: 4,000 dollars held on a 2,000 dollar account.
5. **Cost:** buying and selling back 1,000 dollars in Lighter's book as measured on 31 December 2026, coin by coin, 2 bp at least. Lighter's ordinary account has no fee ([page](https://docs.lighter.xyz/trading/trading-fees)).

## The read
Orders started from **1 July to 30 September 2026**, by the accounts below. `python scripts/run_announced_orders.py read`, once. The result of a day is the sum in dollars of the lines entered that day (UTC), days without a line included (92 days).

| Word, tried in this order | When |
|---|---|
| LOSES | mean at zero or under, t at −2 or under |
| GONE | mean at zero or under |
| PAYS | t at 2 or more **and** the last thirty days above zero |
| UNDECIDED | otherwise |

**Beside, without a word:** by month; costs twice; 10 bp more a line; entry five minutes later; without the account that sent the most; the four large coins and the others apart; the other side; without the ten best days.

## The accounts, and what this choice can bend
259 accounts looked at, 150 of them with at least one order the rule follows (84 in the three months read): 190 seen in the public list of running orders on 31 December 2026, and the first five hundred or so of the venue's public ranking by dollars traded since the start, gains not read. The venue keeps an account's last 2,000 orders. No account is chosen by what followed its orders. Two things remain: these accounts are alive and large at the end of 2026, and a follower in July would have seen all accounts, these and others. The later page, on the lab's own record of the whole list (`claude/hl-twap-data`, since 31 December 2026), has neither.

## Known before: the days that chose the rule
1 October 2025 to 30 June 2026, the same program, Binance's opening prices in place of Lighter's ([output](results/learn.txt)): 3,336 lines, +23.2 bp each after cost, 59% above zero, held 31 minutes; +28.36 dollars a day, t 9.5, worst day −260, best +228, every month above zero. **Not a forecast.**
- **At Lighter's own prices,** a random sample of 400 of the larger orders (30 minutes or more): +24.1 bp before cost where Binance's gives +27.8; five minutes later +19.6 ([output](results/pilots.txt), as for the next two lines). If each fill had been the worst trade of its minute: +0.9. So the whole gain lies in being served near the average of a minute.
- **What did not explain it:** the same coin, side and hours the day before: −5.9 bp after cost; Bitcoin over the same minutes: +1.6; the size matters (+17 bp from 1%, +23 from 3%, +31 from 10%).
- **When it forms** (Binance's seconds, 2,252 orders): +9 bp in the first minute, which we do not catch, +19 by the fifteenth. The public list showed 13 new orders 3 to 11 seconds after their start on 31 December.
- **What is worrying:** the first minute has grown since April 2026 (others are quicker). The gain leans on a few: one account sends 15% of the lines, five send 48%; without these five +19.3 bp (t 5.5), without the ten best coins +15.9 (t 4.8). A fifth of the lines enter less than 12 seconds after the start, perhaps too soon to have seen the order; one minute later the whole gives +20.8.
- **What does not explain it either** (the critic's own measures): the same coin after a like move without an announcement: −0.1 bp against +30.7, before cost; accounts that sent nothing after June: +21.3 (t 6.0).
- **Choices made on these days:** the size (3%), the lengths, four at once. About twelve versions looked at, all above zero.

## Chances and forecast
Weeks of these days drawn again, 1.64 times more orders: PAYS 100% if the whole gain stays, 90% with half of it, 41% with a quarter, 13% with a tenth, 4% with nothing. My weights 10, 35, 20, 10, 25%: 52%, less for Lighter's prices and spreads of that summer, which nobody recorded. The lab's flow family passes 1 time in 16; what lifts this one is the paper's independent measure and nine months out of nine.
**PAYS 0.47, UNDECIDED 0.32, GONE 0.17, LOSES 0.04.** The critic who read the page, the program and the data: 0.52, 0.29, 0.16, 0.03. A second program, written from this page alone, gives the same 3,336 lines.

## What follows
- **PAYS:** no stake. A forward page on the whole public list and Lighter's recorded book, with our real delay, then the money rule (`lab.money.decide`). The right of a French resident to use Lighter is "not excluded, authorised nowhere" ([access page](../../docs/reviews/venue_access_fr_20261110.md)): to settle before a stake.
- **UNDECIDED:** the forward record decides. **GONE, LOSES:** this rule is closed; the entry in the first seconds is another question.

## It failed because
1. After the paper, robots took the whole move in the first minute.
2. On Lighter's thin coins the first trade after an announcement is already the follower's, at a bad price.
3. A summer of large orders on small coins, with spreads several times those of today.
4. A few accounts learned to announce, wait for the followers, cancel, and sell to them.
5. The past gain came from accounts that no longer trade this way.

## What this read cannot say
Whether 1,000 dollars could be bought at the average price of the minute; what funding was paid on lines held over a full hour (left out); what the list as a whole, small accounts included, would have given.
