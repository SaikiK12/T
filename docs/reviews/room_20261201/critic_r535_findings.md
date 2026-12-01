# Critic report: R535 FINDINGS (gap_breadth_ext_v1)

Page read: `experiments/gap_breadth_ext_v1/FINDINGS.md`. Checked against PREREG.md, DEVIATIONS.md,
results/report.json, results/post_checks.json, results/pair_daily_net_1x.csv, the R535 rows of
docs/strategies/STRATEGY_BOOK.md (A1-A4), and registry/forecasts.csv (F055-F058).

Recomputed from the csv (window 2026-10-01..2026-11-16, equal-weight mean of live pairs, 1x):
47 days, 12 pairs live each day, mean 0.002257%/day, annualized (x365) 0.8238%, NW t (lag 10, Bartlett,
same code as lab/stats.py) 0.2473, iid t 0.1050, 53.2% positive days. The NW value matches report.json.

## Numbers check (every row)

| Page line | Figure | Result |
|---|---|---|
| 3, 15 | Verdict WEAK; +0.82%/yr; NW t 0.25; 53% positive; 47 days; 12 live | OK |
| 14 | Reproduction max gap about 1e-16, day sets and NaN counts match | OK (report.json; post_checks.json `day_sets_match: true`, NaN gaps 0) |
| 15 | iid t 0.10 | OK (0.1050) |
| 16 | 2x −0.53%, 3x −1.88% | OK (−0.526, −1.876) |
| 17 | With last day: −0.50%/yr, NW t −0.16 | OK (−0.503, −0.157) |
| 18 | October +1.29%, November 1-16 −0.07% | OK (+1.287, −0.075) |
| 19 | Ten-pair −0.46%/yr, NW −0.12, iid −0.05 | OK (post_checks ten_pair; iid recomputed −0.052) |
| 20 | Prior 364 days +7.47%/yr, NW 5.26 | OK |
| 21 | Kraken sleeve +10.9%, NW 2.88 | OK |
| 22 | Deribit sleeve +5.05%, NW 2.70 | OK |
| 23 | Bitfinex sleeve −13.5%, NW −1.73 | OK |
| 27-38 | All 12 pairs: 1x %, NW t, 2x, 3x | OK (each checked to rounding) |
| 46 | "t 1.8-3.3" for Kraken and Deribit pairs | OK as NW values (Kraken 2.13-2.95, Deribit 1.81-3.28); see E6 |
| 47 | Bitfinex pairs −8.6% to −17.6% | OK |
| 14 | "frozen bar 1e-12" | OK (PREREG.md Decided) |

## Verdict logic

- Frozen rule: mean +0.82 > 0, so not FADED; NW t 0.25 < 1, so not HOLDS. Verdict WEAK is correct.
- DEVIATIONS.md:31-32 reading rule: decided +0.82 and ten-pair −0.46 differ in sign, so the label
  "carried by the seen pairs" applies. The page applies it (line 1, lines 4-5). The ten-pair row uses
  exactly the two pairs named in DEVIATIONS.md:28. Rule followed.

## ERRORS

**E1. Line 58: "the unseen ten pairs read as faded."** Wrong. Six of the ten pairs carry seen legs.
Kraken's October-November funding was read in R511 and R515 (PREREG.md:90: "was read as a leg in R511").
Deribit's legs were partly seen (PREREG.md:86: "Deribit's legs"). The page says this itself at lines 71-72
("The ten-pair row removes only the two seen pairs, not the seen legs"). Lines 58 and 71-72 contradict each other.
Direction: cleaner story (a clean fade reading the data does not support).

**E2. Line 53 heading "What follows (frozen in the PREREG)", and lines 58-59.** The PREREG freezes only one
line for WEAK: "the cards gain the numbers; no rule changes" (PREREG.md:54). The fade reading and the bearing
on R524 and R527 are not frozen. The heading says they are. Direction: overreads the rule (cleaner story).

**E3. Line 59: "Their forward windows start on 2026-11-19 and 2026-11-25."** The 19th is wrong for both.
registry/rounds.csv:304 gives R524 "from 2026-11-25". R527 combines R524's days on common scored days
(registry/rounds.csv:307), so it cannot start earlier. 2026-11-19 is the journal start of R510 and R523
(PREREG.md, "Why"). The conclusion that the windows do not overlap this one still holds. Direction: neutral.

**E4. Line 73-74: "same archives and parsers as the held files, which reproduce to 1e-16."** Overread, favourable.
The 1e-16 reproduction covers only 2021 to 2026-09-29 (report.json; PREREG.md:32-33 says the merge keeps the
held row on a duplicate). The only check on the October-November copies is the September 2026 rebuild, and
"It read nothing after 2026-09-30" (PREREG.md:34-36). So no check touches the Oct-Nov rows of Binance, Gate or
Bitfinex. The sentence makes them look validated. Direction: favourable.

**E5. Lines 41-42: "The portfolio's level fell from +7.5% a year to about +0.8%" and "That is a drop of about 90%
against the prior year."** Overread. Recomputed: NW standard error of the 47-day level is about 3.3%/yr, so the
95% interval is about −5.7 to +7.4. The prior 7.47 sits at its edge. The difference between the two levels is
z about 1.8 (two-sided p about 0.07, NW). The page's own next sentence says 47 days are too few. The
−30%/yr decay (STRATEGY_BOOK.md:59) also implies about 6.0%/yr at this window's centre, not 7.5, because the
comparison is not time-adjusted. The sign (lower) is supported. "Fell" and "90%" are stated more firmly than
47 days allow. Direction: cleaner story (decay).

