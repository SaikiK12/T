# Critic R532: closeclock_v2 FINDINGS and the 11-26 reflection (numbers first)

Checked 2026-11-30 against report.json, PREREG.md (sha matches PREREG.sha256), letf_aum.md, letf_papers.md, and
klines_1h recomputed. Journals not opened. Nothing edited.

## A. FINDINGS.md vs report.json and PREREG.md
Numbers: all FINDINGS table values and by-year money lines match report.json (rounding, signs). BTC post close se =
b/t = 0.00940; 95% = b ± 1.96·se = [−0.0213, +0.0156], matching "−0.021 to +0.016".
Frozen rule: PASS needs (1) BTC t ≥ 2.5 and b > 0: fails (t −0.30); (2) BTC b above placebo: fails (−0.003 < +0.017);
(3) ETH b > 0: holds (+0.0027). Verdict NULL: correct.

- **E1 error, FINDINGS:13**, "All three conditions fail." Quote: "All three conditions fail." Condition 3 holds.
  Fix: "Conditions 1 and 2 fail; 3 holds; NULL follows from 1." Direction: cleaner (overstates the null).
- **E2 error, FINDINGS:8-11**, the decided table includes "Close hour, controlling for ES's close hour". PREREG:53-56
  lists it as reported, not decided. Fix: move it to the reported table.
- **E3 error, FINDINGS:1**, title "leaves no footprint in bitcoin's close hour". A null slope with CI to +0.016 shows no
  footprint of the predicted size, not none. Fix: "no footprint of the predicted size." Direction: cleaner.
- **E4 error, FINDINGS:36**, "The class is answered for crypto at today's size." One decided test, two coins, one venue,
  power about 0.55 at t ≥ 2.5 (PREREG:65). Fix: "The decided test on BTC/ETH perp hourly bars is NULL."
- **E5 error, FINDINGS:38-39**, "The equity effect ... comes from stocks where the same demand is a large share of volume."
  Barbon's regressor is in ADV units (letf_papers.md:47); no bitcoin demand/volume ratio is measured (letf_aum.md:118,
  "not gathered"; PREREG:27, "assumed"). Unlike quantities. Fix: state both units and label the crypto share assumed.
- **E6 weak, FINDINGS:38**, "Bitcoin absorbs that without a visible close-hour footprint." Fix: "no visible footprint
  at the size tested."
- **E7 weak, FINDINGS:14-15**, "excludes most of the range." The upper bound +0.0156 is below 0.02: it excludes all of
  0.02-0.05. Fix: "lies below the whole predicted range."
- **E8 weak, FINDINGS:27**, "after the 31.4% tax": no file gives 31.4%. Fix: cite or label assumed.
- **E9 weak, FINDINGS:22**, bold on the reported "−11.2 (t −3.35)" reads as decided. Fix: unbold.
- **E10 weak, FINDINGS:30**, "Overnight, post hoc": PREREG:56 registers it as reported. Fix: "reported, read after the run."
- **E11 weak, FINDINGS:18-22**, the pre-to-post change (PREREG:54) is missing. Fix: add it or write "not computed."
- OK: placebo logic, pre-period numbers, money rule gross ≈ −0.2 bp, F048/F049 values.

