# FINDINGS: R563 llm_replay_v1, I traded masked Binance perps July-September 2026 as if live — NULL

- **Frozen** 2026-12-17, PREREG sha256 `9447eef3…` (commit e1a1a8ea6). One amendment came before step 4's decision
  (`AMENDMENT_1.md`: a halted coin is not a card). It removed 11 cards on 11 of the 81 steps, so there are 475 calls of
  486 (`results/post_score.txt:68`). Steps 1-3 are unchanged.
- **Order of work:** 81 steps submitted, the order file pushed (38fbc3a96), then `python amend1.py score` run once.
  The output is `results/score.txt`, with tables `results/trades.csv` and `results/calls.csv`.
- **The post-score decomposition** (`post_score.py` → `results/post_score.txt`, extended after the critic) was written
  after the score. Every line in it is descriptive: none was a test in the PREREG.
- **What it answers:** does my reading of a coin's price, flow, open interest and funding, one decision a day, make
  money or predict direction on a window I had not seen? The answer is no, at a size this design can see.
- **The best estimate** of my hit on drift signs is about q 0.51 (below).

## Numbers (`results/score.txt`; R = the trade's stop distance; 1 R risks 1% of capital)
| line | value | source |
|---|---|---|
| orders, filled, calls, weeks | 72 orders, 44 filled (27 stop and 1 limit entries cancelled unfilled), 475 calls, 12 weeks | score.txt:1, post_score.txt:46 |
| H1 net R per filled trade at 1x | −0.011 (week SE 0.128, t −0.08, p 0.53, Holm 1.0) | score.txt:2 |
| H2 mirror X per order (exits as set at entry) | −0.021 R (p up 0.66, Holm 1.0; p down 0.34) | score.txt:3 |
| H3 calls mirror X (fixed exit, gross) | +0.009 R over 475 (week SE 0.033; p up 0.39, Holm 1.0; p down 0.61) | score.txt:4, post_score.txt:69 |
| net per day of capital | 1x −0.54 bp, 2x −1.57 bp, 3x −2.59 bp; −0.11 € a day on 2,000 € | score.txt:7 |
| months (capital %) | July −1.71, August +2.78, September −1.53; max drawdown −4.75%; the best month's share is undefined because the total is negative | score.txt:10 |
| trade shape | hit 0.41 (0.42 breaks even at these mean win and loss sizes), mean win +0.73 R, mean loss −0.52 R, skew +1.55, best +3.14 R, worst −1.04 R | score.txt:9, post_score.txt:51 |
| without the best trade | n 43, mean −0.084 R, skew +0.90 | post_score.txt:65 |
| exits | 31 at their time cap (30 at 120 h, 1 at 48 h), 11 at the stop or trail, 2 closed by hand | post_score.txt:49, orders.jsonl |
| my orders' gross against their mirror | mine +0.003 R, mirror +0.045 R | post_score.txt:66 |
| always long, always short on my orders (gross) | +0.146 R, −0.098 R; longs 0.56 of my orders | score.txt:11 |
| managed mirror X (descriptive) | −0.018 R | score.txt:6 |
| selection (my coin against the day's other cards, same order) | −0.071 R | score.txt:12 |
| momentum (7d) on my orders | +0.016 R; my direction = momentum's on 0.90 of orders | score.txt:6 |
| by style | trend n 71: net −0.00 R, X −0.02; revert n 1: net −0.19 R | score.txt:13 |
| calls by confidence | conf 1: n 412, X +0.022; conf 2: n 63, X −0.079 | score.txt:14 |
| learning slope | +0.0001 R per step | score.txt:15 |
| **verdicts** | **trading NULL; calls none** | score.txt:16 |

- **Decision: NULL** per the PREREG rule (PREREG.md:160-164).
  - H1 and H2 are 1.0 after Holm.
  - H2's lower tail is p 0.34, above 0.05, so not HARM.
  - H2's raw p is 0.66, above 0.10, so not LEAN and not COST-DEAD.
  - Calls: H3 is 1.0 after Holm and its lower tail is 0.61, so neither PREDICTS nor ANTI.
- **The leak reading rule** (PREREG.md:174-175) applies only to a PASS or a PREDICTS, so it is not triggered.
- **Costs are not what lost.** Between 1x and 2x a filled trade loses 0.020 R more, the fee and slippage step. Gross
  without management minus the 1x net is 0.015 R, which mixes fees, funding and my management
  (post_score.txt:67). The gross was already about zero.
- **Direction is what lost.** The mirror of my orders grossed +0.045 R against my +0.003 R.
- **Funding is not multiplied at 2x and 3x** (PREREG.md:168), so those lines scale fees and slippage only.

## Read before the headline: by week, and the largest unit
- **By week** (post_score.txt:25-39): the trades made money in three weeks of 12.
  - Week 6: +4.71% of capital, on 7 fills.
  - Week 7: +1.43%.
  - Week 0: +0.30%.
  - The other nine weeks lost.
- **The largest unit carries the result** (post_score.txt:41-44; score.txt:8).
  - **Week:** week 6 is +4.71% against a total of −0.46%; without it, −5.17%.
  - **Coin:** K21 (two trades) is +3.59%; without it, −4.05%.
  - **Trade:** the best trade (T440 K21, +3.14 R) is 24% of all winning R, under the PREREG's 25% bar; without it,
    −3.60%.
  - **Mirror X without the best week:** −0.053 R.
- **Fewer trades than the design assumed.** The PREREG planned about 200 trades (PREREG.md:45) and simulated 2.5 a
  step (PREREG.md:180). I placed 72 orders, of which 44 filled, about 0.9 a step.
  - The trade-level tests (H1, H2) therefore have about a third of the sample the power table assumed.
  - Their standard errors are about 1.7 times larger than planned.
  - The calls (H3) kept their planned size: 475 of 486.
- **Against the no-skill simulation.** Under no skill the simulation nets +0.023 R a trade (PREREG.md:186). Its
  trailing order harvests trends whatever the direction. My net was −0.011 R, 0.034 R below it. The comparison is not
  like for like: the simulation uses one fixed order and 2.5 trades a step.
- **Shorts lost, longs made a little** (post_score.txt:48).
  - 16 filled shorts averaged −0.20 R; 28 filled longs averaged +0.10 R.
  - The cards drifted up on average over the next 120 h: always long grossed +0.146 R an order on my orders and
    +0.230 R a call on the cards.
  - My direction choices took that away.
- **Stop entries** (post_score.txt:46-47).
  - 26 of 53 filled, and the filled ones averaged −0.054 R.
  - The 17 market entries averaged +0.066 R.
  - Why the stop entries did worse is not measured.

## Rule 17: the payoff shape
- **The skew** is +1.55 with every trade and +0.90 without the best one (post_score.txt:65), so one trade makes much
  of it. The skew is not a finding on 44 trades.
- **The hit rate** (0.41) sits 1 point under the hit at which these mean win and loss sizes break even (0.42). That
  is the win/loss break-even. It is not the first-passage baseline s/(s+T) of rule 17, which needs a target, and my
  orders had none.
- **Most trades never reached their trail.** 31 of 44 ended at their time cap, so in practice the order was a hold of
  about 5 days with a 2 ATR stop.

## A descriptive line, read after the score: calls with the day's mean move removed
The pre-registered call test, H3, is null: +0.009 R a call (score.txt:4).

**The re-definition.** I subtract, on each step, the mean long-minus-short move of that step's cards. A call then
earns +0.056 R (score.txt:5).

**Its p-values.**
- Exact week sign-flip p 0.0085; week-clustered t p 0.026 (11 df) (post_score.txt:59).
- Neither is corrected for about fifteen descriptive lines; times 15, the first is about 0.13.

**Week 6.** One week, week 6, is 46% of the sum (post_score.txt:58, 60). Without it the line is +0.033 R
(post_score.txt:53). That week was removed because it was the largest, so its p is not a test.

**What it removes.** On these cards, always long earned +0.230 R a call (post_score.txt:2). The line measures how I
ranked six cards against each other after taking out a market move that my calls did not capture.

**Selection disagrees.** The selection measure (my traded coin against the same order on the day's other cards) is
negative, −0.071 R (score.txt:12). The two cross-sectional measures have opposite signs.

**Against momentum.** A 7-day momentum call on the same cards earns +0.034 R market-neutral (flip p 0.11,
post_score.txt:3-4). Mine minus momentum is +0.022 R (flip p 0.19, post_score.txt:52).
- On the 352 calls where I went with momentum, my calls and momentum's are the same call.
- The whole difference comes from the 123 calls where I went against it: +0.043 R each, against −0.043 for
  momentum's call, flip p 0.195 (post_score.txt:63-64).
- So nothing separates my reading from momentum.

**By confidence and by half.**
- Confidence 2 calls earned −0.055 R market-neutral (SE 0.077, n 63), against +0.073 R for confidence 1 (SE 0.032)
  (post_score.txt:61-62). The gap is about 1.6 SE, so not separable.
- By half (post_score.txt:54-55):
  - steps 1-41: mine +0.028, momentum +0.061;
  - steps 42-81: mine +0.085, momentum +0.006.

  Twelve weeks cannot tell noise from learning.

**Why it cannot be traded as it stands.**
- The hedge is the day's own cards in equal weight, after the fact, and it is not modelled.
- A long-short version pays both legs. At about 0.015-0.020 R a filled trade (post_score.txt:67), a pair costs
  roughly 0.03-0.04 R.
- That is most of the line's gross, measured once, after the score.

## How much skill the calls allow
- **Not a bound.** The PREREG's "a NULL bounds q below about 0.60-0.65" (PREREG.md:196) is too strong. A "none"
  verdict happens with probability 0.63 at q 0.60 and 0.24 at q 0.65 (PREREG.md:189-190).
- **The estimate.** H3's mean X is +0.009 R (SE 0.033). In the power table, mean X rises about 0.84 R per unit of q
  from the null to q 0.70 (PREREG.md:186-191). That puts q at about 0.51, with a rough 95% interval of 0.43-0.58.
- **Its caveat.** The mapping uses the simulation's drift of ±1% a day per card, so it is approximate.

## Yield line (rule 17; PREREG.md:166-170)
- **Net per day of capital:** −0.54 bp at 1x (−0.11 € a day on 2,000 €), against cash +1.13 bp (+0.23 €; the lab's
  cash line, `docs/reviews/yields_20261203.md`). At 2x and 3x cost: −1.57 and −2.59 bp.
- **Days counted:** 86, from the first decision to the last exit (replay.py:487-488, 751), over 81 decision days. The
  PREREG notes this makes the figure per day about 7% conservative (PREREG.md:168).
- **Over the window:** −0.46% of capital, against about +0.97% for cash, which is 1.67 bp a day under cash.
- **Months:** −1.71%, +2.78%, −1.53%, with a max drawdown of −4.75% (score.txt:10).
- **Window:** forward to me (not seen before the steps). The lab's data cover it, and the BTC level of June and of
  late October was known (PREREG.md:95-101).

## Forecasts resolved (rows in `registry/forecasts.csv`, F222-F226)
| id | event | p | outcome |
|---|---|---|---|
| F217 | trading verdict PASS | 0.06 | 0 |
| F218 | calls verdict PREDICTS | 0.09 | 0 |
| F219 | mean mirror X of my trade orders > 0 | 0.57 | 0 (−0.021 R) |
| F220 | net per day of capital at 1x > 0 | 0.50 | 0 (−0.54 bp) |
| F221 | trading verdict HARM | 0.04 | 0 |

## What could invalidate this
1. **Power.**
   - The trade tests ran on about a third of the planned trades.
   - The calls estimate q at about 0.51 (0.43-0.58), so they do not exclude a small edge.
2. **My conduct is the leak guard.**
   - The window's klines, funding and metrics were on disk before the first step (PREREG.md:57-63, 102-104).
   - No command read July-September data except `show`, `submit` and `score`. The session transcript is the audit.
   - What I knew of BTC's level could tilt longs. My longs were 0.56 of orders, and always long beat me, so any tilt
     did not help.
3. **Context compression.**
   - My context was summarised several times during the 81 steps, so later steps traded with a summary of earlier
     ones.
   - The learning slope is flat (+0.0001 R a step) and the halves point both ways.
4. **The amendment** (AMENDMENT_1.md).
   - It removed 11 halted cards.
   - A position held into a halt would exit at the flat price; none of mine was.
   - Breadth still counted halted coins, which lowered it slightly.
5. **Hourly bars.** A stop inside an hour fills at the stop plus slippage, never worse. A cascade could fill worse; the
   2x and 3x lines show the margin.
6. **One window, one trader.** The cards drifted up on average over the next 120 h (always long +0.23 R a call), and
   one rally week made the gains. Another quarter could rank the same reading differently.

## What it changes
- **For the owner's question** ("vois ensuite si t'as été positif"): no.
  - Trading as myself on daily cards, I lost 0.46% of capital in 86 days: 0.54 bp a day under zero and 1.67 bp a day
    under cash.
  - Week 6 (+4.71%) and the K21 trade (+3.14%) made more than the whole of the gains. Without either, the loss is
    3.6-5.2%.
- **For the lab:**
  - Discretionary reading of daily cards is a charts round with no pass (the family's base rate, `scripts/base_rates.py`
    today: 0 of 21).
  - The trailing order produced a positive skew, mostly from one trade, and no prediction paid for it.
- **What stays open, with its route: RPLAY2,** in the register, not money.
  - My calls minus a 7-day momentum call, market-neutral, as the frozen primary, on cards I have not traded.
  - The week sign-flip on the per-call difference.
  - Power computed first for +0.02 R, which probably needs several hundred steps.
- **For any later judgment test** (L121):
  - The plain rule it approximates is the frozen contrast.
  - Confidence is reported with its SE.
  - A time cap is chosen knowing it turns a trend order into a fixed hold.
