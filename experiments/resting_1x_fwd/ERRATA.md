# ERRATA: `resting_1x_fwd` (R1458)

The frozen page `PREREG.md` and the frozen runner `scripts/run_resting_1x_fwd.py` are unchanged.

The frozen look printed the word and costs twice and three times. Page line 21 also promises, with no word: without the five best closures, without the largest coin, the uncapped R1425 account, and cash at 0.24 EUR a day. The corrected look is `scripts/run_resting_1x_fwd_fixed.py`. It uses the corrected time order of `scripts/run_resting_1x_ordered.py`.

The served capped figure +1.76 EUR a day on the frozen page was the wrong-order in-sample line of R1457. The corrected served figure is +2.23 EUR a day, in `experiments/resting_1x_v1/results/insample.txt`. The candle-book design figure +2.13 is unchanged: those fills already carried the bar in their sort key. No 2027 data was read.

The 8 June 2027 look runs `python scripts/run_resting_1x_fwd_fixed.py look`, not the frozen runner `scripts/run_resting_1x_fwd.py`. Both write `results/look.txt`, and whichever runs first blocks the other. The frozen runner is superseded and must not be run. It is left unchanged because it is frozen. The corrected runner is the one that writes the look.

`experiments/resting_1x_fwd/inputs.json` is frozen, so the corrected runner, the ordered walk, and their tests are pinned in the sibling file `inputs_fixed.json`. `scripts/frozen_inputs_check.py` reads that sibling.
