# Critic R533: mechanism_placebo_v1 FINDINGS vs report.json and PREREG

Checked: FINDINGS.md against results/report.json and PREREG.md (sha 084647c2 matches PREREG.sha256; commit 092ba4cf
touches the experiment folder). Scratch script: /tmp/claude-0/-home-user-T/a4c99094-0eba-54d5-9f6a-3abc85cabed2/scratchpad/chk533.py

## 1. Numbers (all match)
- ok, lines 12-14: C +8.57 (JSON 8.5655), rank 4, p 4/35 = 0.114 (JSON 0.1143), placebo values 12.51, 10.81, 9.22 match
  the first three of placebo_all_C above 8.5655.
- ok, lines 19-39: all 21 pairs' full-window ann, NW t, common ann and trades match the JSON after rounding. Checked
  every row, including bitfinex+binance -5.53, bitfinex+gate -6.67, gate+kucoin 32.40, binance+kucoin 22.52.
- ok, lines 43-45: group means 9.07 (12 pairs), 13.71 (6), 0.50 (3) match groups_common.
- Note: the table column "NW t" is the full-window t (t_nw_1x). The common-window t is not shown. Add it, since
  line 62 relies on significance (see 4c).

## 2. Contrast arithmetic (common window; all ok)
- Kraken: floor mean 29.204, same-design mean -0.666, contrast 29.869. Text: +29.2, -0.7, about +29.9. ok.
- Bitfinex: floor mean -4.731, same mean -1.320, contrast -3.411. Text: -4.7, -1.3, about -3.4. ok.
- Deribit: floor mean 2.730, same mean 3.492, contrast -0.762. Text: +2.7, +3.5, about -0.8. ok.
- Mean of the three = 8.566 = contrast_C_pct. ok.
- Kraken's +29.9 is 9.96 points of C on its own. Bitfinex and Deribit subtract 1.14 and 0.25. The "from Kraken alone"
  wording (line 48) is fair as arithmetic.

## 3. Verdict and reported vs decided
- ok, verdict NULL is right. C > 0 holds; p = 4/35 > 2/35 fails. PREREG line 38 and FINDINGS line 13 agree.
- ok, the decided table (lines 9-14) and the reported tables (16-45) are kept apart.
- weak, lines 6-7: "R525's twelve ... match its report within 0.01 point (the run's check passed)". report.json has no
  reproduction field, so this cannot be verified here. Cite the check's output or drop "passed". PREREG line 43-44
  makes it a gate.
- error, line 60 and PREREG lines 61-66: the FINDINGS omits both pre-registered magnitude predictions.
  - PREREG line 65 predicts design gap at C +5 to +15. Observed C +8.57 is inside it.
  - PREREG line 66 predicts dispersion at C near 0. Observed +8.57 is not near 0.
  So the magnitude fits the design-gap prediction and cuts against dispersion, while the rank (4th) fits neither
  strongly. The FINDINGS then adopts dispersion (line 60) and never mentions the magnitude result. Fix: state both
  predictions and the observed C, then say the rule gives NULL and the magnitude does not settle which story holds.

## 4. Prose beyond the tables
a. error, lines 54-56, "Venues without a design gap pay at Kraken's level." Quote: "gate+kucoin +32.40% and binance+kucoin
   +22.52%". Those are 2 of 6 floor x floor pairs. The other four are 5.3 to 9.8 (median 8.0), and the floor x floor
   group mean is 13.7 against Kraken's floor-pair mean 29.2. Fix: "Two of the six floor x floor pairs pay at Kraken's
   level (32.4, 22.5); the other four pay 5.3-9.8."
b. error, lines 55-56, "What the paying pairs share is a venue whose alt coins carry extreme funding (Kraken, KuCoin),
   not a missing interest term." No funding data enters report.json, so this is inferred. KuCoin does not make a pair
   pay: bitfinex+kucoin -1.70, deribit+kucoin 2.32, hyperliquid+kucoin 9.77 on the common window. Fix: label it a
   hypothesis, or drop it, and name the test that would show it (a funding dispersion measure per pair, against the
   common-window net).
c. error, line 60, "The edge is cross-venue funding dispersion. It is largest where one leg sits on a venue with thin
   alt coins." Dispersion was the alternative the PREREG left untested (line 66, and line 39 by its gloss). Also see 3.
   Fix: "Not tested here: the edge may be funding dispersion (PREREG alternative)."
d. weak, line 53, "Kraken is special; the floor is not." The evidence is the Bitfinex and Deribit contrasts (-3.4, -0.8)
   and the floor x floor group (13.7) beating floorless x floor (9.1). "Kraken is special" is a description, not a
   test. Fix: show the group means beside the sentence and write "not separated by this test".
e. weak, lines 62-63, "Bitfinex has lost money in every floor pairing over the last ten months (-1.7% to -6.7%)".
   These are point estimates. Common-window NW t: binance -1.88, gate -2.15, hyperliquid -2.54, kucoin -0.68. Fix:
   add the t values, and "negative point estimates, none clearly significant".
f. weak, lines 58-59, the quote "The faille is a property of venue design" is cut at a comma. The source line
   (gap_breadth_v1/FINDINGS.md:47) continues ", not of a pair." That qualifier is what makes this placebo the right
   test. Fix: quote the full phrase.
g. weak, lines 64-66, "What it does not change ... the forecasts." Not checked here. PREREG line 75 wrote
   P(PASS) about 0.28 and the registry must score it. Fix: name the forecasts.csv row and its score, or write "pending".
h. error, lines 76-77, the costs. The quote "KuCoin costs 79-104 bp a side at $5k (book_costs_v1/FINDINGS.md:53)"
   matches line 53. The same line gives 26-30 bp a side at $1k, so the 7 bp assumption is below every KuCoin band the
   source gives. The error runs in favour of the KuCoin pairs. The report has no cost stress: "2x" and "3x" in the JSON
   are leverage, not costs. Fix: quote both bands, say the 7 bp is below both, and compute the break-even or run a
   cost stress before "the lead may not survive" is left open.

## Direction of errors
- 4a, 4b, 4c and 3 push toward the new dispersion story and toward Kraken-level pairs being general.
- 4h pushes toward the KuCoin pairs surviving costs.
- 4e and 4d are consistent with the NULL and are mostly calibration (missing t values, missing qualifiers).

## Not checked here
- Reproduction log for R525 (3, line 6-7); forecasts.csv (4g); the registry queue item Q3 (line 78); the R524/R527
  claims (line 63).
