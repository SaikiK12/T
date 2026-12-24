# R594 `vol_slope_v1`: being on the side the slope of volatility pays left nothing sure

**Answer by the frozen rule: UNDECIDED.** Read once, 2026-12-24 ([protocol](PREREG.md), [output](results/run.txt), [after the read](results/after.txt)). A contract on bitcoin's 30-day volatility that pays the slope each day, held on the side that is paid, 28 November 2021 to 29 September 2026:
**+6.7 bp a day after costs, t 0.61 (error 11).**

| For 2,000 € held (1,767 days) | bp a day | € a day | months above zero | worst month | best month |
|---|---|---|---|---|---|
| **bitcoin, after costs** | **+6.7** (t 0.61) | **+1.33** | 61% | −1,318 € | +1,108 € |
| before costs | +14.3 (t 1.34) | +2.86 | 64% | | |
| costs doubled | −1.0 | −0.20 | 58% | | |
| since December 2024, slope read in the options | −3.1 (t −0.22) | −0.62 | 55% | −1,318 € | +698 € |
| ether, after costs (beside) | +9.5 (t 0.94) | +1.91 | 58% | −1,166 € | +961 € |
| always short, bitcoin (its size could be guessed before the read) | +22.1 (t 1.98) | +4.42 | 66% | −945 € | +1,108 € |
| always short, ether | +6.0 (t 0.56) | +1.19 | 56% | −1,126 € | +961 € |
| cash | 1.2 | 0.24 | | | |

**All of it comes from the days whose slope is rebuilt** (+12.6 a day before December 2024, −3.1 since). 2022 makes 83% of the total and the best month 47%. Worst day −36%, best +38%, skew −0.5. The euros are for 2,000 € of contract; at the fifth of the capital the protocol allows, 0.27 € a day. The second program gives +9.3 a day (t 0.86) and +7.8 on ether: same answer.

## What it teaches
- **Bitcoin's index moves the way the slope says, on the days with real options.** For 1 of slope, 1.63 the next day (error 0.32); 1.38 (0.38) once the index's distance to its means of 5 and 20 days is taken out. On ether 1.10 (0.32), then 0.68 (0.63): not told from the plain return to the mean.
  On the rebuilt days nothing is left of the slope beside that return (−0.04 on bitcoin, 0.30 on ether, errors 0.66 and 0.49). The link explains 1% of the daily moves. On the S&P 500, David Simon and Jim Campasano found no such link.
- **So the side that is paid was not paid for nothing.** On bitcoin the days long lost 48 bp each and turning did worse than always short by 15 bp a day (t −1.54); on ether the days long made 2.5 and turning added 3.3 (t 0.26).
- **What remains on bitcoin is a constant:** the index moves by 7 bp a day on average where the slope says 31. That is the known premium of selling insurance (R409, R592), on the same years, with a worst day of −39%.
- **Seen on the way, not a result of this test: the index has a week.** From 09:00 UTC to 09:00: Thursday −186 bp, Friday −51, Saturday +126, Sunday +163 on bitcoin; −147, −19, +116, +143 on ether (errors 18 to 36). A window of 30 days that loses a Thursday and gains a Saturday holds less expected movement.
  Whether a real contract leaves that to somebody is R595.

## What weakens it
- 1,099 of the 1,767 days use a slope rebuilt from the index's level and realised volatility: a rule on the index coming back to its mean.
- The power was small: 49% if the index did a quarter of what the slope says, 4% if it did all.
- The cost rests on one look at the spread and an assumed fee. The second program's figure was printed, not saved in the repository.
- The real contract (`mkts:BVIV`) pays what its buyers and sellers leave between its price and its index, not this slope. Nothing of it was opened.

## Consequence
No stake and no paper lane on the slope. The measured line since December 2024 (bitcoin's index next moves by −37 + 1.63 × slope, bp a day; errors 18 and 0.32) is kept as the fair payment to compare with what the real contract charges, not before 2027-01-20, with its own frozen page.
