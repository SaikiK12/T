# Critic report: CAP1, CEQ4, CB1 (2026-12-22)

Scratch outputs: `/tmp/claude-0/s/502728273239/scratchpad/room/out_cap1.txt`, `out_ceq4.txt`, `out_cb1.txt`; my checks: `ceq4_check.py` with `ceq4_check_out.txt`, `cb1_check.py`, `cb1_lag2.py`. Nothing was written under /home/user/T by me except git-ignored bytecode (see G4).

## G. Global

G1. **Lab search did not run as asked.** `scripts/seen_rounds.py --pages "book timing,own performance,cash when"` printed nothing. Each term alone also printed nothing for "book timing", "own performance", "cash when", "carry band". "carry" does return pages (for example `docs/guides/CARTE.fr.md`, 75 hits). Without `--pages`, the script crashes: `scripts/seen_rounds.py:80` calls `a.venues.split` on None. So "seen before" is not established for these three rows.

G2. **Registration timing is not provable from git.** `scripts/measure_arb_capital.py`, `scripts/measure_book_band.py`, `scripts/measure_crash_basis.py`, their tests and the three register rows all sit in one commit, `6f6cb7689` (2026-12-22 02:25:15, "CAP1 null, CEQ4 not established, crash-gap and slot questions registered..."). That commit also holds the CB1 row's Binance+Deribit read. So "registered before any join/read" is the author's word, not a git fact.

G3. The three quoted rows match the committed text in `docs/reviews/open_questions.md` (I diffed the rows against `HEAD`).

G4. **Repo side effects.** My first runs of the three scripts did not use `-B`. The lab modules they import can write `lab/__pycache__` (numba cache included). The directories `lab/__pycache__`, `scripts/__pycache__`, `tests/__pycache__` exist and are git-ignored (`.gitignore:1`). I did not delete anything; the owner should decide.

## 1. CAP1 (`scripts/measure_arb_capital.py`)

**Point 1, quotes against output.** All match `out_cap1.txt`:
- "289 weeks": line 1 "289 weeks 2021-02-20..2026-08-29".
- "share coefficient −1.14 (t −0.95)": line 2 "y = 1.35 + 0.47 past (t 4.9) + -1.14 share (t -0.95)".
- "out-of-sample R² 0.367 with it and 0.379 without": line 3 "R2 with 0.367, without 0.379, gain -0.012 (139 weeks)".
- "BTC funding: t −1.25, gain +0.008": BTC block, "y = 1.73 + 0.64 past (t 5.2) + -1.64 share (t -1.25)" and "gain +0.008".
- "slope 0.47 (t 4.9) ... 0.64 (t 5.2)": same lines.
- "positive to 2024, near zero in 2025-26": yearly means 2024 2.29, 2025 0.45, 2026 -0.37. Acceptable.

**Point 2, look-ahead, units, alignment, costs.**
- Tuesday positions to Saturday: `measure_arb_capital.py:25` uses `(5 - t.dt.dayofweek) % 7`, so Tuesday maps to Saturday. This is after the Friday release. No look-ahead found.
- Windows: past = days d-28..d-1 (`:44`), target = days d..d+27 (`:45`). Correct.
- Out-of-sample: a row is fitted only on targets complete by d (`:53`). Correct.
- Units: fraction times 1e4 to bp (`:44-45`). Correct.
- **Composition break, not checked in the row.** `:80` is `p.drop(kraken).mean(axis=1)`, which averages whichever pairs exist that day. Coverage (`ceq4_check_out.txt`): Bitfinex+Binance, Bitfinex+Gate, Bitfinex+Kucoin from 2021-01-22; Deribit pairs from 2022-03-30; Hyperliquid pairs from 2023-05-25. So the "book" is 4 pairs until 2022-03, then changes. The yearly means and the regression mix this composition change. Not rerun on a fixed set.
- Newey-West lag 8 on weekly rows with a 28-day target (overlap about 4 weeks) is adequate.

