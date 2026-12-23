# R581 findings: the gap between two shares of one company comes back, but the gain is not proven for someone who already owns the easier one to trade (read once, 2026-12-23)

**Words: first number PAYS, second number PAYS.** From January 2020 to September 2026, always sitting in the cheap one of the two shares gained **+1.83 bp a day after costs (error 0.69)**, counted against owning half of each. The frozen code printed +2.48 (1.05): it took one real loss for a split and left it out (point 1 below); the word is the same with it.
**Against owning only the liquid share (the class with the narrower spread, the natural one to hold), it is +0.67 bp a day (error 0.91): not proven.** Three quarters of the gain before costs come from *not* holding the rare share while it is dear, and nobody is obliged to hold it.

**With 2,000 €: no action.** The deciding book needs 10,000 €. Against the share one would own anyway, one place of 2,000 € made −2.61 bp a day (error 2.73) on all pairs and +0.26 (0.52) on the 25 ordinary ones; three places of 666 €, +0.90 (1.52) and +0.05 (0.41). Nothing is seen. For scale, 1 bp a day is 0.20 €, and the three-month bill pays 1.21 bp, 0.24 €.

| Net, bp a trading day (error) | As the frozen code counts | t | Every move counted | t | Word |
|---|---:|---:|---:|---:|---|
| **1. All 56 pairs, five places of 2,000 €** | +2.48 (1.05) | 2.37 | **+1.83 (0.69)** | 2.65 | **PAYS** |
| the same without the moves above 1,500 bp in a day | +2.09 (0.80) | 2.62 | the same | | PAYS |
| **2. The 25 ordinary pairs a share plan (PEA) takes** | +0.86 (0.40) | 2.15 | **the same** | | **PAYS** |
| The other 31 pairs | +1.74 (1.02) | 1.71 | +1.09 (0.76) | 1.43 | |
| Before costs, all pairs (costs 0.72 a day, 4.7 moves a place and year) | +3.20 (1.07) | 2.98 | +2.55 (0.72) | 3.53 | |

| By year, every move counted | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---:|---:|---:|---:|---:|---:|---:|
| All pairs | +2.67 | −0.46 | +3.70 | +1.27 | +1.22 | +1.12 | +3.80 (frozen: +9.68) |
| 25 ordinary pairs | +0.95 | −0.00 | +0.88 | +0.90 | +2.31 | −0.50 | +1.70 |

