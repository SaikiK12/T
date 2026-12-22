# R569 kraken_fast_v1: does reading the gap faster, or holding 5 pairs instead of 20, pay on Kraken in nine unread months?

**Status: frozen when `PREREG.sha256` exists.** Written 2026-12-22. Every funding and price row it will read is dated 2026-10-01 or
later. Some of those rows are already on disk (Kraken, KuCoin and Hyperliquid to 2026-12-22, for other lanes); none has been opened here.
One read, in July 2027. Two trials.

## 1. The question
R565 passed, and nearly all of its gain sits on the four pairs that hold Kraken (+1.86 bp of capital a day against +0.23 elsewhere).
R568 then found the hand-set version of the rule worth nothing on 659 coins Kraken does not list. So either Kraken is special (its funding
moves faster than a 14-day mean can follow), or five months were lucky. Only new days on Kraken can say which. The number of slots
is the same kind of question: 5 beat 20 on every Kraken pair, on days already read.

## 2. What the lab already knows (days 2026-02-15 to 2026-09-30, `dev.txt`, all spent)
- R565's rule minus the fixed rule, 20 slots, 2x: +1.76 bp a day on 228 days (t 3.1 by 14-day blocks); +3.16 Binance, +1.81 Gate, +1.53
  KuCoin, **+0.54 Hyperliquid**, the only pair the owner can hold both sides of today. One day late: +0.72 (t 1.4).
- Fixed rule, 5 slots minus 20, 3x: +3.85 (t 2.8); +2.23 on Hyperliquid; July 2026 was −0.7.
- R509 follows the fixed rule on Kraken + Hyperliquid from 2026-11-19, in paper; this lane neither reads nor changes it.

