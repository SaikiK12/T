# R598 / M626 `one_account_v1`: two contracts on the same thing, held against each other in one margin account

- **Registry id:** R598. **Family:** carry
- The owner on 2026-12-24: "il y a pas mieux… mais qui ne serait pas [régi] par la chance… tu te mets des limitations dans la tête". One of my limits: every regular payer of the lab is held at one times its capital, because its two legs sit on two venues (R602, R280).

## What the lab already knows
- R518: across the small exchanges built on Hyperliquid, the difference of payments is real (+54.9% of a leg over 174 trades) and a rule that enters and leaves gave it all to costs (-48.7) at 7 bp a leg. "A hold-and-forget version with no churn would keep most of it… noted, not earned." It left out the main exchange, so the gold pair.
- R280, R602, R871: borrowing on the two-venue carry is limited by coins that rise 95% in a day against the sold leg.
- No page reads PAXG against xyz:GOLD ([search](../../scripts/seen_rounds.py) on PAXG, XAUT, "one account margin"; Kiro's branches too). R601 read dated futures against perpetuals: null.
- Looked at before this page, on a window R517 and R518 had spent: SNDK on xyz and io (42 days: both paid 5.0% a year, prices parted by 6 bp) and UNITREE on xyz and para. Both are left out below.

## The mechanism, copied from the venues
Every hour the buyer pays the seller an eighth of m × [P + clamp(0.01% - P, ±c)], P the average distance of the contract to its reference price ([Hyperliquid](https://hyperliquid.gitbook.io/hyperliquid-docs/trading/funding)). So a contract that trades at its reference charges its buyers a fixed rent, **and the rent depends on the exchange that lists it:**

| contract | m | c | rent when P is near zero, a year |
|---|---|---|---|
| main exchange: PAXG | 1 | 0.05% | 10.95% |
| xyz: GOLD and shares (no contract has its own c in the venue's list of 2026-12-24) | 0.5 ([trade.xyz](https://docs.trade.xyz/perpetuals/mechanics/funding.md); since [2025-12-19](https://docs.trade.xyz/perpetuals/changelog/funding-rate-formula-updates.md)) | 0.03% | 5.475% |
| io: shares | 0.5 in market hours, 0.125 outside ([Entropy](https://docs.entropy.io/equity-perp-mechanics/funding-rate.md)) | 0.03% | about 2.2% on a week |

All settle in USDC. They share one margin when both are in "cross" mode **and the account is a unified one** ([modes](https://hyperliquid.gitbook.io/hyperliquid-docs/trading/account-abstraction-modes); in a standard account each exchange keeps its own margin, and these sizes would be wrong) ([margin](https://hyperliquid.gitbook.io/hyperliquid-docs/trading/margining)): what one leg loses the other gains in the same account, so only the distance between the two prices can liquidate the pair.

**Who pays:** buyers of PAXG who want gold on the main exchange, and buyers of shares on xyz, because their books are the deep ones. **Barrier:** small. Market makers can do it; it pays them about 5% a year on margin that earns more elsewhere, which is why it may still be there. **Capacity:** for gold tens of thousands of dollars (books in the lab's record); for shares on io about ten thousand a side.

## The rule
One dollar of the contract with the higher rent is sold, one dollar of the other bought, at the first 4-hour close both have. The number of contracts never changes and nothing is traded until the last close. Payments count from the hour after entry, on the last 4-hour close.

| | sold | bought | dollars of each leg per dollar of capital | crossing both books once (paid at entry and again at exit) |
|---|---|---|---|---|
| gold | PAXG | xyz:GOLD | 2 | 17.5 bp: fees 4.5 + 9, depth for 10,000 dollars at the 90th percentile of 1,050 hourly records (3.0 + 1.0) |
| six shares | xyz: AAPL, DRAM, GOOGL, MU, NVDA, SKHX | the same on io | 4/6 each, 4 in all | 10 bp: fees 0.9 + 0.9, depth for 10,000 dollars at most 5.4 on 2026-12-24, half as much again |

**Why 2 for gold.** The sold leg follows a token that trades while gold is closed: on Saturday 2024-04-13 PAXG closed an hour on Binance ([public archive](https://data.binance.vision/data/spot/monthly/klines/PAXGUSDT/1h/PAXGUSDT-1h-2024-04.zip)) 20% above the hour before it and printed 40% above two days earlier. 1 - 0.40 L - 0.07 L stays above zero up to L = 2.1 (0.07: both maintenance margins). **Why 4 for shares:** the venue's opening margins allow 6 on the dearest pair; at 4 the pairs may part by 17% all together.

The idle dollars earn nothing. Cash beside it: 1.21 bp a day.

## Three looks, each read once
1. **Gold, 2026-01-05 to 2026-09-30:** now.
2. **Gold, 2026-10-01 to 2027-01-20:** from 2027-01-20 (the lab's seal on Hyperliquid's payments ends that day). 111 days are too few alone (20% of PAYS at the rent), so the word is read on all the months since January 2026, and the new ones alone must be above cash.
3. **The six shares, 2026-11-21 to 2027-04-05:** from 2027-04-05. R517 and R518 read some of these pairs until 2026-11-20, so nothing before counts. A pair that opened later starts at its first common close, its share of the capital idle until then; one that closes ends at its last price.

**PAYS:** a net a day above cash even at twice the costs, t of the net against zero of 2.4 or more, and capital left above the maintenance margin at the worst instant (sold contract at the high of the candle, bought one at the low, the margin to keep growing with the price; harsher than any real instant). **NOT:** at or under cash, or the margin reached. **UNDECIDED:** the rest.

The error of the net a day is the square root of the sum of two squares: the distance between the two prices at entry and at exit (√2 times the standard deviation of the log of their ratio over the 4-hour closes, divided by the days), and the error of the mean daily payment difference (Newey-West, 14 days).

**Power** ([sizes without sign](results/design.txt)): the two gold prices part by 22 bp and the error is 0.94 bp a day on capital over 269 days. If the gap is the rent's 5.475% a year, the net is +2.7 bp a day (0.55 € on 2,000 €) and look 1 says PAYS 69% of the time; at 8%, 98%; at 3.65%, 29%; at zero, never. All the months together at look 2: 88%. For the shares, SNDK's 42 days give between 30% (the six move as one) and 99% (each alone) if the gap is the rent's 3.3% a year.

Shown beside, no word: each part (received, paid, prices, costs), by month, the largest month's share, costs twice.

## What follows
PAYS at look 1 buys nothing yet: look 2 adds months nobody has read. PAYS there, or on the shares, goes to the money gate, with the venue's failure limit (both legs on one venue, so all the capital is lost with it). NOT at look 1: the gold pair is closed at this design, the shares are still read.

## It failed because (written before)
1. Gold's buyers on xyz paid more than the rent in the year gold rose, and the gap closed or turned.
2. PAXG traded under its reference, so its buyers paid nothing.
3. The token drifted against gold while the pair was held.
4. SNDK, the one share pair looked at, paid the same on both sides (5.0% a year): in market hours io's buyers paid more than xyz's. If the others do the same, there is no rent to collect.
5. On shares, io's price rises above xyz's until the rent is paid in the price: what the rent gives, the exit takes.
6. An exchange changes m, or halts a contract and leaves one leg alone.

## What it cannot say
What a jump like April 2024 does to the main exchange's own mark (the contract did not exist); whether xyz or io settles a contract in a hurry, or the venue closes one leg by force (auto-deleveraging) and leaves the other alone; anything after Hyperliquid itself fails.

## Forecast
Family carry: 18 PASS of 40 decided, 45%. What lifts it: the rent is written in the formula. What lowers it: 1 and 2 above. **Look 1, gold PAYS: 0.45; NOT: 0.25. Look 2, gold PAYS: 0.40. Look 3, shares PAYS: 0.20.**

## Reproduce
`python scripts/run_one_account.py look 1`; [tests](../../tests/test_run_one_account.py); inputs by hash in [inputs.json](inputs.json), fetched from Hyperliquid's public interface (`python scripts/run_one_account.py fetch`), not republished. A second program written from this page alone gave the same amounts on SNDK: received 58.2 bp, paid 55.0, prices +11.4, costs 20, net -0.13 a day, error 0.72. A critic read page and program before the freeze: seven findings, all repaired.
