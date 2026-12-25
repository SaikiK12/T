# Prop firms: rules, economics, and fit with the lab's books

## What a ticket is worth, 2026-12-22 (M583, `scripts/prop_ticket.py`; the pages below were read that day unless a line says otherwise)
**Without an edge a ticket is at best a fair lottery ticket, and FTMO's buyers as a group get back at most 45 to 65 of every 100 they pay. The
lab has no confirmed edge that fits, so no ticket is recommended.** A critic redid the simulation with its own code (figures in the list).

| FTMO 2-Step, zero edge, 1% risk, 3:1 target, cost 3% of the risk | No reward refused | Each reward refused with a chance of 1 in 4 | 1 in 2 |
|---|---|---|---|
| Net per ticket of 89 € (10K account) | +118 € | +12 € | −37 € |
| Tickets that lose the whole fee | 80% | 85% | 90% |
| Net per ticket of 540 € (100K account) | +1,461 € | +420 € | −51 € |

- **The formula.** With theta = 2 × cost ÷ (reward ratio × risk), D the loss room and T the target, one phase is passed with probability
  (e^(theta D) − 1) ÷ (e^(theta (D+T)) − 1), which is D ÷ (D+T) at zero cost: 1/3 for FTMO's two phases. Once funded, the withdrawn profits
  add up to (1 − e^(−theta D)) ÷ theta, which is D at zero cost, **whatever the size of each withdrawal**; with a cost
  it is the best case, small and frequent withdrawals. So the ticket is worth P × split × D: at most 2.67% of the account, for a fee of 0.54 to 0.89%.
- **Two simulations.** Mine shortens the last target to what is missing: 28% passed, 20% paid at least once, 1.9% of the account in rewards. The
  critic's never shortens it: 25.5%, 18.6% and 1.8%.
- **What moves it:** the cost of a trade against its stop (at 10% of the risk the value falls to 0.88%), then the refusals. The size of
  the trades moves it little between 1 and 3% of risk.
- **An edge changes everything.** +0.10 R a trade before costs (27.5% winners at 3:1 instead of 25%; +0.07 R after) gives 45% passed, 36% paid and 5.4% of the account.
- **The firm amplifies an edge, it does not make one.** The 2-Step has no time limit and its floor is fixed, so for a slow book of Sharpe S after costs
  and yearly volatility v the ticket depends only on lambda = 2S ÷ v. One phase is passed with probability (1 − e^(−lambda D)) ÷ (1 − e^(−lambda (D+T))),
  and a funded account pays 80% × (e^(lambda D) − 1) ÷ lambda before it is lost, which it always ends up being. Daily steps
  (`walk` in the script) give the same chances of passing and slightly higher rewards, in brackets (profits waiting for the next reward serve as a
  cushion, and a daily look misses some losses):

  | Sharpe, volatility | Passed | Years in the phases | Rewards of one ticket over its whole life, % of the account |
  |---|---|---|---|
  | 0.1, 10% | 38% | 1.3 (1.4) | 3.4 (3.7) |
  | 0.3, 10% | 49% | 1.3 (1.4) | 5.4 (6.4) |
  | 0.5, 10% | 59% | 1.2 (1.4) | 8.2 (10.5) |

  So with a modest edge (Sharpe 0.3, 10%), an 89 € ticket for 10K returns about 540 to 640 € on average over its whole life, some three years, if the firm
  pays everything; half the tickets are lost before any reward, and the funded account is lost one day (after one to two years on average). The same edge on
  2,000 € of one's own makes 60 € a year, without that end. One reward in two refused roughly halves the first figure. **The missing piece is the edge, not the firm.**