## B. Reflection numbers table (rows 1-8, plus 9-11 as they stand)
Recomputed from data/klines_1h, America/New_York, weekdays, hour 15 = bar open at 15:00 NY:
- **Row 1 ok:** BTC medians $780.9M (2024), $666.2M (2025), $364.8M (2026, 195 days).
- **Row 2 ok:** ratio to the median of all weekday hour bars: 1.35, 1.22, 0.97, 1.01 (2021). Fix the label "median hour."
- **Row 3 ok:** ETH $285.4M, $587.8M, $282.4M.
- **Row 4 weak:** 2.73 / 2.25 / 2.40% match the open-of-16:00-bar definition. Close-to-close gives 2.66 / 2.22 / 2.42%.
  Label reads "16:00-to-16:00 daily return." Fix: state "open of the 16:00 bar" (the PREREG's P(d,16) definition).
- **Row 5 ok:** 0.56 / 0.47 / 0.46%; 0.92% (2021).
- **Row 6 weak:** 144 / 122 / 79 match the open-based definition; close-based gives 135 / 115 / 84. Same label fix.
- **Rows 7-8 ok:** closing_momentum_v1/FINDINGS.md:17-20 (B 2018-26 +0.78, t 0.76; NULL at line 3); clockflow_v1
  FINDINGS.md:1-6 (p 0.31, 0.87). Column headers and R528 = this experiment not checked.
- **Row 9 error, line 23:** "BITX $577M on 11/27". letf_aum.md:17 has $584,658,373.94 as of 11/24, and no 11/27 figure
  appears in the file. The same $577,350,424.80 is in PREREG:23. Fix: cite the 11/24 figure with path:line, or add
  the 11/27 fetch to letf_aum.md. Other row-9 values match: $28-34M, ether $12-17M (12.41 / 16.84), MSTR $12-22M.
- **Row 10 error, line 24:** quoted "32% of the impact of leveraged ETF rebalancing is reversed at the next open". The
  verbatim line (letf_papers.md:62) says "a third of the impact of leveraged ETFs is reversed at the next open"; "32%"
  appears only in the reader's summary (letf_papers.md:89). Fix: quote the paper's words. Direction: messier-for-null,
  favours the mechanism. "No decay across rolling windows" is the reader's reading of "fluctuating between 40 and 60"
  (letf_papers.md:69): weak.
- **Row 11 ok:** matches report.json and FINDINGS.

## C. Reflection Fermi section vs letf_aum.md
- **C1 ok (corrected):** 2x BTC funds $0.9bn (BITX 584.7 + BITU 296.7 + BTCL 17.5, letf_aum.md:17,18,21). Line 68 states it.
- **C2 error, line 70:** "a few percent of Binance's perp alone." $85-100M / $365M (2026) = 23-27%; / $781M (2024) =
  11-13%. Fix: "11-27% of Binance's perp alone." Direction: cleaner (makes the flow look small).
- **C3 error, line 70:** the gross demand is tested against the 0.5% stop. CLAUDE.md step 4 uses the net forced trade.
  Labelled gross, but the rule is net. Fix: "stop test not run: net not measured."
- **C4 error, line 95:** "The gross Fermi slope (0.03-0.06) gives t of about 3 to 6." Stale: §4 now gives 0.02-0.05
  (line 76-77). With se 0.009: t 2.2-5.5. Half-offset (0.7 of impact, slope 0.014-0.035): t 1.6-3.9, not "2 to 4.5."
  Direction: messier-for-null (inflates power).
- **C5 weak, lines 65-66, 75:** liquidity "$0.4-0.8bn" is 2024-25; the 2026 perp hour is $0.37bn, so 3-4x gives
  $1.1-1.5bn, not $1.5-3bn. V_day moved from $50bn to $30-36bn (assumed) with no note. Fix: name the year, note the change.
- **C7 error, line 49:** "The reset is priced at the 4:00 pm New York NAV ... (the room will quote the prospectus)."
  letf_aum.md:59 says "Assumed, not verified in a prospectus"; prospectuses not opened (lines 4, 10). Fix: "assumed."
- **C8 error, line 51:** "creations and redemptions ... (to be quoted by the room)." letf_aum.md:70-71: the 4 pm NAV is a
  search snippet, not verified. Fix: "assumed; not read."
- **C9 error, lines 116-118:** "The spot ETFs' benchmark window ... is the same hour, so it is covered by the same null."
  letf_aum.md:63-67: the window is not stated; 3-4 pm is "assumed until the PDF is read." The R532 test used Binance perp
  bars, not ETF flows (unlike quantities). Fix: "untested for ETF flows."
- **C10 weak, lines 30-32:** "a small share of its close volume" has no source; "(to be sized in §2.4)" is stale. Fix both.
- **C11 weak, line 58:** "dealers pre-hedge, and front-runners trade before 16:00." No source. Fix: assumed.
- **C12 weak, lines 113-115:** "below most of the Fermi range" (the interval lies entirely below 0.02); "absorbs ...
  without a footprint" (as E6); "loses its cost exactly" (gross −0.2 bp: "about 0" is right, "exactly" is overprecise).

## D. Direction and gaps
Most errors favour a cleaner story (E1, E3, E4, C2, C9). Two favour the mechanism: the 32% quote (row 10) and the
inflated power (C4). The $4bn draft (C1) favoured it and is corrected in the text.
Not checked: letf_papers.md beyond the quoted lines; R185; the "90% of my errors" record.
