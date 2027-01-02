# ERRATA: `resting_1x_v1` (R1457)

The frozen page `PREREG.md` is unchanged. Its goal is time order, first come first served.

The first runner, `scripts/run_resting_1x.py`, sorted served fills by `minute` before `bar`. That minute is counted from the start of the fill's own four-hour bar, so the sort was not time order. The release check could also count a line that had not opened yet. That was a mechanical bug, not a new rule.

The corrected walk is `scripts/run_resting_1x_ordered.py`: sort by bar, then minute, then coin, then side, and hold a line only after it has opened. The frozen runner is left as frozen. Both figures are in `results/insample.txt`: the old line marked wrong order, +1.76 EUR a day, and the corrected line, +2.23.

Label for the published 4.32: leverage 1, in-sample only, young venue (trade.xyz), excluded from real-money ranking; not a new lane. The shrink study gives 0.08 for young venues. R1458, the forward companion, is withdrawn before any read under CLAUDE.md rule 8. R1425 keeps its own 8 June read.