- **Against the world.** FTMO reports 7,100 to 7,500 rewards a month; its 2025 report counts 1.27 million paid orders a year (third party): about
  0.07 reward an order, where the model gives 0.7. Its mean 2-Step reward is 5.6 to 6.8% of the account, against 2.7 in the model. So a real
  order returns roughly a fifth to a quarter of the model's value (a rough figure: it mixes products and years). From the filed Czech accounts, a
  [third party](https://propfirmpal.com/blogs/how-do-prop-firms-make-money) finds about 45, 55 and 65 of rewards and payout costs per 100 of fees in
  2023, 2024 and 2025, as an upper limit. That is the group's loss, not one buyer's.
- **The model leaves out:** gaps through the stop, the rule on trading like one's usual size, weekends, tax, the time spent.

**FTMO's own pages** ([comparison](https://ftmo.com/en/comparison-table/), [forbidden practices](https://ftmo.com/en/forbidden-trading-practices/),
[referral](https://ftmo.com/en/referral-program/), FAQ, [symbols](https://ftmo.com/en/symbols/)):

| | 2-Step | 1-Step | Instant |
|---|---|---|---|
| Fee, 10K account | 89 €, back with the first reward | from 79 €, kept | from 169 €, kept |
| Target | 10% then 5% | 10% | none |
| Loss limit | 5% a day, **10% fixed** | 3% a day, 10% trailing at the close | 3% a day, trailing intraday |
| Share, consistency | 80% (90% after the scaling plan or the premium programme), none | 90%, best day at most 50% | 90%, 30% |

- 2-Step fees and mean rewards by size: 10K 89 € and 680 €; 25K 250 and 1,431; 50K 345 and 2,805; 100K 540 (439 on offer) and 5,957; 200K 1,080
  and 12,234. Rewards from the 14th day after the first trade; France is not on the excluded list; robots are allowed.
- **Swing type (2-Step only):** positions over news and weekends allowed, leverage 1:30.
- **Forbidden:** "overleveraging, overexposure, one-sided bets, account rolling", gap trading, opposite trades across accounts, sizes far from one's
  usual ones. Buying tickets in series to gamble falls under these words, and the reward can be refused.
- **Costs shown live:** EURUSD spread 0.2 pip + 5 USD a lot; US500 0.6 point; gold 0.39 USD + 0.0014%; bitcoin 0.065% + 30% a year of swap;
  a night in EURUSD costs 0.79 bp long and pays 0.02 short; gold costs 2.1 long and 1.2 short; US500 2.5 long, about 0 short: a slow long book
  pays about 9% a year of its size in index swaps.

**Free or cheaper ways in:**
- **FundedNext's free competition** ([rules](https://help.fundednext.com/en/articles/7971355-what-are-the-rules-for-the-fundednext-traders-competition)):
  first 14 days of each month, 100K of play money, 5% a day and 10% in all, by hand only, 5 trades on 5 different days at least, highest profit wins. 150 winners a
  month: cash for three (5,000, 2,000, 1,000 USD), small Instant accounts for the others (third-party prize table). The top three of the month-long
  rounds of October and November 2025 made 165% to 254%. Entrants and the 100th score: not found.
- **The5ers' weekly contest** ([page](https://the5ers.com/trading-competition/)): free, 10K, one position at a time, 5% and 10%, no robot. The prizes are
  challenge tickets (60K, 20K, 10K, seven of 5K), ten bootcamp entries and 5 USD credits; 3,565 were already in for 23 December, 20,000 at most.
  My estimate of the prizes is about 2,000 USD in all: well under 1 € an entrant.
- FTMO's Free Trial: 14 days, as many as wanted, pays nothing. It is the free way to rehearse.
- **Discounts:** FTMO referral, 20% for both sides until 31 January 2027 or 500,000 vouchers (10K to 100K, Standard type only); The5ers WINTER20 on 50K.
- "Pay after you pass" is not free (Crypto Fund Trader's Break: 70 to 200 USD first, 138 to 328 after; scout, not re-read).

**Corrections to the page below:** Lim's 29 of 31 contracts is measured against a benchmark with skill, not at zero edge, and his 30% is with a time
limit (scout's reading). `lab/propfirm.py`'s `cft_1phase` preset is out of date.

**A slow book does not survive there (PROP2, M586, `scripts/measure_swap_drag.py`, 2026-12-22):**
- FTMO keeps a markup on every night, on both sides of a trade: 1.0 to 2.8% of the position a year on currencies, 4.5% on US indices, 5.9% on gold (its swap table of
  that day; a single day). Divided by each market's volatility, a position held all year loses 0.11 to 0.40 of Sharpe, 0.22 on average (oil left out: its
  quoted swap, about 100% a year on one side, is off the scale).
- A trend book holds many markets at once, so it pays about three times that. The best-known public trend factor (AQR, 58 futures markets, before the firm's
  costs) has a Sharpe of 0.41 since 2013 (t 1.5) and 1.28 before. **After FTMO's nights: −0.27 since 2013.**
- So only trades closed before the night can pay there. Their cost is small: about 0.8 bp for a round trip on US500, 1.4 on gold, 0.7 on EURUSD (1.2 if its
  5 $ a lot is charged at each fill), or 0.12 to 0.24 of Sharpe
  for one trade a day. That is where an edge would have to be, and the lab's same-day tests on indices are weak so far (R528: +0.78 bp a day after 1 bp of
  cost, t 0.8). **PROP3 (R572) is answered: no.** A published same-day trend on US
  indices earned 4.7 bp a day until its paper and loses 3.3 since; on the DAX and FTSE it makes nothing ([FINDINGS](../../experiments/noise_area_v1/FINDINGS.md)). **So no ticket
  today: no confirmed edge fits the rules.** `replay` in the script plays a ticket with a book's own daily results, for the next candidate.

**The first book worth trying on a ticket (PROP4, M592, `scripts/measure_trend_ticket.py`, 2026-12-22):** R573's trend on Bitcoin and Ether, which passed on the years before 2020, played in FTMO's
2-Step, Swing type, with the costs of its own page (0.065% of the volume a fill, 30% a year on what is held, long or short, leverage 1:1; 2 bp of spread and steps of 0.01 contract assumed). On 2020 to
September 2026, all seen, the full-size book keeps 2.7 bp a day there (1.4 since 2022) against 3.6 on a perp (2.6).
- **At full size the 5% a day kills the ticket** (nine such days in 6.7 years, open losses counted, −8% at worst): one ticket in seven or eight sees a reward, for about nothing. On daily closes the same ticket
  looked passed six times in ten.
- **At half size** (8% of the account in coins on average) no day comes near −5%; the 10% floor ends most accounts. 89 € for a 10K account (the Standard type's price, assumed the same), 3,000 made-up lives of six
  years, on the days since 2022 (on all days since 2020 in brackets):

  | What is left of the seen gain | A reward at least once | Wait, for those | Worth if all is paid | One reward in two refused, account goes on | One in two refused, and a refusal closes the account |
  |---|---|---|---|---|---|
  | all | 51% (75) | 2.3 years | +524 € (+1,296) | +237 € (+635) | −19 € (+22) |
  | half | 37% (50) | 2.3 | **+280 € (+545)** | **+109 € (+247)** | **−37 € (−18)** |
  | nothing | 26% (27) | 2.2 | +121 € (+157) | +25 € (+43) | −54 € (−51) |

- **Even with no edge the ticket is worth something if everything is paid:** gains are taken out, losses stop at the floor. The edge adds 160 to 400 € to that. What decides is whether the firm pays: with refusals
  that close the account, no line is worth it.
- **A larger ticket scales it:** 540 € for 100K, same odds, about ten times the sums, and at best one chance in two of getting nothing back.
- **What this is not:** a yield. At half the edge, half to two thirds of the tickets give nothing, those that pay take two years, and a tenth of the tickets makes half of the money. A cut to four years of life takes 40% off.
  The seen days never show the book long on a crash like 12 March 2020: at its largest size it would lose the account that day. The size was picked on these same days.
- **Two orders a day, every day, by hand or by robot** (allowed there). No ticket before the paper lane (R574) and the owner's word on the money gate.
- A Haiku critic found the first version wrong (sizes rounded before being halved, which doubled a losing short in March 2020) and got these figures with its own code to within 5%.

## Propr, a challenge on Hyperliquid's contracts (PROPR1, 2026-12-25; its [rules](https://www.propr.xyz/rules), [funded terms](https://www.propr.xyz/funded-terms), [markets](https://www.propr.xyz/universe) and [figures](https://www.propr.xyz/transparency) read that day)
**The first firm whose rules fit a slow robot, and still no ticket: with half of the week-end book's seen gain, every ticket tried loses money on average.**

- **What it sells:** simulated accounts of 5,000 to 200,000 dollars, 80% of the gains paid in USDC on demand from 20 dollars. One phase of 10% (Classic, fee 275 dollars for 25,000: 3% a day from the balance at 00:00 UTC,
  6% in all, fixed; Max, 438 dollars without a daily limit: 5% in all). No clock, no least number of days, robots, nights and week-ends allowed, no charge for the night beyond the contract's funding. France is not on its list of excluded
  countries. Every payment puts the balance back at its start.
- **106 markets, 36 of them shares** of trade.xyz, 4x leverage, 10,000 to 1,000,000 dollars at most on one contract, 3.0 or 0.9 bp a side; Nasdaq, S&P 500, gold and oil at 0.1 bp a side on Max. No idea of the lab on those four
  had a gain before costs that a lower fee would free: R464 (week-end moves) +2.7 bp with an error of 9.5, R572 (same-day trend) −3.3 bp a day since its paper.
- **What stands against it:** no regulator, a company of the British Virgin Islands; payments "discretionary" by contract (clause 5.3); rule 12 bars "non-replicable or high-risk strategies"; opposite trades with an outside account are
  barred, and so is buying tickets in series; the firm itself writes that it gains when a trader it does not copy loses. Its own figures: 7.80 million dollars of fees, 5.30 million paid out (68 for 100), 16% of paid challenges passed. Two outside
  examinations traced its payments on the chain ([one](https://theindustryspread.com/propr-review-payouts-verify-onchain-positions-simulated/), [the other](https://roya-trading.com/prop-firms/propr/), which also reports a payment refused after an interview).
- **The week-end book on a ticket of 25,000** (`experiments/xyzwinter_v1/results/ticket.py`; 36 week-ends already read, 22 contracts, the firm's fees and the measured books, a year, worst points inside the four hours counted as a bound):

  | Ticket, size of the book | All of the seen gain is kept | Half of it | Half, or one reward in two refused and the account closed |
  |---|---|---|---|
  | Classic, 275 dollars, 2x | +404 | −245 | −266, −173 |
  | Max without a daily limit, 438 dollars, 4x, one contract at most 0.3x | +1,430 | −273 | −395, −230 |
  | The same, one contract at most 0.5x | +1,874 | −125 | −365, −228 |

  Means in dollars after the fee. At half of the gain the middle ticket loses its whole fee. A Sonnet critic wrote the Max case again and found +1,419 and −275; asking for a reward at 5% rather than 0.5% turns the refused case into +153.
- **R573's trend there** (the trend script with 5.5 bp a fill and 10% a year of funding, seen days since 2022, my own run, no critic): at half size and half of the gain, +50 to +220 dollars a one-phase ticket over four years if everything is paid, a loss if one
  reward in two is refused and closes the account.
- **The formula, for any book without a clock:** with S the Sharpe after costs, v the yearly volatility, k = 2S ÷ v, D the loss room, T the target: passed = (1 − e^(−kD)) ÷ (1 − e^(−k(D+T))), rewards of a whole life = 80% × (e^(kD) − 1) ÷ k. On Classic a
  book of Sharpe 1 and 10% passes 73 times in 100 and returns 6.8% of the account over its life for a fee of 1.1%; the same book on 2,000 € of one's own makes 200 € a year.
- **When it reopens:** R530 (week-end book) or R574 (trend) passes. Then the firm's free trial first (its fills against the lab's), one ticket at most, the owner's act and word.

## The page of 2026-10-20

A subagent researched this on 2026-10-20. It did not touch the repository. It ran small stylized simulations in the
scratchpad: daily steps, normal, skewed and fat-tailed returns, no intraday path.

- **O** means the firm's own page, read that day.
- **3P** means a review or affiliate site. Several 3P sources are affiliates or rival firms.
- Most firm sites blocked the agent (Apex, Breakout, E8, FundingPips and TPT returned 403, 404 or 503).
- **Every 3P cell must be checked on the firm's own site before any fee is paid.** The fee is real money: the owner
  pays it, and only after `docs/GATES.md`.

## Firms (100K account unless noted)

| Firm / product | Fee | Target | Daily / max drawdown | Days / consistency | Split | Notes |
|---|---|---|---|---|---|---|
| [HyroTrader](https://www.hyrotrader.com/) 2-Step (O) | $579, refunded at first payout | 10% + 5% | 5% of day-start equity (00:00 UTC) / 10%; FAQ says static, one 3P says trailing | 5+5 days; no day over 40% of target | 80-90% | Crypto perps (700+), all demo. Own API bots allowed. Banned: martingale, cross-account hedging, copy trading, HFT. Coins under $100M cap limited to 5% of balance. Closes after 30 idle days |
| HyroTrader 1-Step / Zero (O) | $749 / $949 | 10% | 4%/6% and 3%/5% | 5 days / 1 day; 40% day, 50% trade | 80-90% / 80% | Zero's fee is not refunded |
| [Breakout (Kraken)](https://cryptoslate.com/prop-firms/breakout-review/) 1-Step (3P) | $330-800 | 9-12% | 3% (balance at 00:30 UTC) / static 3-6% | none | 80% (90% for +20% fee) | Costs 0.04% per side plus 0.033%/day swap. 5x BTC/ETH, 2x alts, 62 pairs. Firm may internalize orders. Kraken owns it since 2025-09 |
| Bitfunded (3P, a rival's blog) | $799 | 8% + 5% | 5% / 8-10% end-of-day trailing | 5 days | 80-90% | 1:5, bots allowed. Payouts not verifiable on-chain |
| [Topstep](https://help.topstep.com/en/articles/8284204-what-is-the-maximum-loss-limit) Combine 50K (O) | $49/mo + $149, or $85-95/mo with no activation fee (the sales page and the help page differ) | $3k | $2k loss limit trailing the end-of-day balance but enforced intraday; locks at start; **resets to $0 after the first payout** | best day at most 55% of target | 90%; each request at most 50% of the balance and $2k (50K Standard; $3k on the Consistency path), after 5 winning days of $150+ | Futures. Bots allowed with conditions; no HFT, no VPS. Flat by 3:10 pm CT |
| Apex (3P, rules changed 2026-03-01) | $249-490 one-time | $3k | $2k trailing; daily $1k | 50% at payout | first payout capped $1.5k; 6 payouts max | Automation and hedging banned |
| [FTMO](https://ftmo.com/en/trading-objectives/) 2-Step (O) | about EUR 540 (3P), refunded | 10% + 5% | 5% (00:00 CET) / 10% static | 4 days | 80% | CFDs incl. crypto. EAs allowed. News and weekend limits only on funded Standard; Swing exempt |
| FTMO 1-Step (O) | not refunded | 10% | 3% / 10% end-of-day trailing | best day at most 50% of profit (from 2026-10-12); delays the pass rather than failing it | | |
| [The5ers](https://the5ers.com/high-stakes/) (O) | $249 1-step | 10% + 5% / 10% | 5%/10% (2-step); 3%/6% (1-step) | 3 profitable days | 80-100% | 1:100 |
| MyFundedFutures, Tradeify, Take Profit Trader, FundedNext, E8, FundingPips | various | | | | | Low-confidence data. FundingPips changed payout rules at least 5 times in June-Sept 2026 |

**Closed or troubled firms:**
- MyFundedFX's prop arm shut in 2026-02.
- OANDA Prop Trader was removed in 2026.
- FundingTicks wound down in 2026-01.
- SurgeTrader closed in 2024-05.
- The Funded Trader paused in 2024-03.
- Finance Magnates estimates [80-100 firms closed](https://datalab.financemagnates.com/market-insights/tracked-prop-firm-crypto-payouts-doubled-to-115m-in-q1-2026)
  between 2024 and Q1 2026.

## Economics
- **Firm-stated pass and payout rates:**
  - Topstep 2025: 16.8% of Combines passed, 33.3% of funded traders were paid, 0.71% reached Live.
  - FPFX Tech (300k accounts): 14% pass and 7% paid.
  - Take Profit Trader 2025: 36% of tests passed.
- **How firms earn:**
  - Mostly from challenge fees on simulated accounts (HyroTrader says so; Breakout's terms say it earns when traders
    fail and rebuy).
  - A consistent winner is a cost to them. That is what payout caps, consistency tests and "risk model" reviews are for.
- **Working papers (2026, not peer-reviewed; SSRN pages seen only as snippets):**
  - [Hall, arXiv 2609.14859](https://arxiv.org/abs/2609.14859): sizing alone passes about 40%, against a measured 16.8%,
    and no setup broke even.
  - Lim: zero-edge two-step pass is about 30%, and 29 of 31 contracts have negative expected value.

## What the rules reward
- **A zero-edge pass is a coin flip set by the rules.**
  - The pass probability per phase is D / (D + T): the drawdown room divided by drawdown plus target. It does not depend
    on volatility.
  - FTMO 2-step: 10/20 x 10/15 = 33%. The agent's simulation gives 32%, R202 gives 28-32%, and Lim gives 30%.
  - **So a pass says nothing about skill.**
- **Size.** Pass probability is flat near the best daily volatility: about 0.5-1% of the account for a 10% static
  drawdown, and 0.5-0.75% for 5%.
- **FTMO 2-step pass probability at the best size, by annual Sharpe:** 32% at 0, 64% at 1, 89% at 2, 98% at 3.
  - Flow book A (+22 bp/day, Sharpe about 1, about 4% daily vol at size 1) would run at size 0.12-0.25, as R202 found.
- **Skew matters.** At Sharpe 2:
  - negative skew cuts the pass from 84% to 68%;
  - positive skew lifts it to 87%.
  - A 40% best-day rule costs 7-11 points for lumpy books at 1.5% daily vol.
- **Traps:**
  - Intraday trailing drawdown punishes unrealized peaks.
  - Topstep's floor resets to $0 after the first payout, so the funded cushion vanishes.
  - Some firms switch from end-of-day to intraday trailing in the funded stage.
  - Changing size between stages is treated as gambling.

## Fit with the lab's books
- **Flow book A** (unconfirmed) fits HyroTrader and Breakout, with three things to check:
  - Its holdout gross is about 68% BEAT and LAB: small caps that hit HyroTrader's 5% cap.
  - Breakout's 4 bp per side and 3.3 bp a day of swap are in the `breakout_pro` preset since 2026-10-21; book A
    has not been re-run with them.
  - Bitfunded's end-of-day trailing floor fails a book with a 20-47% drawdown.
- **top_vs_crowd:** a hypothesis only. Its MEXC replay is about zero.
- **Carry:** cannot reach a 10% target, and it needs a spot leg.
- **Costs decide the fit, as on exchanges** (`docs/VENUE_STRUCTURE.md`). Breakout's 4 bp per side, before its
  spread, is half of MEXC's 8 bp API taker fee, and about twice the median cost of a $1k order on Lighter's
  liquid books, which charge no fee. A rule that turns over daily or faster has to clear the firm's cost, not
  the exchange's.
- **Cross-asset trend (forex, indices) on FTMO or The5ers CFDs:** fits the rules (EAs allowed, no time limit) but takes
  months to reach 10% at low drift.
- **Overnight index drift:** impossible at futures firms, which require being flat by the close.

## How much edge a challenge needs (synthetic map, M211 first pass, 2026-10-20)
`scripts/prop_edge_map.py` writes `experiments/propsim_v1/edge_map.csv`. It is a model with no market data, so it is
not a trial and has no registry row.
- **Setup:** a 20-year synthetic daily stream (1% daily vol at size 1, normal or Student t4) at each annual Sharpe from
  -1 to 3. It runs through each `lab/propfirm` preset, at the size with the best expected value (or break-even fee where
  the fee is unknown). Challenge horizon 365 days, then 180 funded days.

| Annual Sharpe | -1 | -0.5 | 0 | 0.5 | 1 | 2 | 3 |
|---|---|---|---|---|---|---|---|
| HyroTrader 2-step, paid (normal) | 6% | 11% | 24% | 41% | 59% | 68% | 83% |
| HyroTrader 2-step, EV USD (normal / t4) | -147 / -363 | +366 / -32 | +1,538 / +855 | +3,975 / +2,839 | +7,337 / +6,076 | +16,811 / +14,442 | +30,464 / +22,620 |
| FTMO 2-step, paid (normal) | 7% | 13% | 21% | 31% | 58% | 69% | 84% |
| FTMO 2-step, EV USD (normal / t4) | -66 / -83 | +649 / +404 | +1,928 / +1,361 | +4,114 / +3,306 | +7,366 / +6,557 | +18,166 / +14,383 | +31,709 / +23,019 |
| Topstep 50K, paid (normal) | 7% | 7% | 13% | 12% | 20% | 23% | 53% |
| Topstep 50K, EV USD (normal / t4) | +50 / +31 | +149 / +94 | +254 / +200 | +414 / +379 | +734 / +700 | +1,670 / +1,908 | +3,620 / +4,185 |

Breakout Pro and CFT have no captured fee, so only their break-even fee is in the CSV: at Sharpe 0 it is about USD 1,100
(Breakout) and 2,500 (CFT); at Sharpe 1 it is 4,400 and 8,500.

The table is the historical 2026-10-20 synthetic map. Its Topstep rows use a fixed 14-day approximation of the 50K XFA
Standard payout condition, so they are **not** results from the event-based preset added below. The source policy was
rechecked on 2026-10-23 against Topstep's [payout policy](https://help.topstep.com/en/articles/8284233-topstep-payout-policy)
and [maximum-loss-limit rule](https://help.topstep.com/en/articles/8284204-what-is-the-maximum-loss-limit):
- Each request is at most 50% of the balance and USD 2,000, applied before the 90% split. The minimum gross request is
  USD 125.
- After the first payout, a request needs new profit since the last successful payout. The loss limit moves to the
  starting balance.
- The policy requires 5 winning days of USD 150+ before each request; the table approximates this as a 14-day cycle.
- The eligibility rules (new profit since the last payout, the USD 125 minimum) came from Codex's review (PR #24). The
  map was rerun with them.

On 2026-10-23, `lab/propfirm.py` added a separate `topstep_50k_xfa_standard` funded-stage preset with an event-based five-winning-day eligibility check and a $150 minimum qualifying day. Synthetic unit tests cover nonconsecutive days, request-day exclusion, the post-payout floor, and the payout minimum. This improves rule mechanics; **M211's edge map has not been rerun**, the historical values above remain untouched, and no new prop-firm simulation result is claimed. The preset models the baseline no-DLL $2,000 cap and default 90/10 split; it does not model Combine evaluation, scaling-plan contract limits, DLL-at-checkout, or the legacy dashboard cohort's first-lifetime-payout exception.

What the rules do to the map:
- **The eligibility rules cut Topstep's EV by 8-56%.**
  - At Sharpe 1, EV is USD 734 (normal) and 700 (t4). Before the eligibility fix it was 801 and 912.
  - A cushion can no longer be paid out after a losing cycle.
- **The best size is not well determined.**
  - At Sharpe 0.5 and below, the EV-best size is 1.5-3x (about 1.5-3% daily vol). There the contract's option value
    dominates.
  - From Sharpe 1 up it falls to 1-2x, with about 20-57% paid.
  - Gaps between neighbouring sizes are often within simulation noise.
- **Earlier runs, for comparison (EV at Sharpe 1, normal / t4):**
  - No payout rules: EV-best size 0.5x at Sharpe 1-3, USD 1,247 (normal).
  - Cap and floor only (cap after the split): 822 / 908.
  - 50% share, cap before the split: 801 / 912.
  - Plus eligibility: 734 / 700.
- **Payout rules still reward size at low Sharpe.** For a trader without an edge, a large size is worth more than a
  moderate one, and most such accounts blow up within weeks. That is one more reason a pass says little about skill.

**Reading:**
- **The model is too kind to the trader.** At the 100K firms it breaks even between Sharpe -1 and -0.5; at Topstep it
  stays positive even at -1. So even a losing trader looks profitable.
  - It assumes no trading costs, every payout honoured, i.i.d. days, one fee per attempt and the best size, chosen
    with hindsight.
  - Most rule features listed below are not modelled yet: consistency in the funded stage, intraday breaches,
    recurring monthly fees and resets. Payout caps and the post-payout floor are modelled for Topstep only.
  - The positive EV at negative Sharpe is the option in the contract: the loss is capped at the fee, while variance can
    still reach a payout. At negative Sharpe the best size is large (1.5-2x), which is that option being priced.
- **The paid rates firms publish sit at the model's Sharpe -1 to 0.**
  - Topstep: 16.8% pass x 33% paid is about 5.6% of Combines. FPFX: 7%.
  - Typical buyers therefore trade like a Sharpe -1 book *after* everything this model leaves out. The firms' own
    numbers, not this map, say what the average attempt is worth.
- **What the map does say:**
  - The chance of being paid roughly doubles from Sharpe 0 to Sharpe 1 (HyroTrader 24% to 59%, FTMO 21% to 58%).
  - At Sharpe 1, the modelled EV per 100K attempt is about USD 7k. That is an upper bound, not a forecast.
  - Fat tails (t4) cut EV by 11-44% at the 100K firms for Sharpe 0-3; Topstep's small account barely moves.
- **The constraint is having the edge, not the firm.** A book with Sharpe ≥ 1 *after* costs, confirmed on unseen data,
  is the entry ticket. The lab has none confirmed: flow book A is unconfirmed (holdout t 1.22).
- **Trading costs inside the firm** (`scripts/prop_cost_map.py`, `experiments/propsim_v1/cost_map.csv`, 2026-10-21).
  Same synthetic streams (daily volatility 1% at scale 1). Each firm is charged a cost per side of 0-8 bp at 0.1-2 sides
  a day, with and without a 3.3 bp/day swap. Only Breakout's cost and swap are its own (third-party figures); for
  HyroTrader and FTMO they are scenarios.
  - What matters is cost per side times sides per day: 2 bp at 2 sides a day costs as much as 8 bp at half a side.
  - **Breakout at gross Sharpe 1:** the break-even fee is about $4.0k with no costs. The swap alone takes it to $2.1k.
    Adding its 4 bp per side leaves $0.9k at one side a day and $0.3k at two.
  - **HyroTrader and FTMO at gross Sharpe 1:** EV per attempt falls from about $7.4k to about $3k at 2 bp per side
    and 2 sides a day. It turns negative at 8 bp and 2 sides a day.
  - **At gross Sharpe 2** every firm keeps a positive value up to about 4 bp per side at 2 sides a day.
  - **Reading:** inside a firm, a daily-turnover book needs a gross Sharpe of about 2, or a firm without swap and with
    costs near 2 bp per side. Slow books (carry-like, 0.1 side a day) barely notice costs, but they cannot reach a 10%
    target in time (see Carry above).

## Simulations to run (queue M211)
`lab/propfirm.py` needs these rule features first:
- Breakout's balance-based daily loss reset at 00:30 UTC;
- a per-side cost plus daily swap (in since 2026-10-21: `Rules.cost_side` and `swap_day`, charged by `evaluate()`
  when it is given the book's turnover or exposure, so r is gross);
- hourly paths, so intraday breaches show;
- Topstep's intraday enforcement of the end-of-day trailing floor (its post-payout reset, 50% share, per-request cap,
  and event-based five-winning-day XFA payout rule are implemented and unit tested; the historical M211 map above has
  not been rerun under the newer event-based rule);
- FTMO 1-Step's delaying consistency rule;
- a funded-stage consistency rule;
- 30-day inactivity expiry;
- the low-cap exposure cap;
- a haircut for payouts that never arrive, calibrated to 7% of accounts paid (`payout_deny` exists; it is not
  calibrated yet).

Then, ranked:
1. HyroTrader 2-Step and 1-Step x flow book A (size 0.15-0.25), at 2x and 3x costs.
2. Breakout 10K x flow book A and top_vs_crowd.
3. FTMO Swing x cross-asset trend.
4. Topstep 50K x an intraday-flat micro-futures book.
5. Bitfunded as a stress test of end-of-day trailing.

**Never do these:**
- martingale or size escalation to pass;
- cross-account hedges or copy trading;
- VPNs or VPSs to get around rules;
- "instant funded" shortcuts;
- firms without verifiable payouts or that change rules mid-account.