- **Its shape:** 53% of days and 56% of months above zero; worst day −1,190 bp of the book, best +643, skew −3.6 (Kelly's day makes both: without it, as frozen, worst −342, skew +1.3); worst month −300 (December 2024), best +608 (January 2026, 19% of all the gain).
- It comes on top of what the shares themselves do, good or bad, and before tax.
- **Sources:** `results/run.json`, the single read. "Every move counted" and all that follows: `results/posthoc.txt` (`scripts/twin_shares_posthoc.py`), computed after the read, deciding nothing.

## Against what?
| Net, bp a day (error), every move counted | against half of each | against the liquid share | against the rare share |
|---|---:|---:|---:|
| All 56 pairs, five places | +1.83 (0.69) | **+0.67 (0.91)** | +3.00 (1.30) |
| Without Gray and Kelly | +1.32 (0.57) | +0.74 (0.41) | +1.90 (1.05) |
| 25 ordinary pairs | +0.86 (0.40) | +0.68 (0.34); +0.56 (0.38) if the other Volvo share is called the liquid one | +1.03 (0.65) |
| 25 without Carlsberg | +0.28 (0.24) | +0.30 (0.26) | +0.27 (0.45) |
| Learning years 2015-2019, all | +0.97 (0.65) | +0.11 (0.61) | +1.83 (1.16) |
| One place of 2,000 €, all pairs | +7.69 (2.51) | **−2.61 (2.73)** | +17.98 (4.28) |

- **The frozen yardstick flatters.** "Half of each class" is nobody's portfolio. A fund or a small holder owns the liquid share; for them the days spent in it add nothing. Of +2.55 before costs, +1.86 are made on those days, +0.69 (error 0.45) while holding the rare share, a third of the time.
- The +7.69 must not be quoted alone: the shares held in that book also fell by 62% at their worst.
- "Liquid" is the class with the narrower spread on 2026-12-23, put on all years; Volvo's two shares tie, and the choice moves the number of the 25 pairs by 0.12. Who holds which class was not measured.

## Does the gap come back? Yes
| Days waited (one skipped) | 1 | 5 | 20 | 60 | 120 |
|---|---:|---:|---:|---:|---:|
| Share of the distance back, middle pair of all (52 with enough days) | 0.9% | 3.8% | **9.7%** | 21.8% | 30.2% |
| Pairs where it comes back | 94% | 90% | 87% | 80% | 80% |
| Middle pair of the 25 (22 with enough days) | 1.0% | 3.6% | 10.5% | 23.4% | 47.9% |

- At these speeds half of a gap takes 125 to 230 trading days to close, six to eleven months. A pair usually stands 142 bp from its habit: a tenth of that in a month is 14 bp, against 64 for one move.
- **Somebody else saw the same speed elsewhere.** Fabio Braggion and Mariassunta Giannetti, British shares with and without votes, 1955-1970, 191 months ([paper](https://www.ecgi.global/sites/default/files/2026-10/fin-375-2013_changing_corporate_governance_norms_evidence_from_dual_class.pdf), table 7): for each point of premium the voting shares earn 0.082 less a month (error 0.020) over the next quarter. A twelfth of the premium a month.

## Hunting for the error
1. **A real loss was left out as a split.** Kelly's voting share tripled and lost nearly half of it again in two days of February 2026 (a buyer had just taken control, [press](https://www.staffingindustry.com/news/global-daily-news/deal-for-kelly-services-class-b-shares-is-106m)). The rule held the other share. The code read the first day, −11,174 bp, as "three for one" and dropped it, while the next day's +6,181 counted. It is the only such day among the gaps held. Played again without any split known: +1.99 (0.68), PAYS too.
2. **The second number is one company.** Carlsberg makes +0.68 of its +1.25 before costs. Without it: +0.28 (0.24), UNDECIDED. Without its best year, 2024: +0.60 (0.45), UNDECIDED. The word is what the protocol says; I would not bet on it.
3. **The first number is several companies.** Without Gray +1.20 (0.62), without Gray and Kelly +1.32 (0.57), without its best year, 2026, +1.59 (0.67): all three still PAYS. Without Gray and Kelly the last two years make nothing (2025 −0.89, 2026 +0.55), and without the best year too (2022) +0.90 (0.61) is UNDECIDED.
4. **Late orders and dear ones** (every move counted). Two days late +1.88 (0.84); **five days late +0.93 (0.70), not seen any more.** Spreads x2 +2.05 (0.70), x3 +1.34 (0.59); the wide spreads of the evening +1.62 (0.72). Ten places +0.79 (0.39), three +2.33 (1.08). **Habit over 125 closes +2.38 (0.75), over 500 +1.21 (0.88), UNDECIDED.**
5. **Are the quotes the real gap? Within 125 bp on six year ends of seven, 240 bp off on the other, for the only two pairs compared; unknown for the 54 others.** On seven year ends where the company's report prints both prices (Carlsberg 2019, 2021, 2022, 2023, 2025; Dräger 2023, 2024) the site's gap differs from the home exchange's by −123, −33, +1, +240, −48, −43 and −51 bp, on gaps of −1,474 to +2,796. For scale, a pair usually stands 142 bp from its habit and a move costs 64.
   Before 2020, Alphabet and News Corp follow New York's closing gap ([dossier](../../docs/methods/twin_prices.md)); Gray, Kelly and Molson Coors, whose rare lines trade little, were compared with nothing.
6. **Learning adds nothing seen.** Habit that moves less habit fixed on all the past: +0.33 (0.92).
7. **Done again by somebody else** (`results/again.txt`). An agent wrote its own program from the protocol's words, before reading my code: +2.47 (1.01) and +0.84 (0.36), against +2.48 and +0.86; against the liquid share +0.66 (0.91); with Kelly's day counted +1.82 (0.69). With my choices switched on, each day agrees to 0.0 bp.
   Where the words leave a choice, the first number goes from 2.0 to 2.6; without the middle of five closes it is +1.75. The second number starts on 2020-03-17, when ten pairs exist: with the days before at zero it is about +0.83.

## What it opens: the rare share only when it is far too cheap (after the read, chosen on these same years)
Seen from the liquid share, what the rare one does in the next 20 days, by its distance from its habit. Before costs; a round trip costs 127 bp in the middle pair. No error is given: the days overlap.

| Distance of the rare share from its habit | under −1,600 | −1,000 | −550 | −280 | −80 | +80 | +280 | +560 | +1,100 | over +1,600 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2010-2019, bp a day | | +5.2 | +3.4 | +1.9 | +0.3 | −0.4 | −0.2 | −5.7 | −17.4 | −41.3 |
| 2020-2026, bp a day | −11.2 | +12.8 | +3.3 | +0.3 | +0.3 | −0.0 | −0.6 | −2.3 | −3.9 | −18.3 |

- The signs agree in both halves of history, the sizes do not (up to five times apart). Under −1,600 (five pairs, since 2020) the rare share kept falling.
- **A rule from it:** sit in the liquid share; go to the rare one when it is 800 bp under its habit, come back at zero; five places. Net against the liquid share, bp a day:

| | 2010-2019 | 2020-2026 | 2020-2026 without Gray and Kelly |
|---|---:|---:|---:|
| In at 800 | +0.40 (0.31), 16 trades | +2.10 (1.31), 39 trades of +462 bp on average, worst −5,854 | +1.76 (0.75), 35 trades of +433 |
| In at 400 / 600 / 1,000 | +0.72 / +0.27 / +0.23 | +1.49 / +2.48 / +1.57 | +0.91 / +1.75 / +1.24 |
| Two days late / five days late | +0.39 / +0.25 | +1.32 (1.30) / +0.53 (1.21) | +1.47 / +0.97 |
| Spreads x3 / of closed hours | +0.23 / +0.36 | +0.89 (1.01) / +1.22 (1.25) | +0.73 / +0.92 |

- **This is a lead, not a result:** its shape and its 800 were read off these years, "liquid" is a label of 2026, and two trades in Gray (+6,841 in January 2026, −5,854 still open) weigh 0.8 and 0.7 bp a day each. It needs prices nobody here has seen, with the real bid and ask.

## What it changes
- **For money:** nothing. AGENTS.md asks for paper first, and against the liquid share the gain is not shown.
- **For the lab:** the yardstick of a holder's strategy is what this holder would own otherwise. Mine was wrong and neither critic of the protocol caught it. The dossier's next rung is the lead above.
- **Forecasts:** F644 the first number PAYS, 0.21 → yes. F645 the second too, 0.05 → yes. F646 more than 10% of the distance back in 20 days, 0.70 → no (9.7%). F647 the moving habit beats the fixed one, 0.52 → yes (+0.33, error 0.92, the same with every move counted).

## What could invalidate it
- **Middle prices.** Nobody trades there. On a rare share the real bid can stand far from the middle for days; one day of spreads, December 2026, stands for seven years.
- **The list is of today:** companies that merged their classes or left are missing; which way it leans is not known.
- **Tax** on each move in an ordinary account, Spain's 0.2% on Grifols, dividends: left out.
- **One dealer's quotes,** private use only: no price of them is committed (their half spreads of one day are, `spreads.csv`).
