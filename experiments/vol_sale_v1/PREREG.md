# R592 / M620 `vol_sale_v1`: is a week's insurance sold too dear on Solana and XRP too?

Owner, 2026-12-24: two posts, a ranking of trading methods (volatility third) and the option Greeks; and at 15:11 « des frais qui sont hyper bas. Et au final, qu'est-ce qui marcherait ». R409 sold bitcoin's
volatility: a large gain before costs, killed by costs of which 69% was the hedge. A venue without fees asks about one seventeenth of that hedge fee on BTC (one fifteenth on SOL, one sixth on XRP).

## What is known before this page
- **R409 (read, 2021 to September 2026), one straddle a week, hedged every hour:** before costs BTC +44.0 bp of the coin a week (t 4.66), ETH +40.8 (t 3.50); after costs −12.2 and −18.0.
- **The same rows, the hedge at the cost measured on Lighter (R589), computed today, no new read:** BTC +24.4 (t 2.59), ETH +19.0 (t 1.62), half each +21.7 a week = 3.1 a day (t 2.26); since 2024 +14.8 (t 1.47);
  **on the 94 weeks of this page's window, +11.6 (t 0.92).** These are seen data: a wish, not a proof.
- **R411:** the premium shrinks (BTC, 2026: about nothing). **R410:** resting orders are picked off.
- **Choosing the weeks, tried today on the same seen rows:** a forecast of volatility does worse than the option's own price at saying what comes (R² 0.37 against 0.48), and buying when the price looks low lost. Selling only when dear by the formula
  held 20% of the time and made +14.8 a week against +26.9 for selling always (same weeks, from May 2021); since 2024 +4.0 against +14.8. It is kept here as a second line, not as the answer.
- **Never read here: any option on SOL or XRP** (page search "SOL_USDC", "altcoin options": nothing). Their realised volatility and their weeks are not independent of BTC's and ETH's: the same weeks since December 2024 are
  known to be mildly good for sellers there. Seen while counting: SOL's price was "dear by the formula" in only 5% of the weeks, XRP's in 25%.

**Who pays, and why must they.** Buyers of protection and of leverage without liquidation pay a sure sum; the seller carries the jump. The barrier is that jump, margin, and patience, not speed. Against it: covered-call products
sell the same insurance every Friday, which can leave a small coin's price fair or too low. That is the question.

| Choice of the day | chance it holds (family) | worth if true | hours |
|---|---|---|---|
| **this test** | 7% to pay by its word, 35% that the premium is there | 0.3 to 0.6 € a day on 2,000 € | 1.5 |
| gaps between two venues without fees (Lighter, Paradex) | 14% | unknown, both quote off Binance | 3 |
| rights and new shares of Brazil | 14% | episodic, access unclear | 3 |

## The rule (`scripts/run_vol_sale.py`; pricing, hedge and settlement are R409's frozen code)
- **Data:** every trade of Deribit's dollar-settled options, 1,144,784 from December 2024 to September 2026, from its public history server, which now keeps about two years; Binance hourly closes and funding of the perpetual.
- **Entry:** each Friday, the first hour from 08:00 to 19:59 UTC with a trade in an option ending the next Friday at 08:00 UTC, at a strike within 5% of the index of the hour's last trade; the strike nearest that index, its last trade of the hour. The volatility is
  the one in Deribit's mark printed with that trade (at the middle 0.5 point above the trade's own on SOL, 0.9 on XRP: takers mostly sell there, under the mark, as charged below).
- **Sale:** at the end of that hour, one call and one put at that strike, at that volatility, for one coin; **hedge** at the end of every hour by the perpetual, on the Black-Scholes delta; **end** on the last close before 08:00 of the next Friday.
- **Costs, bp of the coin:** 6 under the mark for each option (the middle taker sale near the money with 5 to 8 days left: SOL 6, XRP 5; weighted by size 10 and 8, so this is a price for small sizes); fee 3 an option, at most 12.5% of its price; delivery 1.5; hedge 0.324 a side (SOL), 0.77 (XRP). About 24 a week. The hedge's prices and funding are Binance's (Lighter's own funding is not tested here).
- **The number:** the mean over the Fridays of the average of SOL and XRP (one alone when the other has no trade), after costs. 94 Fridays, 6 December 2024 to 18 September 2026 (`results/counts.txt`).

## The answer, read once
- **Expected if the insurance is as dear as on BTC and ETH:** 47 before costs, the seen gain of BTC and ETH on the same 94 weeks, brought in proportion to 73 points of volatility. If the price is fair: 0 before costs, so minus the costs.
- **PAYS:** t ≥ 1.65 after costs (2 lags) and the first case likelier than the second. **FAIR:** the second at least 3 times likelier, and no gain after costs. **UNDECIDED:** the rest. The odds K are printed.
- Printed, no word: before costs; costs 2 and 3 times; the "only when dear" line and what it adds; each coin; BNB, TRX, AVAX and HYPE (13 to 33 weeks); BTC and ETH on the same weeks; the four coins together; largest moves.
- **What follows.** My chance that the premium is there on these coins is 0.35 before the read, so 0.35 K / (0.65 + 0.35 K) after. Above 0.8 (K above 7.4) with SOL and XRP above zero after costs, and the four coins too: the next page is a paper lane on the four
  coins, with a bought far option to cap the loss. Under 0.15 (K under 0.33): not there at the size of BTC and ETH, no lane, this rung is closed for these two coins (a premium half as large ends here 26 to 31% of the time). Between: the row stays open for the first 40 Fridays after this window. "Only when dear" enters a lane only if it adds with t ≥ 1.65. No money in any case.

**Power** (`results/power.txt`, R409's weeks drawn at random in pairs; with a deviation 1.3 times larger in brackets): as dear as BTC and ETH: PAYS 36% (28%), odds above 1 88% (83%); half as dear: PAYS 7% (8%); fair price: FAIR 77% (63%), PAYS 0% (1%).
The word PAYS is hard to reach in 94 weeks; the odds and the size are what this read buys.

## It failed because…
1. Alternative coins' insurance is sold by covered-call products every Friday: the price is fair or low.
2. Two or three weeks of large moves (a crash of 2025 or 2026) take a year of gains: see the worst weeks, and the figure without them, with the best ones too.
3. The mark is a model, not a price: a sale at 6 bp under it is the middle of real sales, and larger or hurried ones got less. Costs at 2 and 3 times.
4. Hourly closes hide what moves inside the hour; the price at 08:00 stands for Deribit's half-hour average.
5. BTC, ETH, SOL and XRP jump together: four coins are not four bets.

## Forecast, written after the list above and before the freeze
Chance 0.35 that the premium is there, between half and all of BTC and ETH's: PAYS 0.07, FAIR 0.53, UNDECIDED 0.40; mean after costs above zero 0.33; mean before costs above zero 0.62; odds above 1 0.33; "only when dear" adds 0.55.
