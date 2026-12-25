# LETF1: the push at Seoul's close, after the rule that made it was changed (R1410)

- **Registry id:** R1410. **Family:** flow. **Method:** M635 (parents M523, M565; rounds R468, R528, R532, R1405).
- **Date:** 2026-12-25, before any price of 3 August or later is read for this question. **Trials:** 1.

## Question
A fund that pays L times a share's day must trade A·(L² − L)·r at the close: A its assets, r the day's move. Buyers after a rise, sellers after a fall, for long and inverse funds alike. Yinhong Zhao (Princeton, "Preying on Leveraged ETFs", [arXiv 2608.03703](https://arxiv.org/abs/2608.03703), v4 of 29 August 2026; read for this page: mechanism, evidence, every empirical table, the managers' new rules; not the proofs) shows that in Seoul, from 27 May to 31 July 2026, the day's price went too far with the news of New York's night and gave 68 to 80% of it back by the next close, for Samsung and SK Hynix alone. **Does that return still pay from 3 August 2026, on contracts a French resident can trade?**

## Mechanism, and what changed
- Forced trade over what the close can absorb, by the paper's measures (May to July 2026): SK Hynix 22% of a day's value on average, 50% at the peak; loop gain (capital that must trade × price impact) 0.51; Samsung 0.25; eight United States shares 0.03 to 0.10, MicroStrategy 0.22, **and no return of the move in any of them**.
- **The payer's rule changed on 3 August.** Hong Kong's largest manager (two thirds of the forced capital on Hynix) may now pay between 1.1 and 2 times, from 3 August; Seoul's regulator asked on 28 July that the trades be spread over the day (paper, notes 4, 5 and 31). The Hong Kong fund held 10.8 billion dollars on 31 May ([exchange's page](https://ifp.hkex.com.hk/fund-repository/fund/BWT200)) and about 2 billion euros on 9 December ([Trackinsight](https://www.trackinsight.com/en/fund/07709/characteristics)); both figures come from a search, not from the pages read in full: assumed.
- So the likely answer is no. The read costs an hour, the runner exists, and it says whether anything of the gain lives past that date. It cannot say which change ended it: the rule, the funds' size, the paper itself (5 August) and the calm after the crash all came together.

## What the lab knows
- M523 / R528 (S&P 500 futures, last hour, 2018 to 2026) and M565 / R532 (Bitcoin, Ether funds): NULL. The paper finds nothing there either.
- **These contracts' prices are not new to the lab.** R468 faded each contract's own night (April to 10 November): +88 bp to August, +9.5 from September. R1405 and R1406 read Korea's fund against the two shares, R1409 Samsung's payments. None of them split days by New York's night before, nor held through Seoul's day. R468's fall in September lowers the forecast.
- **June and July replayed here** ([`results/seen.txt`](results/seen.txt)): the paper's line, next day on last night's Nasdaq, −1.66 (t −2.6; the paper has −1.76, t −2.7, from Seoul's own prices). The rule below made +199 bp of the shares a day (t 2.9 over nine weeks), +100 without its three best days; a Korean share without a fund, Hyundai, −15.

## Rule
1. Contracts of trade.xyz on Hyperliquid: `SMSN`, `SKHX` (half each), `XYZ100` (Nasdaq 100) as news and hedge. Hourly candles with volume; a price is the last close at most three hours old.
2. **News** known on the morning of Seoul's day d: the Nasdaq contract from New York's 16:00 close before the previous Seoul day to the one before d.
3. **Bet** at 07:00 UTC of day d (16:00 in Seoul, the first hourly mark after the 15:30 close): against the news, full at 1%, in proportion below. For each dollar of shares sold, 1.6 of Nasdaq bought (the paper's same-day loading, 1.59). Closed at 07:00 UTC of the next Seoul day; payments counted. **1.6 is not a full hedge:** over the held day the pair moved about 3.5 times the Nasdaq in June and July (critic, in sample), so part of the result is the Nasdaq's own next day; the shares alone are printed beside it.
4. **Days:** 4 August to 9 November 2026 (last price used: 10 November 07:00 UTC; 12 November on belongs to R469). Shut: Seoul 17 August, 24 and 25 September, 5 and 9 October; New York 7 September.

## Costs
8 bp of the shares there and back for all legs at a full bet: fee 0.9 bp a side, half spreads at 5,000 dollars in the recorded books at 06:00 and 07:00 UTC from 17 November on (1.1 Samsung, 0.6 Hynix, 0.3 Nasdaq) give 7.3. **Assumed the same in August.** A bet kept from one day to the next would not pay them again: the cost is on the high side.

## Power ([`results/power.txt`](results/power.txt))
Blocks of five days of June and July drawn again: PAYS 90% if the whole gain lives, 41% with half, 17% with a quarter, 4% with none. GONE 51% with none, 22% with a quarter: **GONE does not prove zero.** If the days are half as wild, half the gain passes at 89%.

## Words
- **GONE** (read first): not above zero before costs. **PAYS:** after costs above zero, one chance in twenty, over calendar weeks. Else **UNDECIDED**.
- PAYS: a forward page on recorded quotes, after R469's and R479's reads. GONE: no gain before costs on these days, cause not identified; the gauge (forced trade over what the close absorbs) is kept to spot the next case. UNDECIDED: left, the gauge kept. **No money on any word.**

## Forecast
P(PAYS) 0.09: flow family 6%, lifted by the replay, lowered by the rule's change and by R468's autumn. P(GONE) 0.42. P(the paper's line still below zero) 0.62.

## It failed because (written before)
1. The rule changed and the funds shrank: nothing left to give back.
2. Traders read the same paper on 5 August and took it at the open.
3. Forty days of June and July were one crash; one draw of a fat tail.
4. The hedge ratio of July is wrong in autumn and adds noise.
5. One week carries the sum.

## Critic before the freeze (Sonnet, its own program from the words of this page)
June and July reproduced to the decimal (+198.6, t 2.93, Hyundai −14.5); calendar and look-ahead clean. Six repairs, all made: the odds drew the first and last days too rarely, "only the rule moved" was false, GONE said too much, the hedge's true ratio, the holidays, the registers.

## Seen before (`scripts/seen_rounds.py --pages leveraged closing`, `Samsung reversal`)
`docs/reviews/room_20261126c/letf_papers.md` (S&P 500 funds, before M523), the register's rows KETF1 and USLETF1, lessons on R528 and R532. No page on Korea's funds.
