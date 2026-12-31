# PREREG: `announced_big`. The same rule on the four large coins only, October to December 2026

- **Registry id:** R1446. **Family:** flow. **Method:** M666 (parents M665; rounds R1445).
- **Owner's words (31 December 2026):** "fini ce que tu as à faire et sois sûr que la façon dont tu le fais sera la meilleure."
- **Status:** written on 31 December 2026, after [R1445's read](../announced_v1/FINDINGS.md) (GONE). The orders of October to December have been counted by date, coin and size; no price, move or gain of these three months has been looked at for them.

## Why a second page
R1445 followed large announced orders on 82 coins from July to September 2026 and lost. Its page had asked beforehand, "without a word", for the four large coins (Bitcoin, Ether, Solana, HYPE) and the others apart:

| Dollars a day on 2,000 | October 2025 to June 2026, Binance's prices | July to September 2026, Lighter's prices |
|---|---|---|
| the four large coins | +6.44 (t 6.1) | +4.71 (t 3.6) |
| the others | +21.92 (t 8.0) | −22.85 (t −1.4); −1.08 without two lines lost whole |

**A split seen after a failure is a new idea, not a result:** one group out of two was bound to look better, and by week the t of 3.6 is 2.7. So the same rule is read on months nobody has opened. Why it could be true: on a large coin 1,000 dollars are bought at the average price of the minute (0.1 to 1.6 bp there and back today); on a small one the followers eat the move and the spread takes the rest.

## The rule
R1445's, word for word, run by its frozen program: orders of 15 to 240 minutes asking 3% or more of Binance's flow of the day before; in at the first full minute after the announcement, out at the first full minute strictly after the end; 1,000 dollars a line, one line a coin, so four at most; Lighter's average price of the minute; 2 bp a round trip, the floor, above today's book on the four. **Only change: BTC, ETH, SOL, HYPE.** Nothing else was tried on this group.

## The read
Orders started from **1 October to 27 December 2026** (88 days; 520 orders counted, from 57 accounts, 240 of them from the accounts without part in R1445), once: `python scripts/run_announced_big.py read`. The words and their order are R1445's: LOSES (mean at zero or under, t at −2 or under), GONE (mean at zero or under), PAYS (t at 2 or more and the last thirty days above zero), else UNDECIDED.
**Accounts:** the 190 of the public list of 31 December and the first 1,300 of the ranking by dollars traded, 494 with an order on these coins (203 of them with one large enough, over fifteen months), 262 of which had no part in R1445 (named by number in `fresh_accounts.json`; no address).
**Beside, without a word:** by month, by coin, 5 bp more a line, entry five minutes later, without the largest and the five largest accounts, the 262 alone.
**Other lanes on these months:** R1441 read these coins on Paradex and Lighter from 1 October to 27 December for another question; this read prints gains of lines only, no price, and ends on 27 December because later days belong to R1440.

## Known before
The twelve months already read, all these accounts, Binance's opening prices ([output](results/past.txt)): 2,419 lines, +11.3 bp after cost, +7.51 dollars a day (t 7.4), twelve months of twelve above zero. **It fades:** +13.6 a day in the last quarter of 2025, +4.1 in the third of 2026. HYPE gives 73% of it, Ether hardly anything. The five largest accounts give half; without them +3.40 (t 4.4). The 262 accounts without part in the first page: +1.58 (t 3.1), half of their lines under zero. **And from July to September, at Binance's prices, nothing: −1.1 bp a line, −0.37 dollars a day (t −0.7), where the accounts of the first page gave +4.93.** They send nearly half of the orders read here: the strongest reason to doubt ([by quarter](results/fresh.txt)).

## Chances and forecast
The last six months drawn again by weeks, 0.73 times as many orders ([output](results/power.txt)): PAYS 62% if the whole gain stays (+3.08 dollars a day), 43% with three quarters, 23% with half, 8% with a quarter, 2% with nothing. My weights were 25, 25, 20, 10, 20% (PAYS 0.32); after the critic's find on the 262 accounts: **PAYS 0.27, UNDECIDED 0.51, GONE 0.21, LOSES 0.01.** The critic: 0.26, 0.52, 0.21, 0.01.

## What follows
- **PAYS:** no stake. A paper robot on Lighter's real book with our real delay, then the money rule. The right of a French resident to use Lighter is still to be settled.
- **UNDECIDED:** the same paper robot, which costs nothing, decides; no other read of these months.
- **GONE, LOSES:** following is closed on Lighter at one minute.

## It failed because
1. The fade went on: more followers each month since the paper of June 2026.
2. December: few orders, the last thirty days under zero.
3. Two or three accounts made HYPE's gain and stopped.
4. The split was luck: one group of two after a failure.

## What this read cannot say
What the four coins pay to someone who sees the order ten seconds after it starts; what funding costs on lines held over a full hour.
