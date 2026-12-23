# FINDINGS: rulebook_v1 (R576): on one strategy, no rule that looks at past gains was shown to beat "change nothing"; how to share and whom to believe stay OPEN

*Read by a critic with its own code on 2026-12-23: 18 points on this page, `market_rule_v1` and the rulebook, all applied. The largest: the formula of the last section now counts how wild the months out are.*

Read once on 2026-12-23, after the freeze of the same day (commit b12dca690). `results/decision.json`, `results/printed.txt`. A gain is a difference of yearly Sharpe (gain over cash divided by its volatility), after 0.20% per unit of size changed.
The strategies are gross of their own trading costs: **nothing on this page is an income.**

## The answer
| Decision | Rule picked on the live months to 2012 | Gain there (t) | Gain 2013-2025, read once | Error | Largest gain still possible (5%) | Word |
|---|---|---:|---:|---:|---:|---|
| **size** | usual volatility ÷ that of the last 12 months (Moreira, Muir) | +0.003 (0.1) | −0.028 | 0.025 | +0.02 | **STATIC STAYS** |
| **hold** | none: all 15 rules lost to 2012 | best −0.013 | not read | | | **NO RULE** |
| **stop** | out one month after a month worse than two deviations | +0.025 (1.2) | −0.009 | 0.010 | +0.01 | **STATIC STAYS** |
| **retire** | none: all 5 rules lost to 2012 | best −0.048 | not read | | | **NO RULE** |
| **share** | mean-variance on shrunk inputs (Ledoit, Wolf; Stein) | +0.990 (6.2) | +0.124 (t 0.6) | 0.197 | +0.48 | **OPEN** |
| **trust** | the third with the highest t in the paper's sample | +0.173 (3.3) | +0.075 (t 1.4) | 0.053 | +0.17 | **OPEN** |

- A word speaks of the picked rule only; the others are not ruled out. The size rule changed something in 92% of the months, the stop in 3%.
- **What this test could not show** (written before the read, PREREG 5): `retire` could not win, for a dead strategy that pays zero costs nothing to keep; `hold` and `stop` could win only if the momentum of strategies were near its published size.
- **Strategies after publication:** the live gain is **39%** of the gain in the paper's sample (199 strategies with 36 live months, firms above the 20th percentile of New York), 78% are above zero; the yearly Sharpe goes from 0.57 to 0.20 (35%). By period: 38% to
  2012, 24% in 2013-2019, 40% in 2020-2025. Built as in the papers, small firms included, the same files keep 42%, the very figure of R. David McLean and Jeffrey Pontiff.
- **Shares: the lead was gone before the read starts.** The pick's Sharpe was 1.81 to 2012 (equal risk 0.81), then 0.85 against 0.73. Looked at after the read, its lead was 1.16 in 1990-94, 1.71 in 1995-99, 0.86 in 2000-04, 1.06 in 2005-09, **0.01 in 2010-12**
  (three years say little: an error of about 0.4), 0.15 in 2013-2019, 0.09 in 2020-2025.

## Beside it (decides nothing; written before the read)
| Reading | What moved |
|---|---|
| Built as in the papers, small firms included (204) | same words; `share` +0.591 (t 2.4), `trust` picks "the whole record to publication", +0.110 (t 2.3) |
| Weighted by size (190) | same words but `size`: NO RULE; `share` +0.240 (t 1.5), `trust` +0.082 (t 2.8), same pick as above |
| No charge | **words change:** `size` (variance) OPEN, −0.025; `hold` (last month) OPEN, +0.016; `share` +0.324 (t 1.7) |
| 0.50% a unit | **word changes:** `size` NO RULE; `share` −0.175 (t −0.9) |
| 0.20% a month for holding | **words change:** `size` NO RULE; `hold` (last month) STATIC STAYS, −0.085; `retire` still NO RULE, although its five rules are at +0.00 to +0.05 after 2013 |
| Four regions, 2000 to September 2026 (14 strategies) | the picks: `size` +0.072 (t 1.8), `stop` +0.041 (t 1.3), `share` +0.080 (t 0.6): none under t −1, so no "American only" |
| Two halves of the second window, the picks | `size` −0.010 then −0.054; `stop` −0.027 then −0.002; `share` +0.145 then +0.087; `trust` +0.036 then +0.098 |
| Without its best year | `size` −0.042 (without 2020), `stop` −0.015 (without 2025), `share` +0.054 (without 2017), `trust` +0.029 (without 2022) |

## Read after the verdicts: why the in-or-out rules lose (a formula, not a test)
A rule that is out a share q of the time has, before its trades, the yearly Sharpe

> **k · (√N · ρ · √q + S · √(1 − q))**, with k = √(1 − q + q·x²)