## 3. Mechanism
Who pays: leveraged longs, through funding formulas that differ (Kraken's has no interest term: R507, R508). The rule changes only how the
gap is harvested. Assumed, not shown: that Kraken's gaps open and close in days, so a slower mean enters late and stays late.
Barrier: small capacity and margin on two venues; nobody needs to be absent for the gap to exist.

## 4. The books (`scripts/run_kraken_fast.py`; engine `lab/xfund_v2.py`; rule `scripts/run_carry_band.py`, unchanged)
- **Fixed:** R275: flat 14-day mean, enter at 5% a year, leave at half, widest first; 20 slots and 5.
- **Fast:** R565's rule: mean, entry and exit refitted at each month's start on the pair's last 180 days; 20 slots.
- `late20`, the fast rule acting a day later, is reported.
- Decision and trade at the same day's close. Costs 7, 14, 21 bp a leg. Capital: both legs posted at 1x.

## 5. Data
- Pairs: Kraken with Binance, Gate, KuCoin, Hyperliquid; the coins of `experiments/carry_band_v1/symbols.csv` that Kraken lists.
- Files from 2026-07-01 to 2027-06-30, window from 2026-10-01: the first fit sees 92 days, the later ones up to 180.
- **Fetch into an empty `data/`** (the scripts skip a file that exists). Order and commands:
  1. `scripts/fetch_venue_history.py kraken`, **on 2027-07-01 or in the days just after**: Kraken serves one year of hourly funding, and
     the runner wants it to start by 2026-07-11;
  2. `scripts/fetch_venue_history.py kucoin` and `scripts/fetch_hyperliquid_history.py`, the same days;
  3. once the June archives are out: `scripts/fetch_gate_history.py fetch --end 2027-06`, then `build`; and from Python
     `lab.data.build("fundingRate", symbols=…, end="2027-06-30")` and `lab.data.build("klines", "1h", symbols=…, end="2027-06-30")`, with
     the Binance names of `symbols.csv` (the command line has no end date);
  4. rows from 2027-07-01 on are cut from the files, and nothing else is changed.
- The runner refuses any row from 2027-07-01 on, and starts only if each of the ten file groups has
  80 coins that begin by 2026-07-11 and reach 2027-06-30. Counted on 2026-09-30, the groups hold 109 to 178 live coins. A hole in a
  pair's table reads INCOMPLETE. The whole command was run once in scratch on spent days, 2026-04-01 to 09-30, with the same 90 days of
  warm-up: it ends, and reads T1 +1.54 (t 2.4; Hyperliquid pair −0.11) and T2 +4.40 (t 3.8).
- Other lanes hold parts of this window (R278 from 2026-10-22, R509, the Hyperliquid funding sealed until their looks of January 2027). All their reads come
  before July 2027, by their own files; nothing here is computed earlier.

## 6. The decision (`decide()`), mean of the four pairs, t clustered by blocks of 14 days (20 blocks), Student's 97.5% point (2.09)
- **T1:** fast minus fixed, 20 slots, 2x. **PASS** if t ≥ 2.09; **HARM** if t ≤ −2.09;
  else NULL.
- **T2:** fixed rule, 5 slots minus 20, 3x: the same words.
- The mean without its best day is reported and decides nothing: a day that carries the mean also swells its own block, so such a guard would
  bind only where the rest of that block gives the day back.
- Fewer than four pairs: INCOMPLETE.
- **A PASS buys** the rule (T1) or the number of slots (T2) of any later paper or real carry book on Kraken, on two conditions read in
  the same output: the Hyperliquid pair's own difference is above 0, since it is the one that can be held; and the book stays at leverage 1
  with legs resized weekly (SLOT2), since five slots double the daily deviation (32 bp against 15 on the seen days). It says nothing on
  whether that book should exist: that is R509's and R510's question. **A NULL** leaves the fixed rule with 20 slots, the simplest.
- The Hyperliquid pair's own t is reported beside each verdict; it decides no verdict (too noisy).

## 7. Break-even and power (`power.txt`: 14-day blocks redrawn from the days of section 2, through `decide()`)
- On Kraken the fast rule trades more than the fixed one (75% more trades on the seen days). Its gain was 2.12 bp a day at 1x, 1.76 at 2x,
  1.40 at 3x, so it ends near seven times the 1x cost, about 48 bp a leg.
- T1: 82% at the gain seen, 23% at half, 1% with none (with a monthly shock of 1 bp a day added: 74%, 21%, 2%).
- T2, in the same order: 94%, 28%, 1% (with the shock: 93%, 26%, 1%).
- **Blind zones:** half of the gain seen will most likely read NULL. The false HARM rate is 5 to 7% rather than 2.5%, because the
  differences are skewed to the right: a HARM near the bar is weak.

## 8. Forecast
- Kiro's page of the same morning, on its own branch (`carrypool_20261222.md`): of 36 pairs only those long Kraken pay after measured
  costs, and Kraken + Hyperliquid's net fell from 12 bp a day in January to 3 to 4 from July on. A quieter gap makes both contrasts smaller.
- The gains of section 2 are the best of what was looked at, and R568 has just read zero elsewhere. T1: full gain 0.30, half
  0.35, none 0.35. **T1 PASS 0.30 (0.30 × 0.74 + 0.35 × 0.21 + 0.35 × 0.02).**
- Slots have won on every sample read so far (R275, SLOT1 on 14 pairs of 15, R568's fixed rule). T2: full 0.40, half 0.40, none
  0.20. **T2 PASS 0.48 (0.40 × 0.93 + 0.40 × 0.26 + 0.20 × 0.01).**
- Carry passes 55% of decided tests; both numbers are lower, for lack of power.

## 9. Pre-mortem: it failed because…
1. funding went quiet: with few gaps above the entry, both books hold the same pairs and the contrast is zero;
2. the five months of R565 were one regime (a listing wave on Kraken) that ended;
3. one coin broke while five slots held a fifth of the book each;
4. Kraken changed its funding formula or its list, so fewer than 80 coins reach the end: INCOMPLETE;
5. nobody fetched in the first days of July 2027, and the first months of Kraken's funding were gone. A line in `docs/STATUS.md` holds the date.

## 10. What will be reported in any case
By month, by pair, at 1x, 2x and 3x; the level of each book beside the bill; skew, worst month, best month's share; the ten largest
trades, and every figure without a trade above 5,000 bp (the engine credits legs on dead contracts, seen in R568).

## 11. Critic before the freeze (2026-12-22)
Two blocking points, both on the fetch of July 2027 (files that exist are skipped; Binance's build stops at 2026-09-30 by default): section 5
now gives the order and the calls, and the guard asks for the first day as well as the last. Taken too: the reason about the best day (it
was too strong), the holes, what a PASS buys, the sums of section 8, the sentence on trades. Refused: hashing today's files, since July's
fetch replaces them all.
