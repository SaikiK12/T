# FINDINGS: two_clocks_fwd (R1406)

**Look 1, read 2026-12-25 06:30 UTC: CONTINUE. The summer's gain did not show on the autumn's nights.** Openings of 1 October to 10 November 2026: 27 could trade, 13 did, mean −4.3 bp a night after costs (t −0.43), −0.5 before costs. Output: `results/look1.txt`; page sha `7d4c8258…`, pushed in `07609e3ec` before the read.

| 2,000 €, one dollar of legs per dollar | € a calendar day |
|---|---|
| Summer, seen (June to September, R1405) | 1.98 |
| Autumn, never seen (41 days, 13 nights) | **−0.27** (−11 € in all; 6 nights won of 13; worst −10 €) |
| Cash | 0.24 |

- **What it says.** If the gain of June to September (+22.6 bp a night) were still alive, a mean this low would come about once in 20; if half of it were, about once in 6 (critic with a second program: same 13 nights, every figure to 0.1 bp).
- **What it does not say.** Thirteen nights cannot show that nothing is left. The 14 other openings had a distance under 15 bp; no candle was missing.
- **With R468:** fading the Korean contracts' own night move also went from +54.5 bp (April to August) to −13.0 (September to 10 November), neither far from chance (p 0.12 and 0.69). Two readings of the same place, on partly the same nights, lean the same way.
- **Not read:** anything after 10 November, and the payments between contracts (0.0 bp on average in R1405).
- **Next:** look 2 on 9 February 2027, at recorded quotes, by the frozen page. No money.
