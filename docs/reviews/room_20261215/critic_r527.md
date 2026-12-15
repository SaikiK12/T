# Room critic on R527's look-1 FINDINGS (2026-12-15): two passes, kept as written

Two Haiku critics read `experiments/gap_combo3_fast/FINDINGS.md` before it reached the owner. Their reports are copied
below as they returned them. Then comes what I checked and did. The numbers they computed on the lanes' journals (the
start-up days, and R510's rule on R509's first 26 days) are theirs. I did not repeat them, so the look into R510's and
R521's windows grew no wider. They are filed here so that the FINDINGS can cite them.

## Pass 1 (NOT READY: four blocking items; all numbers correct)

> Reproduced: `read_combined_gap3_fast.py` returns {"common_scored_days": 20, "look": 20, "verdict": "PASS"} in the
> scratch copy. Detail script output matches.
>
> **1. Numbers.** No mismatches. Every table cell and bullet matches the script output (bp/day = value x 1e4; %/yr =
> mean x 365 x 100):
> - fund 1.708 bp = 6.24 %/yr, NW t 5.18, cum +0.342%, 19/20 positive. net 2.027 bp = 7.40 %/yr, t 1.66, cum
>   +0.405%, 13/20.
> - Kraken+HL fund 4.638 / net 4.760 bp (16.9 / 17.4 %/yr), t 5.16, cum net +0.952%, 14/20 net positive.
> - Deribit+HL fund 0.498 / net 1.291 bp (1.8 / 4.7 %/yr), t 1.44, cum net +0.258%, 10/20.
> - Bitfinex+Binance fund -0.011 / net 0.030 bp (-0.0 / 0.1 %/yr), t -0.05, cum net +0.006%, 8/20.
> - Kill-switch minima on common days: Kraken -0.179%, Deribit -0.235%, Bitfinex -0.086%.
> - Worst combined net day -13.32 bp (11-30), best +16.47 bp (12-01).
> - First/last ten fund: 1.02 and 2.39 bp.
> - go_real inputs: combined mean 2.03 bp, hit 0.65, worst -0.133%; Kraken net mean 4.76, hit 0.70, worst -0.237%.
> - Cash 4.13% = 1.13 bp/day.
>
> **2. The 11-26b block.** Line 138 says "R527 at 20 days (10.9%): blocked; at 30 days its own row decides." No
> reading releases it today. FINDINGS is right to block; it should quote line 138. The 10.9% reproduces with an
> implied prior π about 0.44. 30-day look: with the same prior, the floor for a pass exactly at the bar (t 3.0, df
> 29-30) is 8.8-9.0%, below 10%.
>
> **3.** decide() loops `for k in done` and returns at the first passing look, so at n=30 it still returns (20, PASS).
> The 30-day check is not in the frozen inputs and does not exist yet.
>
> **4. Arithmetic.** SE 9.5 x sqrt(30/20) = 11.63 %/yr. Posterior with prior 5 +/- 5 and observed 17.4: 6.94%.
> Observed-t floor at t 5.18 is 0.16-0.18%.
>
> **5. Lean toward a cleaner story.** "The level rose" is a 20-day comparison stated as fact. The cash comparison is
> on fund; on net the combined beats cash by 0.90 bp/day with t 1.66. Deribit net is 1.29 bp/day, above cash.
> go_real's min_scored is 20, so n 20 passes at exactly the minimum. **Window:** the common window starts 11-26
> because Bitfinex starts then. It drops the start-up days of the other two lanes: Kraken 11-20 at -8.7 bp fund,
> Deribit 11-23 at -20.3 bp, 11-24 at -1.0, 11-25 at -0.0. On all 23 Deribit days, fund is -0.49 bp/day (NW t
> -0.51).
>
> **6. Missing.** B1: R510's own rule (LOOKS {1: 30}; passes at fund t >= 2.5 and cum net > 0) is applied to the
> same R509 book. **R509 already has 26 of its 30 look-1 days: fund t 4.73, mean 4.06 bp, cum net min -0.128%, no
> kill.** So R510 is very likely to PASS on about 12-19. Addendum 12-09 point 4 says R510's PASS also needs the
> owner's access first. B2: the 6.9% clears the central bar of 5.55% (4.23% with recovery); under 7.9% it is not
> cleared. B3: "$2,000" (PREREG) against "€2,000" (decision doc). B4: the 30-day look has no frozen code.
>
> READY or NOT READY: NOT READY (B1-B4). Numbers are all correct.

## Pass 2 (NOT READY: seven blocking items)

> 1. Freeze not committed: an uncommitted hash proves no pre-commitment, and the robot runs the committed backup.
> 2. €/$ unreconciled in owner-facing text (backup texts; decision doc lines 38 and 46). The claim that $2,000 is
>    stricter rests on an unsourced FX assumption. State the rate, or use min($2,000, €2,000 at the day's rate).
> 3. Leverage text looser than §3 for Kraken (decision doc line 49: "Kraken account 1.5x only at the EEA 5%
>    maintenance, otherwise 1x").
> 4. R510 overclaim: "very likely to pass" has no probability in the ledger, and the critic's 26-day figures are in
>    no room report in the repo. File them with path:line or remove "very likely"; write "leaning".
> 5. B2 consequence: the posterior is above the central bars, yet the page says "Stake 1 stays a calibration".
>    Decision doc lines 180-182 say a calibration stake is possible "but not as an expected gain over cash" when the
>    net is below the bar. Say which applies.
> 6. The 30-day "not blocked" (9.0%) is a knife-edge: the floor crosses 10% at π ≈ 0.40 (10.45%); 9.7% at π 0.42.
>    The implied α is about 0.039. Give α, the π sensitivity and a path for "my run".
> 7. "A verdict is final (PREREG)" against a 30-day look that can return NOT CONFIRMED or FAIL: one dated sentence.
>
> Minor: print look null during RUNNING; the backup's docstring says reads are count-gated; "Deribit lane" is the
> Deribit + Hyperliquid pair; cite the critic's start-up figures; give € a day on the stake; recheck the robot's
> page after the commit; name the FX rate.

## What I checked and did
- **Pass 1's numbers.** These are the figures I had computed (`r527_detail.py` on the branch head `1a6e7b9de`); the
  critic reproduced them all.
- **Harvey floors, my run** (`floor_check.txt` beside this file): 11.1% at 20 days and 9.0% at 30 days, at
  π 0.44. The 30-day floor is 10.5% at π 0.40. The table fixed π 0.44 on 11-26, before any data, so the rule reads
  9.0%: not blocked. The margin is thin, and the page says so.
- **Both passes' blocking items are fixed** in the FINDINGS, in the mapping's addendum 2026-12-15 and in the robot's
  French texts. The FINDINGS lists each fix. The freeze is committed with this file.
- **Not taken:** a probability for R510 in the forecast ledger. It would be written after 26 of its 30 days were
  seen, and the ledger scores only forecasts made before the data. The page says "leaning" and gives the reason.
