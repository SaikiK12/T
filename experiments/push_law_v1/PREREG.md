# PREREG: `push_law_v1` (R1451). Is the push a law or a season, and is it paid only when other coins move with it?

- **Registry id:** R1451. **Family:** micro. **Method:** M671 (parents M669, M668; rounds R1449, R1450).
- **Written:** 2026-12-31 (UTC). Never edited after the freeze. **Trials:** 2 (the rule elsewhere; company against alone). One read.
- **Owner:** « Ok bah vas-y fais tout ça »; « tu profites du compute de GitHub… tu pourrais l'utiliser à donf » (31 December).

**In plain words.** [R1449](../catch_push_v1/FINDINGS.md)'s robot waits 8% away once a coin has moved 3% within the hour, and leaves four hours after. It was chosen on ten months of one venue; on 82 fresh days its gain halved, all of it from November. Here the same robot, untouched, on Binance from January 2021 to October 2025: every contract, dead ones included. And one question that others raised.

## Read before writing
- [AlgoLab, 17 December 2026](https://algolab.co.kr/backtest-crypto-crash-limit-buy) (Korean, read whole; its depth and holding time are not given): purchases waiting far under the price on Binance, 2020 to 16 December 2026, 5,770 trades, dead coins included. A trade earned 3.69% to 2024, **0.76% since 2025**, −0.03% on the last 329, after its rule was set. To 2024, 82% of its purchases came when many coins fell at once (+4.1%); since 2025, 84% are **one or two coins falling alone (+0.6%)**. On 10 October 2025 its account stood 52% under its top for some minutes.
- [Qiita, June 2026](https://qiita.com/tikeda123/items/8975139eb3ffcc0a7d5a): on BTC, ETH, SOL the gain sits in the kind of fall, not in the fall; rises are not given back.
- **So this is not blind** for purchases: someone read these years and told the result. It is blind for sales, for our level, delay and way out, and for our definition of company. The proof can only come from days nobody has seen.
- **Mechanism.** When many coins fall within minutes, sellers are being closed by force and do not choose their price: they pay whoever waits. A coin that falls alone usually has a reason.

## The rule (nothing free)
- **R1449's order:** a coin trades 3% beyond the last price of the hour before; three seconds later an order stands at 8%, unless the price is already beyond; served if takers trade 700 dollars or more beyond it before the hour ends; out at the coin's last price four hours after that hour. 2,000 dollars, 40 lines of 50, one a coin. **Cost: 22 bp in and out**, the mean measured in Hyperliquid's books ([R1450](../push_exit_v1/FINDINGS.md)).
- **In company:** the same order, left only once **two other coins** have gone beyond their own 8% in the same hour on the same side; it stands three seconds after the later of the two events. Known at the time. Two, because the source's lonely falls are of « one or two » coins.
- **Alone:** R1449's orders reached while fewer than two others had been.
- **Data:** [data.binance.vision](https://data.binance.vision), USDT perpetuals, hourly candles to find the hours, then every trade of those hours. Left out: the six names the lab keeps unread, indices, currencies. The first hour of each month has no price before it.
- **Days:** 1 January 2021 to 31 October 2025, before the first day that chose the rule. More than 2% of the coin-days, or of the contract-months between a contract's first and last, missing: no word.

## The words (once, `read`)
1. **The rule**, and 2. **in company**, as an account, by days: **PAYS** when t is 2 or more and both halves are above zero; **LOSES** at zero or less; else **UNDECIDED**.
3. **Company:** mean gain of its orders less that of the lonely ones, all orders of a day as one draw. Counted twice: against every order reached alone, and against those whose hour never had two other coins (a critic: the first two coins of a crash are « alone » by construction, and lose if it goes on). The nearer to zero of the two t decides: **BETTER** at 2, **WORSE** at −2, else **NOT SHOWN**.
4. **A SISTER PAGE** is written for Hyperliquid, January to March 2027, before any of those days is opened, only if company PAYS, is BETTER, and its last 365 days are above zero. Otherwise R1449 goes on alone and no other variation of it is tried on these years.
- In every case R1449's second look stays as frozen, and its chance is written again from what is read here.
- Printed beside: costs of 12 and 36, purchases, sales, by year, months, without the five best coins, ten lines of 200. Then `beside`: both arms on Hyperliquid's own days, already read, without a word.
- GitHub: `claude-heavy.yml`, `run_push_law`, `month` 0 to 57 and `week` 0 to 56.

## Seen first
Counts: 22,292 pushes of 8% on 177 coins that are still listed, 144 hours with twenty coins or more. The program on December 2025, a month outside the window: its orders are Hyperliquid's (figures in `results/pilot.txt`).

## Power and forecast
A day's deviation of about 20 euros over 1,765 days: a true gain of 2 euros a day gives t 4, of 1 gives 2. The rule PAYS 0.65 (F1236). In company PAYS 0.70 (F1237). BETTER 0.60 (F1238). A SISTER PAGE 0.42 (F1239).

## Blind zones
1. Binance is closed to the French and refuses orders too far from its mark: this measures a mechanism, not an account there. 2. The worst minute inside a day is not seen: the source's 52% says it can be terrible, so no leverage may ever be drawn from these figures. 3. Funding of four hours is left out. 4. Nobody was in the queue: 700 dollars beyond are asked. 5. On a crash day forty lines take the first forty coins, and the company arm later ones: « company pays, the rule does not » may come from that order, which is part of the policy and not a proof of why. 6. The last price of a contract being removed may be one nobody could sell at.