**E6. Lines 46 and 50, and the pair rows of the table (27-38), and STRATEGY_BOOK rows line 54 and line 67:
t values are NW only.** Overread, favourable. The pair series have strong negative lag-1 autocorrelation
(Kraken+HL −0.43; Kraken pairs −0.37 to −0.43; Deribit+HL −0.41; portfolio −0.61). Negative autocorrelation
inflates NW t above iid t. Recomputed:
- Kraken+HL: NW 2.44, iid 1.20 (the page's "t 2.44" on line 50 is about double the iid value);
- Kraken pairs: NW 2.1-3.0, iid 1.2-1.9;
- Deribit pairs: NW 1.8-3.3, iid 0.8-1.3.
DEVIATIONS.md:56-57: "The FINDINGS reports both t's for the window." The page does this only for the portfolio
(line 15). The money pair's t is quoted without its iid value. Direction: favourable to the money pair.

**E7. Lines 40-52 ("What it says").** Omission, favourable. PREREG.md:66-67: "measured Kraken costs are 15-20 bp
... so the 2x and 3x rows are the realistic ones." The decided portfolio at 2x is −0.53%/yr. That figure appears
only in the table (line 16). The text gives only 1x results and the money pair's 3x value (+3.5%). A reader of
the text gets the 1x story. Direction: favourable (the realistic-cost negative is left out of the text).

**E8. Lines 48-49: "so this agrees with R533 ('the floor cannot be told from Kraken')."** Selective, favourable.
docs/LESSONS.md:134-135 (L069): "The labelings that beat it all combine Bitfinex with two floored venues." The
Bitfinex sleeve lost here (−13.5%/yr, line 23). So R533's surviving labelings include the sleeve that lost, and
the page cites R533 as agreement without saying so. Direction: cleaner story (venue-specific reading kept clean).

**E9. Line 43: "(`docs/strategies/STRATEGY_BOOK.md:58`)."** Wrong line. The decay text ("l'usure : environ −30 % du
niveau par an") is on line 59, in card A1's "Maillon faible" row. It describes card A1's Kraken + Hyperliquid
book, not the twelve-pair portfolio. Direction: neutral.

**E10. Line 68: "The power at full strength was about 0.69 for t ≥ 1 (DEVIATIONS item 5: expected t 1.56)."**
Mismatch. DEVIATIONS.md:49 gives expected t "about 1.56". The 0.69 is the value PREREG.md:62 gives for t 1.50.
At t 1.56, P(t ≥ 1) is about 0.71. Direction: neutral (small).

## WEAK points

**W1. Line 41, "fell":** the 364-day comparator is not on the same pairs. Kraken pairs are live only 303 of the
364 days, so the prior-year average mixes 8-pair and 12-pair days. Like-for-like: prior year on the 303
twelve-pair days +9.33%/yr; prior year ten-pair row +6.86%/yr, against −0.46%/yr now. The drop survives, but the
page should say the comparator mixes pair sets.

**W2. Lines 45-49, "the sleeves split by venue, not by design":** the design is the same for all twelve pairs,
so "not by design" is fair. But there are three sleeves. The four pairs in a sleeve share the floorless leg and
move together. "What pays is venue-specific" rests on about three independent units, not twelve.

**W3. Title (line 1), "earned about nothing":** true at 1x only (+0.82%). At 2x it is −0.53%, at 3x −1.88%
(line 16). The title leads with the most favourable cost level.

**W4. Lines 5-9 (data timing):** the Binance November archive appeared at 07:32 UTC and was fetched at 07:38, on
the run day. The page does not say when Gate's November archive was listed, though DEVIATIONS.md:44 and PREREG.md:33
require both listed before the fetch. DEVIATIONS.md:44 also records that Binance's klines are written before its
funding check. The page does not mention this. Not checked here: the fetch log (the journal is out of scope).

**W5. Lines 64-65 (forecasts):** the page quotes F056 at 0.22 and derives "about 0.35" for WEAK. DEVIATIONS.md:53-54
corrects P(FADED) to about 0.25 and keeps F056 as written. With 0.25 the residual is 0.32. The page does not mention
the correction. The registry is consistent (F056 is scored as written).

**W6. Forecast resolutions (registry/forecasts.csv:57-59).** F057 (HOLDS) and F058 (FADED) both resolve 0, which is
correct: the event wording names the 12-pair decided statistic (mean > 0, NW t ≥ 1 for F055; mean ≤ 0 for F056),
and the decided mean is +0.0023%/day. The F058 note cites the ten-pair row (−0.46%/yr). That row is not the event's
statistic. The note should say so, to avoid a reader scoring F056 on it.

**W7. Strategy book.** The R535 rows (STRATEGY_BOOK.md:54, 67, 76, 90) match the FINDINGS numbers. Row 90
("porté par les deux paires déjà vues") matches the DEVIATIONS item 2 label. Rows 54 and 67 give NW t only (see E6).
Row 76 says Bitfinex + Binance is "non vu". That depends on the seen-rounds search (DEVIATIONS.md:18-22), which I did
not rerun. Not checked.

**W8. Not checked:** the 15 input hashes. Three (run_gap_breadth_ext.py, lab/stats.py, fetch_gap_ext.py) match
PREREG.md:107-119 now. The other twelve were not re-hashed. PREREG.sha256 matches PREREG.md (8ad898c0).

## Verdict

Every number in the tables is right and the frozen WEAK verdict is correct, but the prose overreads: it calls the
ten pairs unseen, presents "fell by 90%" and a money-pair t without its iid value, leaves the realistic 2x result
out of the text, and says the copies reproduce when only held-period data was checked.
