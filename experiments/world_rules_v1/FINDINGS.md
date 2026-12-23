# R580 findings: outside America, the strategies with the better record do earn more after publication (read once, 2026-12-23)

**Words: `abroad` RULE WINS, `trust` RULE WINS.** In six regions the papers did not look at, from 2013 to 2025, the published stock strategies with the better record earned more: a slope of 0.13 to 0.15 of yearly Sharpe, in the unit where the best third stands 1 above the mean of all (the best third itself: 0.11 to 0.14). It is the first rule here that beats
"treat all alike" on a file not opened before. `trust` had been picked on America, and part of its months was already read there; `abroad` was not one of R576's rules.

| Read, in its order | Mean of six regions, 2013-2025 | Error | t | Fresh part (without what America announced) | Word |
|---|---:|---:|---:|---|---|
| `abroad`: record in the *other* foreign regions before the paper | **+0.131** | 0.038 | 3.4 (p 0.003) | not measured (see below) | **RULE WINS** |
| `trust`: American t in the paper's own sample | **+0.149** | 0.033 | 4.6 | +0.113 (0.022), t 5.1 | **RULE WINS** |
| `share`, printed without a word: optimised weights against equal risk | −0.099 | 0.100 | −1.0 | | equal risk stays |

Unit: yearly Sharpe above all live strategies per step of the mark, the best third standing one step above the mean; before trading costs (`results/decision.json`).

| Gain by region | Europe | Japan | Asia-Pacific | Canada | Emerging Asia | Other emerging | America (read by R576 on another file) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `abroad` | +0.15 | +0.05 | +0.20 | +0.07 | +0.15 | +0.15 | |
| `trust` | +0.20 | +0.09 | +0.22 | +0.07 | +0.19 | +0.14 | +0.09 |

- **No year, no theme, no period carries it.** Without its best year: +0.112 (`abroad`, 2022) and +0.130 (`trust`, 2016). Without any one of the thirteen themes: +0.123 to +0.144, and +0.134 to +0.157. To 2012: +0.126 (t 3.2) and +0.149 (t 3.8). 2013-2019: +0.120, +0.167. 2020-2025: +0.144, +0.143.
- **The best third alone,** without the slope: +0.135 (t 4.8) and +0.114 (t 3.6).
- **`abroad` is not free of America either:** it was not picked on a result, so the protocol takes nothing out, but the American returns sorted by the foreign record gain +0.098 too. Taking 0.4 of that out, as for `trust`, would leave about 0.09 (the critic's estimate, no error computed).
- **`share`:** +0.10 without any charge, −0.10 at 0.20% per unit changed, −0.39 at 0.50%. What the optimiser finds, its trades eat.

## What it says in plain numbers (after the read; it decides nothing)
| American t of the paper's sample | Strategies | Yearly Sharpe since 2013, abroad | In America |
|---|---:|---:|---:|
| under 1.5 | 33 | +0.08 | +0.03 |
| 1.5 to 2 | 11 | +0.21 | +0.14 |
| 2 to 3 | 32 | +0.31 | +0.24 |
| 3 to 4 | 13 | +0.30 | +0.18 |
| 4 and more | 32 | +0.39 | +0.23 |

- **It throws out the bad more than it picks the best.** Best, middle and worst third by `trust`: 0.36, 0.32, 0.09; by `abroad`: 0.38, 0.27, 0.11.
- **The two marks together:** t under 2 at home and under 1 elsewhere: −0.01 (20 strategies on average); one of the two passes: 0.22 (34); both pass: 0.37 (59); t 3 at home and 2 elsewhere: 0.37 (27), so nothing more for being stricter. The cuts at 2 and 1 were chosen after the read.
- **Each adds to the other:** put in one regression, `abroad` +0.07 (0.02) and `trust` +0.12 (0.03); their ranks are linked at 0.47.
- **What is left of a backtest:** abroad, later Sharpe = 0.05 + 0.41 x S (0.05 on the slope), S the American Sharpe in the paper's sample; in America, 0.05 + 0.22 x S. Mean live Sharpe 0.26 abroad against 0.16 at home: 50% of the sample's against 32%.

## Hunting for the error
1. **Marks shuffled over the strategies, the same way in every region:** none of 1,000 draws reaches either gain (spread 0.028). **Marks turned along the list sorted by theme,** which keeps cousins together: none of 120 (spread 0.030 and 0.038). The errors given above are of that size (`scripts/world_rules_posthoc.py`, `results/posthoc.json`).
2. The marks stop at the December of the paper's year; the returns start in January. The region judged is never in its own `abroad` mark.
3. **A critic wrote its own program from the words of the protocol, without the code, on the raw file: +0.1311 and +0.1491,** America +0.085, live Sharpe 0.257 and 0.163, the same as here. Its attacks, `abroad` / `trust`: returns starting one, two or three years later 0.126/0.142, 0.116/0.132, 0.113/0.131;
   the American t of the first half of the sample only, 0.123; marks that mean nothing (year of the paper, length of the sample) −0.03; volatility measured before the window only, 0.10/0.11, the weakest variant.

## What it changes
- **For the lab:** the t of the original record and a confirmation in another market order the candidates before a paper lane. The table above (nothing left when both marks are low) was cut after the read, on about 20 stock strategies: a hint, not a rule. Line "trust a backtest" of [decision_rules.md](../../docs/methods/decision_rules.md) becomes measured. `share` is closed: equal risk stays.
- **For money:** nothing directly. These are long and short portfolios of hundreds of stocks, before costs. What a small holder can buy is a fund that follows one theme; that is another question (register, FUND1).
- **Forecasts:** `abroad` wins 0.30 → yes; `trust` wins 0.12 → yes; live Sharpe abroad above the American one 0.65 → yes. I had assumed a true gain of 0.04 to 0.08; the estimate is 0.13 (error 0.04). I doubted more than Jensen, Kelly and Pedersen's own slopes (t 3.5 to 5.3), printed in the protocol, allowed.

## What could invalidate it
- **Before trading costs.** Strategies that change their stocks every month cost more abroad; the read without the short-term reversal and without the seasonal ones holds (+0.157, +0.134 for `trust`), which is a hint, not a proof.
- **One file.** Same authors, same filters, a list drawn up in 2021-2023: it flatters the level of all, less their order. Weights are capped market values; countries are weighted by their number of stocks, not by their market value. Nobody here checked the file itself for later corrections.
- **Not a surprise to its authors:** Jensen, Kelly and Pedersen had already shown that alphas abroad line up with the American ones over the whole period. New here: the marks stop before the paper, the returns start after it, and the error counts strategies as well as months.
- **Stock factors only.** That the order holds for the lab's crypto strategies is assumed.
- The six regions share their months with America: 0.43 of the American gain is taken out of `trust`; the correction has its own error.
