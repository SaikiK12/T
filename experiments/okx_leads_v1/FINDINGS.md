# FINDINGS: R561 okx_leads_v1, OKX lead traders' style before 2026-10-26 against what they earned after

**This is a description, not a strategy.** No trade was simulated and there is no yield to compare with cash. The
outcome window, 10-26 to 12-14, held a crash: OKX's BTC perpetual fell 42.9% (post_hoc.txt:2). Every reading below
is a reading of who held up in that crash, one window only.

- PREREG sha256 `309d90d5…` (freeze commit `a613c10f4`, pushed before the run). Runner `run.py`, run once on
  2026-12-16; `results/run.log`, `results/tests.txt` (line numbers below are tests.txt's), `results/leads.csv`.
- Post-hoc checks, written after the run and not pre-registered: `post_hoc.py` → `results/post_hoc.txt`.
- Before the freeze, a count on the pull (no outcome) showed OKX's daily pnl rows start at 16:00 UTC. Day C is the
  row starting 10-25 16:00Z, whose value runs to 10-26 16:00Z, after the cut and after the 15:37Z snapshot
  (PREREG "Measures"). 224 of 228 alive leads have a row at or before it; the other 4 have no outcome. R_pre, the
  snapshot's ratio, already holds the 15.6 hours after C up to 15:37Z; ΔR starts at 16:00Z, so they do not overlap.
- **Deviation from the PREREG text, found by the critic.** The PREREG says the last day is the row starting 12-15
  16:00Z, "complete at the pull". The pull has no such row: its days run to 12-14 16:00Z, then 12-16 16:00Z (the
  current day, dropped by the runner's frozen filter). The runner's code took the latest row before 12-16 00:00Z,
  which is 12-14 16:00Z, valued to 12-15 16:00Z, for all 224 leads. The outcome window is 10-26 16:00Z to 12-15
  16:00Z, 50 days (run.log). The code is as frozen; the text's expectation of the row was wrong.

## Numbers

### The window (post-hoc; OKX `history-candles`, BTC-USDT-SWAP, daily closes, `inputs/okx_btc_1d.json`)
| Item | Value | Source |
|---|---|---|
| BTC, daily candles opening 09-17 → 10-26 (the pre window of the pnl rows) | 76,390 → 80,125 (+4.9%) | post_hoc.txt:1 |
| BTC, candles opening 10-26 → 12-14 (about the outcome window) | 80,125 → 45,720 (−42.9%) | post_hoc.txt:2 |
| BTC, candles opening 10-26 → 11-15 | −18.5% | post_hoc.txt:3 |

Each value is the close of the UTC daily candle that opens on the date shown, so "10-26" is the price at 10-27 00:00Z.

### Population
| Item | Value | Source |
|---|---|---|
| Leads on the 10-26 list | 247: alive 228, gone 19 (code 59269), error 0 | run.log |
| Alive with an outcome | 224 (4 truncated at 60 pages) | run.log |
| With ≥ 20 closed sub-positions before the cut (style features) | 80; mscore 78 | run.log |
| Alive leads with no sub-position closed before the cut | 110 of 224; fewer than 20: 146 | post_hoc.txt:4 |

Most leads trade rarely: half closed at most one sub-position in the five pre-cut weeks of history.

### T1 persistence (pre-registered)
| Measure | Value | Source |
|---|---|---|
| Spearman(R_pre, ΔR), alive | **−0.395** (n 224, p < 0.0001) | tests.txt:1 |
| P(win \| R_pre > 0) vs P(win \| R_pre ≤ 0) | 0.141 (n 135) vs 0.247 (n 89), gap −0.106 | tests.txt:1 |
| Without the 4 truncated leads | −0.401 (n 220) | tests.txt:5 |
| Spearman(ΔR over the pnl rows before the cut, ΔR) | 0.036 (p 0.60) | tests.txt:1 |
| Sign agreement ΔR vs Δpnl; realized vs Δpnl | 1.000; 0.567 | tests.txt:1 |
| Realized vs Δpnl among the 128 leads that closed a sub-position after the cut (post hoc) | 0.773 | critic, recomputed |
| Share of alive leads with Δpnl > 0 | 0.183 | tests.txt:11 |

R_pre is OKX's own 90-day ratio on the 10-26 list. The leads ranked best by it lost the most afterwards. The 38-day
pre slice from the pnl rows (dR_pre) predicts nothing. The realized outcome's 57% agreement is mostly mechanical: 96
of the 224 closed nothing after the cut, so their realized pnl is 0, and 68 of them still moved. Among the 128 that
did close, it agrees 77%. The realized outcome also starts at C (00:00Z), 16 hours before the primary's.

Two checks on T1 (post hoc, recomputed): without the 5 leads with the largest |ΔR| (one +12.0, one −6.44), Spearman
−0.402 (n 219). 29 alive leads are dormant (ΔR = Δpnl = 0) and count as non-wins. Without them, Spearman is −0.391,
P(win) 0.146 (n 130) against 0.338 (n 65), a gap of −0.192, and the share winning is 0.21. The sign does not depend on
one lead or on the dormant ones.

### Post hoc: is T1 the market's direction, or leverage? (not pre-registered; every table in this section)
| Group (net long share of exposure opened before the cut) | n | Spearman(R_pre, ΔR) | share win | median ΔR | Source |
|---|---|---|---|---|---|
| long-biased (> 0.2) | 69 | −0.420 (p 0.0003) | 0.174 | −0.183 | post_hoc.txt:7 |
| mixed | 18 | −0.110 (p 0.66) | 0.222 | −0.224 | post_hoc.txt:8 |
| short-biased (< −0.2) | 37 | −0.293 (p 0.078) | 0.324 | −0.037 | post_hoc.txt:9 |
| no sub-position opened before the cut | 100 | −0.481 (p < 0.0001) | 0.130 | −0.040 | post_hoc.txt:10 |

| Measure | Value | Source |
|---|---|---|
| Spearman(R_pre, net long share); Spearman(net long share, ΔR) | 0.005; −0.136 (p 0.13) | post_hoc.txt:6 |
| Rank regression ΔR on R_pre and net long share (n 124) | t −4.15 and −1.59 | post_hoc.txt:11 |
| Spearman(R_pre, \|ΔR\|); Spearman(R_pre, post drawdown) | 0.435; 0.491 | post_hoc.txt:12 |
| Spearman(R_pre, median leverage); rank regression ΔR on R_pre and leverage (n 78) | 0.195; t −2.34 and −1.47 | critic, recomputed |

| R_pre quintile | n | median R_pre | median ΔR | share win | median post drawdown |
|---|---|---|---|---|---|
| 1 (lowest) | 45 | −0.074 | −0.101 | 0.289 | 0.182 |
| 2 | 45 | 0.000 | 0.000 | 0.200 | 0.001 |
| 3 | 44 | 0.017 | −0.081 | 0.091 | 0.138 |
| 4 | 45 | 0.115 | −0.227 | 0.156 | 0.303 |
| 5 (highest) | 45 | 0.541 | −0.559 | 0.178 | 0.742 |

Source: post_hoc.txt:13-20. The top quintile without its largest |ΔR| lead: median −0.564 (post_hoc.txt:21).

The sign does not come from the side the leads held: R_pre is unrelated to the net long share, and the negative
rank correlation holds among long-biased and inactive leads (it is weaker and not significant among the 37
short-biased). With leverage beside it (78 leads), R_pre keeps a t of −2.34. A high R_pre went with larger moves
either way (0.435) and deeper falls after (0.491). In the top quintile, the group medians are R_pre +0.54 and ΔR
−0.56 (of different leads; ΔR is not a return). 22 of the 45 leads in quintile 2 are dormant, hence its median 0.

### T2 style before the cut against ΔR (pre-registered, Holm over seven)
| Feature | Spearman | n | p | Holm p | Source |
|---|---|---|---|---|---|
| mscore | −0.033 | 76 | 0.78 | 1.00 | tests.txt:3 |
| win_rate | −0.292 | 78 | 0.0095 | 0.066 | tests.txt:3 |
| payoff | −0.195 | 76 | 0.091 | 0.456 | tests.txt:3 |
| avg_down | −0.018 | 78 | 0.87 | 1.00 | tests.txt:3 |
| tp_index | 0.153 | 77 | 0.185 | 0.740 | tests.txt:3 |
| hold_med | 0.100 | 78 | 0.381 | 1.00 | tests.txt:3 |
| lever_med | −0.214 | 78 | 0.060 | 0.360 | tests.txt:3 |

Without the truncated leads, win_rate −0.291 (Holm p 0.084), lever_med −0.223 (tests.txt:5). Nothing passes Holm.

### T3 who is gone, T4 sets (pre-registered)
| Measure | Value | Source |
|---|---|---|
| P(gone \| winRatio ≥ 0.8) vs rest | 0.200 (n 5) vs 0.074 (n 242), z 1.04 | tests.txt:9 |
| P(gone \| R_pre > median) vs rest | 0.106 vs 0.048, z 1.69 | tests.txt:9 |
| P(gone \| leadDays ≥ 90) vs rest | 0.065 vs 0.161, z −1.89 | tests.txt:9 |

| Set | n | gone | alive median ΔR | median ΔR, gone at 0 / at −1 | alive mean ΔR without its largest lead | alive median post drawdown | Source |
|---|---|---|---|---|---|---|---|
| 1, all 247 | 247 | 19 | −0.112 | −0.061 / −0.152 | −0.231 | 0.199 | tests.txt:11 |
| 2, top 20 by 10-26 pnl | 20 | 5 | −0.506 | −0.234 / −0.778 | −0.441 | 0.580 | tests.txt:11 |
| 3, top 20 by R_pre | 20 | 2 | −0.700 | −0.570 / −0.819 | −0.427 | 1.107 | tests.txt:11 |

Set 3's median ΔR is 0.51 below set 1's with the gone leads at 0, and 0.67 below with them at −1: 51 to 67
percentage points of ratio. Without set 3's largest |ΔR| lead (R_pre 26.0, ΔR −6.44): 46 and 63. The pre-registered
"selection works" bar (set 3 beats set 1 by ≥ 5 points under both bounds) fails. Medians without each set's largest
lead, alive: set 1 −0.113, set 2 −0.408, set 3 −0.617. A quarter of the top 20 by pnl were gone within seven weeks.

T3 is three uncorrected comparisons with few gone leads (19), so it is weak by design (PREREG "Power"). The
winRatio ≥ 0.8 gap is 0.126 on 5 leads.

| Copiers who began at or after the cut | Value | Source |
|---|---|---|
| All listed | n 418 from 69 leads; share pnl > 0 0.773; median 129.84 USDT | tests.txt:13 |
| On leads whose list is complete (< 100 copiers) | n 265; share pnl > 0 0.642; median 3.87 USDT | tests.txt:13 |

These lists hold current copiers only, sorted by pnl (pre-mortem 4). A copier who lost and stopped is not in them,
so 64-77% positive cannot be set against the leads' 18%. Not a measure of copying.

### D: what methods they use (pre-registered; 78 alive leads with features and an outcome)
| Signature | share (n defined) | median ΔR vs rest | median post drawdown vs rest | in the top 20 by R_pre | Source |
|---|---|---|---|---|---|
| averages down (avg_down ≥ 0.2) | **0.936** (78) | −0.219 vs −0.115 | 0.381 vs 0.115 | 12 | tests.txt:15 |
| fixed take-profit (tp_index ≥ 0.5) | 0.052 (77) | −0.139 vs −0.219 | 0.143 vs 0.381 | 0 | tests.txt:15 |
| fixed stop (sl_index ≥ 0.5) | 0.000 (66) | — | — | 0 | tests.txt:15 |
| small wins, big losses (win ≥ 0.8, payoff < 0.5) | 0.053 (76) | −0.166 vs −0.202 | 0.210 vs 0.355 | 1 | tests.txt:15 |
| trend-like (win < 0.45, payoff ≥ 2) | 0.026 (76) | −0.129 vs −0.213 | 0.133 vs 0.369 | 0 | tests.txt:15 |
| scalper (median hold < 1 h) | 0.051 (78) | −0.224 vs −0.213 | 0.247 vs 0.370 | 0 | tests.txt:15 |

Medians over the 78: win rate 0.619, payoff 0.823, hold 22 h, leverage 10, avg_down 0.602 (tests.txt:17). The
median active lead wins six trades in ten, each win about four fifths of a loss, holds a day at 10x, and adds to a
losing position on most trades. 21 of the 78 (27%) win at least 80% of trades. The two trend-like leads and the four
with fixed take-profits fell less than the rest, but n is 2 and 4: no reading.

## Verdict, by the pre-registered reading rules
- **"Past winners keep winning": no.** The opposite was observed: Spearman −0.395, gap −0.106. The reading rules
  named no outcome for a negative persistence, so it is reported as measured, not as a pass of any rule.
- **"The martingale signature predicts losses": no.** mscore −0.033; P(gone | winRatio ≥ 0.8) z 1.04 under 1.96.
- **"Selection works": no** (set 3 is 51 to 67 points below set 1).
- **So, by the rules: "no style tested here predicts the next 7 weeks".** Post hoc, and outside the rules: the leads'
  own 90-day ratio ranked them in reverse.
- **Forecasts:** F184 (0.20) → 0, F185 (0.30) → 0, F186 (0.15) → 0, F187 (0.55) → 0.

## What this means
- On OKX, in this window, the top of OKX's own ranking was the worst of the three sets: alive median −0.70 of ratio
  for the top 20 by 90-day ratio, against −0.11 for all alive leads (−0.57 against −0.06 with gone leads at 0). It
  is consistent with the abstract of Dorfleitner (2018), "simply investing in those traders with the highest
  accumulated returns leads to high losses", read in one crash; their market and design differ.
- Averaging down is the norm among active leads (94%), not a marker: it cannot separate them.
- For the owner's question on convexity (CLAUDE.md rule 17; the D shares are pre-registered, the reading is mine):
  the trend-like profile (win < 0.45, payoff ≥ 2) is 2 leads in 76. The median lead wins more often than it loses
  and its average win is smaller than its average loss; 94% average down. The extreme "small wins, big losses" shape
  is only 4 of 76, so this is a tilt, not a population of martingales. Over the 50 days the BTC perp fell 43%.

## What could invalidate this
0. **Dormant leads** (29 with ΔR = Δpnl = 0) depress the win share; the verdict holds without them (above).
1. **One window, one crash.** The anti-persistence may be "high risk loses in a crash", not "high past return loses".
   R_pre correlates 0.435 with |ΔR|, so the two cannot be told apart here. In a rising window the sign may flip.
2. **ΔR is not a return** (pre-mortem 1): the base moves with deposits and copiers' money. Δpnl agrees in sign
   100%, which checks the sign, not the size.
3. **The net long share** is measured on 124 of 224 leads, from margin × leverage of positions opened before the cut,
   not on the exposure held at the cut. Leads with no sub-position in the history (100) are invisible to it.
4. **Survivorship:** 19 gone leads have no outcome. T4 brackets them at 0 and −1; T1 and T2 leave them out.
5. **The BTC closes** come from OKX's public candles, read after the run. OKX is not under the seal. They do reveal
   the market's direction during the period sealed for other venues until 12-22. No frozen read uses my judgment
   of it, and I read no sealed venue's data.

## The weakest link
pnlRatio's base. If OKX divides by a base that shrinks as copiers leave, a crash inflates |ΔR| for popular leads,
and popularity correlates with a high R_pre. Δpnl in USDT, ranked the same way, would check it. It was not
pre-registered as a test and is not run here.