**Point 3, strength of the statement.**
- "does not count" stands: t −0.95, gain −0.012 out of sample (the register's kill rule is t ≤ −2 plus positive out-of-sample gain).
- "What does predict the next 28 days is the trailing 28 days" is an in-sample claim. Out-of-sample R² with past alone is not reported. Correction: "the trailing 28 days predicts in sample (slope 0.47, t 4.9)".
- "Registered ... before any join": see G2.

**Point 4 (my check).** Not run for CAP1, as asked (CEQ4 only). Recommended: rerun on a fixed set of pairs (Bitfinex only, then the 8 from 2023-05).

## 2. CEQ4 (`scripts/measure_book_band.py`)

**Point 1, quotes against output.** All numbers match `out_ceq4.txt` and my reproduction (`ceq4_check_out.txt`, "lab positions reproduce"):
- "+0.21 bp a day, t 1.84 against 2.00": line "Gamma 7 bp: band - always +0.21 bp/day, month-clustered t 1.84 (needs 2.00)".
- "+0.28, t 2.07": "Gamma 14 bp: band - always +0.28 bp/day, month-clustered t 2.07 (needs 2.00)".
- "band over cash +0.36 bp/day (t 2.00)" and "always +0.15": the `band` and `always` lines at 7 bp.
- "t −2.1 at 7 bp, −4.4 at 14": `naive28 - always t -2.13` and `t -4.39`.
- "26 changes a book-year against 2": naive28 25.7, band 2.1 at 7 bp (1.5 at 14).
- "+0.26 to +0.75" for the Bitfinex pairs: `bitfinex+kucoin:+0.26`, `bitfinex+gate:+0.75`. Correct.
- "on the Deribit pairs it is about zero": `deribit+...` +0.04, -0.06, +0.15, +0.07. Correct.
- "2022-02 to 2026-09": the first evaluated day is 2022-01-23 (`evaluated days`). Minor correction.
- **"0.6 to 0.8 bp a day above the bill ... mean age of about 50 days": wrong.** The thresholds over 57 monthly fits: entry b min 0.58, max 1.54 at 7 bp; min 0.76, max 2.10 at 14 bp; by year at 7 bp 2022 1.17, 2023 0.74, 2024 0.75, 2025 0.68, 2026 0.60. The Kalman gain range 0.0152 to 0.1276 gives a mean age of 8 to 66 days. "0.6 to 0.8" describes only the 2025-26 level.

**Point 2, look-ahead, units, alignment, costs.**
- No look-ahead found. The fit at day d uses `v[: d+1]` (`:55`). The filter is `pandas ewm` in `lab/carry_band.py` (`filtered`), which is causal. The position for d+1 is set from the state at d (`:61-62`). The earn on d+1 uses x[d+1] (`:69`). The thresholds are applied as `on = m >= b -> 1; m <= a -> 0` (`:61`), and a and b are unpacked correctly (`p[3]`=a, `p[4]`=b).
- Cash: `scripts/measure_book_band.py:32` is `s / 365 * 100`. 4.5% a year gives 1.233 bp a day. Correct. The money-market 360-day convention would be about 1.4% of cash (about 0.02 bp a day). Negligible.
- Costs: `earn` charges gamma per change per book (`:69`). The first opening of each book is charged, and `always` is charged once. No double count found. The 7 and 14 bp are per pair-change; the row's "7 bp matches the series' own 1x costs" is not verified by anything I read (`experiments/gap_breadth_v1/spec.toml` has no such line). Mark as assumed.
- **Panel composition.** Deribit pairs start 2022-03-30 and Hyperliquid pairs 2023-05-25 (`ceq4_check_out.txt` coverage). Both the band and always are averages over a changing set of books.

**Point 3, is the statement stronger than the evidence?** Yes, in four places.

(a) **Cost decision not registered, so "missed" is a choice.** Under the register's own rule (`band - always` above 0, month-clustered t past the 97.5% point, band over cash above 0), 14 bp **passes**: +0.28, t 2.07 > 2.00, band over cash +0.43 (t 2.33). 7 bp fails. The row says "at 14 bp +0.28, t 2.07. I count it as missed". That is post-hoc. Correction: "The register did not fix the cost. At 7 bp the test fails (t 1.84) and at 14 bp it passes (t 2.07). It stays not established until one cost is fixed by the register, and the placebos below pass."

(b) **The gain is one venue's leg.** Bitfinex four pairs: +0.42 bp a day, t 2.43 (7 bp); +0.51, t 2.77 (14 bp). Deribit four pairs: +0.00, t 0.01 (7 bp); -0.06, t -0.43 (14 bp). The four Bitfinex pairs all share the Bitfinex leg. Without Bitfinex there is no gain. Correction: "The gain is the Bitfinex leg: without its four pairs the band's excess is zero."

(c) **The fitted rule is not better than a simple band.** A fixed ±0.7 bp band on the trailing 50-day mean (no fitting; one point, not searched, so it is in-sample too): +0.29 bp a day, t 2.58 (7 bp); +0.25, t 2.18 (14 bp), invested 55%. That matches or beats the fitted band (+0.21 / +0.28). The row's "the formula's own answer on these books" is not supported as the preferred rule. Correction: "A fixed ±0.7 bp, 50-day band gives the same result; the fitted band adds nothing measurable."

(d) **Placebos (my check, section 4 below).** The band beats random timing, but a lagged state keeps part of the gain, so the gain is partly slow regime, not same-day timing.

**Independence and switch counts (asked for explicitly).**
- Eight books are not independent. Mean pairwise correlation of daily book returns +0.33 (min +0.03, max +0.97). Effective N = N/(1+(N−1)ρ̄) = 2.41 of 8 (`ceq4_check_out.txt`). The row's "the eight books" needs this.
- Switches (`ceq4_check_out.txt`): 70 book-switches at 7 bp over 33.49 book-years (2.09 each, consistent with "2.1"). 55 days with any switch; 38 episodes after merging days within 7. At 14 bp: 49 switches, 41 days, 29 episodes. Largest same-day count: 3 books, on 2023-03-12. So the independent event count is about 38 at 7 bp (29 at 14), not 70.

**Point 4, my own check (scratch `ceq4_check.py`; reuses the lab's `fit`, `filtered`, `earn`, `tstat`).**

| check | 7 bp: band − always, t | 14 bp: band − always, t |
|---|---|---|
| lab reproduction | +0.21, t 1.84 | +0.28, t 2.07 |
| Bitfinex 4 pairs only | +0.42, t 2.43 | +0.51, t 2.77 |
| Deribit 4 pairs only | +0.00, t 0.01 | −0.06, t −0.43 |
| state shifted 180 days (same thresholds) | +0.10, t 1.02 | +0.05, t 0.47 |
| time-reversed books (same rule, reversed values) | −0.17, t −1.86 | −0.21, t −1.92 |
| random switching, same count per book and invested share (53% / 58%), 400 draws | mean −0.11, 5-95% −0.28..+0.05; band above all draws | mean −0.11, 5-95% −0.30..+0.06; band above all draws |
| fixed ±0.7 bp, 50-day mean | +0.29, t 2.58 (55% invested) | +0.25, t 2.18 (55% invested) |

Reading: timing against random switching is real (band above all 400 draws), but the 180-day lag keeps +0.10 at 7 bp, so the gain is partly slow regime. The reversed-time result is negative (t about −1.9), which fits a causal effect but is weak. The simple fixed band does as well as the fitted one.

Corrected row sentence (CEQ4): "read 2026-12-22: not established, and the cost was never registered. Under the register's rule, 7 bp fails (band minus always +0.21 bp a day, t 1.84 against 2.00) and 14 bp passes (+0.28, t 2.07). The gain is the Bitfinex leg (four pairs +0.42, t 2.43; the Deribit four +0.00). A fixed ±0.7 bp, 50-day band does the same (+0.29, t 2.58). Lagged-state placebo +0.10 (t 1.02); reversed time −0.17 (t −1.86); random switching with the same count averages −0.11 and the band is above all 400 draws. The eight books are correlated (mean +0.33; effective N about 2.4); 70 book-switches at 7 bp, about 38 episodes."

## 3. CB1 (`scripts/measure_crash_basis.py`)

Only `binance deribit` was run (at the default 100, 200 and 500 bp). Binance+Gate, the row's decision pair, was not run by me.

**Point 1, quotes against output (`out_cb1.txt`).**
- "1,429 trades": `"trades": 1429`. Match.
- "a median gap of 1 bp left an hour later": `"gap_at_entry_bp": 1.406`. Approximately; write "1.4 bp".
- "−52 bp a trade at 2x": `"net_2x_bp": -52.14`. Match.
- "At 500 bp, 23 trades": `"trades": 23`. Match.
- **"11 are the USDC break of 2023-03": wrong.** My check (`cb1_check.py`): 6 trades on 2023-03-11 and 4 on 2023-03-12, so 10 on 2023-03-10..12. Correct to "10".
- **"most others rest on under $25k traded in the hour": not supported.** The Binance leg's quote volume in the entry hour is $7m to $1.5bn for all 23 trades. The Deribit leg is in contracts (1.1 to 679,660), and I did not convert to dollars (contract size not checked). Rewrite the claim as a Deribit-contract statement, with the size unchecked.
- "Binance+Deribit read ... 2026-12-22": the row cites the "203 coins of R565's list" for the whole run. The Binance+Deribit run used `binance+deribit: 87 coins` (line 1 of output). Correct this.

**Point 2, look-ahead, alignment, costs, liquidity.**
- Timestamps: checked. BTC hourly log-return correlation across venues is +0.981 at lag 0 and about 0 at lags ±1 and ±2 (`cb1_lag2.py`). No one-hour shift. Good.
- Signals use only past medians (`measure_crash_basis.py:64` shifts by 1). Entry at close t+1 (`:78`). No look-ahead found.
- Costs: net = gross − 4 × c (`:122`) covers four leg-sides; no double count. Funding ignored (stated in the docstring).
- **Liquidity gap.** Line `:68`: `liquid = (usd >= 1e6)` uses Binance dollar volume only. Line `:71`: `other >= prior_median(other)` requires only that Deribit's volume be at its own median, with no dollar floor. So the thin venue's prints can open trades. That is the parting the row attributes to "Deribit's last print". The data agree with this: the median gap at entry is 1.4 bp (the gap had closed by the entry hour). The "last print" explanation is a hypothesis, not tested.

**Point 3, is the statement stronger than the evidence?**
- "registered ... before any multi-day read": see G2.
- At 500 bp the register's sign rules pass on these numbers: 2x t 3.77 (≥ 2); above 0 in 2022-23 and 2024-25 (2024-26 has no 2026 trades); above 0 without the best day (218 bp). But the registered threshold is 100 bp, which fails (t_2x −16.96). The 500 bp run is a post-hoc sweep with 10 event days, and a t-stat on 10 clusters is not reliable. The row must say this, not call it "not verified". Correction: "At the registered 100 bp it fails (−52 bp a trade at 2x, t −17). At 500 bp (not registered) there are 23 trades on 10 days, t 3.8 at 2x, and the sign rules pass; the sample is one event cluster and is not a test."

**Point 4 (my check).** Not required for CB1. The timestamp check above is the one I ran.

## Corrections, worst first

1. CEQ4: "I count it as missed" at 14 bp is wrong under the register's rule (t 2.07 > 2.00). The cost was never registered; state it as undecided (section 2, point 3a).
2. CEQ4: the gain is the Bitfinex leg. Without its four pairs the excess is zero (Deribit +0.00, t 0.01 at 7 bp). Put it in the row.
3. CEQ4: a fixed ±0.7 bp, 50-day band matches the fitted band (+0.29, t 2.58 vs +0.21, t 1.84). The row's claim about the formula's answer is not supported.
4. CEQ4: "0.6 to 0.8 bp" is wrong. Entry thresholds 0.58 to 1.54 bp (7 bp), mean age 8 to 66 days, not "about 50".
5. CEQ4: state the placebos. A 180-day lag keeps +0.10 (t 1.02), so part of the gain is slow regime. Reversed time is −0.17 (t −1.86).
6. CEQ4: the eight books are correlated (mean +0.33, effective N about 2.4). The switch count is 70 book-switches, about 38 episodes (7 bp), 29 (14 bp).
7. CEQ4: the first evaluated day is 2022-01-23, not 2022-02; the panel changes composition (Deribit from 2022-03-30, Hyperliquid from 2023-05-25). The "7 bp = series' own 1x costs" is unsourced in what I read.
8. CB1: "11 USDC trades" is 10 (2023-03-10..12). "Most others under $25k" is not supported for the Binance leg ($7m to $1.5bn in the entry hour); the Deribit leg is in contracts, unconverted.
9. CB1: "203 coins" is the symbol list; the Binance+Deribit read used 87 coins. The decision pair Binance+Gate was not run.
10. CB1: the 500 bp sweep passes the register's sign rules on 10 event days. Label it as an unregistered sweep, not "not verified". The 100 bp registered run fails.
11. CB1: liquidity has no dollar floor on the Deribit side (`measure_crash_basis.py:71`). "Deribit's last print" is a hypothesis; the gap closed by entry is the data point.
12. G1 and G2: the lab search did not run for these terms; the registration cannot be dated from git.
13. CAP1: the "book" changes composition (Deribit from 2022-03-30, Hyperliquid from 2023-05-25). Rerun on a fixed set before the yearly means are quoted. "Predicts" is in-sample only.
