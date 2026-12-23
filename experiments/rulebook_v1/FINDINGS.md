# FINDINGS: rulebook_v1 (R576): on one strategy, no rule that looks at past gains was shown to beat "change nothing"; how to share and whom to believe stay OPEN

*Critic's reading: pending (2026-12-23 06:15 UTC). Figures below are checked by a second code only.*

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

- A word speaks of the picked rule only. The size rule changed something in 92% of the months, the stop in 3%.
- **Strategies after publication:** the live gain is **39%** of the gain in the paper's sample (199 strategies with 36 live months, firms above the 20th percentile of New York): yearly Sharpe 0.57 in the papers, 0.22 after; 78% are above zero. By period: 38% to
  2012, 24% in 2013-2019, 40% in 2020-2025. Built as in the papers, small firms included, the same files keep 42%, the very figure of R. David McLean and Jeffrey Pontiff.
- **Shares: the lead faded where the read starts.** The pick's Sharpe was 1.81 to 2012 (equal risk 0.81), then 0.85 against 0.73. By period (looked at after the read) its lead was between 0.5 and 1.7 in each stretch from 1990 to 2012, 0.15 in 2013-2019, 0.09 in 2020-2025.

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
| Without its best year | `share` +0.054 (without 2017), `trust` +0.029 (without 2022) |

## Read after the verdicts: why the in-or-out rules lose (a formula, not a test)
A rule that is out a share q of the time gains, in yearly Sharpe and before its trades,

> **√N · ρ · √q − S · (1 − √(1 − q))**

S: Sharpe held; ρ: correlation between being in (1 or 0) and the gain of the same period; N: periods a year. The first part is what the rule knows, the second the price of being out: volatility falls like a root, the gain falls in full. Put otherwise, **the Sharpe while in must
exceed S ÷ √(1 − q)**: 15% better when out a quarter of the time, 41% better when out half of it. `scripts/learnability.py out` checks it on the sixteen in-or-out rules here: correlation of formula and measure 0.96 over 5,632 cases (one strategy, one rule, one window), mean gap 0.0004.

| Leave after a losing… | Out | Price of being out | What it knows | Before charges | After charges |
|---|---:|---:|---:|---:|---:|
| month, to 2012 | 47% | −0.045 | +0.199 (ρ 0.08) | +0.150 | −0.018 |
| month, 2013-2025 | 48% | −0.042 | +0.065 (ρ 0.03) | +0.016 | −0.162 |
| year, 2013-2025 | 42% | −0.022 | +0.054 (ρ 0.02) | +0.033 | −0.010 |
| ten years, 2013-2025 | 27% | +0.010 | −0.074 (ρ −0.04) | −0.070 | −0.084 |

- **The momentum of strategies was there to 2012, as large as Tarun Gupta and Bryan Kelly said, and the charge took all of it.** (ρ = 0.084 for the sign of a month is 0.105 for the month itself, 0.084 ÷ √(2/π); they have 0.11.) After 2012 what a month says of the next fell by two thirds.
- **Leaving after three to ten poor years is worse than leaving at random:** ρ is below zero. Four of the five rules that retire for good sit out 75 to 88% of the months after 2012 and pay the price in full.
- **For a strong strategy the price is much higher.** With a yearly Sharpe of 3, a switch read each day and out a quarter of the time must have ρ of 0.05 to gain nothing; with a Sharpe of 0.2, 0.003. **Switching is cheap on what is weak and dear on what is good.**
- By fifth of the paper's t (0.9, 1.8, 2.5, 3.4, 5.9 on average), the live Sharpe of 2013-2025 is 0.05, 0.09, 0.26, 0.20, 0.30. Seen after the read: a hypothesis for other data, not a result.

## What could make it wrong
1. **One window, one country, one kind of strategy.** Stocks, months, long and short, no leverage. A funding carry learns from a payment known in advance (M600), which no strategy here has.
2. **The rules are simple versions.** Monthly data; volatility from months where Moreira and Muir use days; Gupta and Kelly's book is judged here one strategy at a time.
3. **The strategies' own trading costs are not in.** A rule that also lowers those costs would look better; the live gain would look worse, near zero after costs (Andrew Chen, Mihail Velikov).
4. **`share` was picked in years that may not come back** (to 2012, t 6.2), and its sign after 2012 depends on the charge.
5. **`hold` and `retire` were not read after 2012 by the protocol;** the table of all rules (`printed.txt`) shows them at −0.010 to −0.299 and −0.050 to −0.160. These figures describe, they do not decide.
6. The critic's reading and the second, separate code (static Sharpe 0.181, `size` −0.028, `trust` +0.075, the cut 0.387) agree with the runner; the shares were not recomputed outside it.

## What it changes
- `docs/methods/decision_rules.md`: size, hold, stop, retire say "change nothing" with the rule that was ruled out; share and trust say "not decided, equal risk and the paper's t by default".
- **The lab adds no on-or-off rule driven by past gains to its books.** A book is left when its payer goes (the payment, the rule of the venue, the cost), not when a few months lose. The money gate (`docs/GATES_ADDENDA.md`) is another question: there, whether the edge exists at all is unknown.
- No stake moves. Forecasts: F607 to F612 no (0.05, 0.25, 0.10, 0.05, 0.25, 0.30), F613 yes (0.50).