S: Sharpe held; ρ: correlation between being in (1 or 0) and the gain of the same period; x: volatility of the periods out ÷ volatility of the periods in; N: periods a year. The gain over holding splits in three: the **price** of being out, −S·(1 − √(1 − q)), for volatility falls
like a root and the gain in full; what the rule **knows** of the mean, √N·ρ·√q; and the **calm** it buys when what it leaves is wilder than the rest (x above 1). The same thing in one line, for any rule of size on something that gains: **it wins when the share of the gain it keeps is above the square root of the share
of the squared moves it bears.** It is bookkeeping, not a forecast. `scripts/learnability.py out` checks it before charges: 3,561 cases here (one strategy, one rule, one window, at least 12 months in and 12 out), correlation with the measure 0.998, mean distance 0.003 of Sharpe.

| Leave after a losing… (cases) | Out | Price | Knows (ρ) | Calm (x) | Before charges | After |
|---|---:|---:|---:|---:|---:|---:|
| month, to 2012 (153) | 47% | −0.044 | +0.199 (0.084) | 0.000 (1.06) | +0.154 | −0.015 |
| month, 2013-2025 (198) | 48% | −0.043 | +0.065 (0.027) | −0.006 (0.98) | +0.016 | −0.163 |
| year, 2013-2025 (198) | 42% | −0.022 | +0.054 (0.022) | +0.001 (1.03) | +0.033 | −0.010 |
| ten years, 2013-2025 (115) | 39% | +0.006 | −0.109 (−0.052) | −0.015 (1.14) | −0.116 | −0.138 |

- **The momentum of strategies was there to 2012, as large as Tarun Gupta and Bryan Kelly said, and the charge took all of it.** (ρ = 0.084 for the sign of a month is 0.105 for the month itself, 0.084 ÷ √(2/π); they have 0.11.) After 2012 what a month says of the next fell by two thirds.
- **Leaving after three to ten poor years was worse than leaving at random:** ρ is below zero. Four of the five rules that retire for good sit out 75 to 88% of the months after 2012 and pay the price in full.
- **Past gains do not sort the wild months** (x near 1), so these rules buy no calm. A rule on the volatility itself does; that is another term, and the stock market shows it (`market_rule_v1`).
- **For a strong strategy the price is higher.** With a yearly Sharpe of 3, a switch read each day, out a quarter of the time and blind to wild days must have ρ of 0.05 to gain nothing; with a Sharpe of 0.2, 0.003. **Switching is cheap on what is weak and dear on what is good.**
- By fifth of the paper's t (0.9, 1.8, 2.5, 3.4, 5.9 on average), the live Sharpe of 2013-2025 is 0.05, 0.09, 0.26, 0.20, 0.30. Seen after the read: a hypothesis for other data, not a result.

## What could make it wrong
1. **One window, one country, one kind of strategy.** Stocks, months, long and short, no leverage. A funding carry learns from a payment known in advance (M600), which no strategy here has.
2. **The rules are simple versions.** Monthly data; volatility from months where Moreira and Muir use days; Gupta and Kelly's book is judged here one strategy at a time.
3. **The strategies' own trading costs are not in.** A rule that also lowers those costs would look better; the live gain would look worse, near zero after costs (Andrew Chen, Mihail Velikov).
4. **`share` was picked in years that may not come back** (to 2012, t 6.2), and its sign after 2012 depends on the charge.
5. **`hold` and `retire` were not read after 2012 by the protocol;** the table of all rules (`printed.txt`) shows them at −0.010 to −0.299 and −0.050 to −0.160. These figures describe, they do not decide.
6. Two other codes agree with the runner: mine on the static Sharpe (0.181), `size` (−0.028), `trust` (+0.075) and the cut (0.387); the critic's, written from the protocol, on `share` (0.815 and 1.805 to 2012, 0.726 and 0.849 after). The protocol forgets to say that a strategy enters a
   shared book with 48 known months of the last 60; with 36, the late figures are 0.732 and 0.872.

## What it changes
- `docs/methods/decision_rules.md`: `size` and `stop` say "change nothing", with the rule that was ruled out; `hold` and `retire` say it with none ruled out, since nothing was read; `share` and `trust` say "not decided": equal risk, and every backtest alike after the cut, by default.
- **None of these rules enters the lab's own books without fresh data.** Our practice, which this page does not test: a book is left when its payer goes (the payment, the rule of the venue, the cost). The money gate (`docs/GATES_ADDENDA.md`) is another question: there, whether the edge exists at all
  is unknown.
- No stake moves. Forecasts: F607 to F612 no (0.05, 0.25, 0.10, 0.05, 0.25, 0.30), F613 yes (0.50).
