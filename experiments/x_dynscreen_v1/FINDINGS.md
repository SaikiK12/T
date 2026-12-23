# R630 x_dynscreen_v1: NULL0 for all four adaptive rules; phase 2 not run

Run once on 2026-12-23, 00:17:36 to 00:19:25 UTC (`results/`), after the freeze (commit 6c82a6360, PREREG sha256
e02d8a43) and the runner commit 8db8584de (runner sha256 2ea42b81 in `decision.json`). Ten G10 pairs and four Kraken
pairs ran; none was left out. Forecasts F422-F425 (C1 0.10, C2 0.06, C3 0.05, C4 0.15): none passed, so all four
resolve 0 (F426-F429).

## Gate 0 (G10, candidate minus R275, bp of capital a day, t clustered by month, 66 months, 2,008 days)
| Rule | 1x | 2x (decides) | 3x | own net 1x / 2x / 3x | legs a pair-day | pairs held | mean hold | verdict |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| R275 control (14 d, 5%, 2.5%) | | | | 1.76 / 1.38 / 1.01 | 2.14 | 16.6 | 32 d | |
| **C1** BOCPD exit / re-entry, H 1/30 | −0.61 (t −4.75) | **−0.97 (t −6.33)** | −1.34 (t −7.03) | 1.14 / 0.41 / −0.33 | 4.20 | 12.7 | 13 d | NULL0, HARM0 noted |
| **C2** conformal hold, gamma 0.005 | −0.71 (t −5.23) | **−0.73 (t −5.36)** | −0.76 (t −5.26) | 1.05 / 0.65 / 0.25 | 2.28 | 7.1 | 12 d | NULL0, HARM0 noted |
| **C3** discounted Thompson, weekly | −1.17 (t −5.40) | **−0.88 (t −4.02)** | −0.59 (t −2.67) | 0.59 / 0.50 / 0.41 | 0.50 | 4.3 | 34 d | NULL0, HARM0 noted |
| **C4** slow selection, 60 d | −0.11 (t −0.92) | **+0.15 (t 1.22)** | +0.40 (t 3.21) | 1.65 / 1.53 / 1.41 | 0.68 | 16.7 | 103 d | NULL0 |
| C2b, gamma 0.05 (secondary) | −0.80 (t −6.23) | −0.87 (t −6.69) | −0.94 (t −6.85) | 0.95 / 0.51 / 0.07 | 2.53 | 7.6 | 12 d | would not pass |
| C4b, 90 d (secondary) | −0.32 (t −2.17) | −0.04 (t −0.25) | +0.25 (t 1.61) | 1.44 / 1.35 / 1.25 | 0.52 | 16.6 | 136 d | would not pass |
| C3CTL, R600-style weekly 14-d mean | −0.67 (t −3.90) | −0.58 (t −3.30) | −0.49 (t −2.69) | 1.09 / 0.80 / 0.52 | 1.63 | 7.0 | 17 d | reported |
| BAND, R565 as published, on v3 | +0.10 (t 0.97) | +0.26 (t 2.42) | +0.42 (t 3.71) | 1.86 / 1.64 / 1.43 | 1.23 | 15.6 | 48 d | reported |

The bill paid 0.96 bp/day over these days (`lab.vault_nav.tbill_daily_series`, DTB3 coupon-equivalent, one-day lag);
the stake's bar is 1.52. Own net at 2x against the bill: C1 −0.56, C2 −0.32, C3 −0.46, C4 +0.57. Only C4 clears the
bill, and only C4 and BAND clear the stake's bar at 2x (1.53 and 1.64; R275 itself is 1.38).

## What each rule did
- **C1 (M1200)** doubled the turnover (4.20 legs a pair-day against 2.14) and cut the mean hold from 32 to 13 days. A
  known-sd Gaussian model on heavy-tailed gaps keeps declaring new runs; each declared run whose shrunk mean is under
  4 bp/day closes the pair, and the 4 bp/day entry then reopens it later. Negative in every year (−0.57 to −1.25) and on
  every pair (−0.07 to −2.14). This is the failure EDGESURVIVAL predicted: money is lost on round trips.
- **C2 (M1204)** is calibrated and still loses. Its realized miscoverage was 0.095 to 0.102 on the G10 pairs (target
  0.10; 0.109-0.110 on the 7-month Kraken pairs; `aci_diagnostics`), so ACI does what Gibbs and Candes prove. But the 90% lower bound of a 7-day payment is wide: the
  median shortfall quantile was 21 bp (binance+gate) to 77 bp (deribit+kucoin) over 7 days, so most of R275's pairs
  fail it. C2 holds 7.1 pairs out of 20 and exits after 12 days. With gamma 0.05, alpha_t was at or below 0 (every
  pair closed) on 2.5% to 11.2% of days, by pair; the result is the same (−0.87).
- **C3 (M1208)** holds 4.3 pairs: a discounted posterior mean is slow and shrunk, and few coins clear the 5.37 bp/day
  bar (4 bp/day round trip plus 5%/yr). Against its matched control, the same weekly book on the plain 14-day mean
  (C3CTL), sampling costs **−0.30 bp/day (t −2.81)**. Funding is full information (every gap is seen every day), so
  exploration buys nothing and pays for random switches. The weekly control itself loses to the daily R275 rule (−0.58,
  t −3.30), consistent with R600.
- **C4 (M1239)** cut turnover by 68% (0.68 against 2.14 legs a pair-day; holds of 103 days against 32), which is the
  KMPV claim, and its gain rises with cost: −0.11 at 1x, +0.15 at 2x, +0.40 at 3x. At 2x it is not significant (t 1.22),
  2023 is −0.58, three of ten pairs are negative (gate+hyperliquid −0.44), and without its ten best days it is −0.02.
  The 90-day version is worse (−0.04 at 2x).

## Reported sets (decide nothing)
- **Kraken pairs K4** (2026-03-17 to 2026-09-29, 7 months; d0 waits for the 90-day window): BAND +1.56 (t 4.29) at 2x,
  as R565 found on May-September (+1.86, t 4.78); C2 +0.53 (t 0.76); C1 −1.89; C3 −3.31; **C4 −2.83 (t −4.49)** and C4b
  −4.39. Where gaps are large and move fast, a slow mean is the wrong signal: the opposite of the G10 sign at 3x.
- **R565's band rule replicates** on a second data source and engine: +0.26 (t 2.42) at 2x on G10 with
  `data/allvenue_funding` and `lab.xfund_v3`, against R565's +0.23 (t 2.13) with R525's files and `lab.xfund_v2`.

## Checks
- **Second source for the control.** R275 here against R565's published fixed book (same pairs, days and costs, other
  files, v2 engine): daily correlation 0.96 to 0.99 and mean within 0.00-0.13 bp/day on nine of ten G10 pairs. On
  gate+kucoin the correlation is 0.49 and the mean 1.40 against 1.92 (not investigated; the v3 stale and identity exits
  and Gate's daily bars against its hourly candles are the two candidates). Kraken pairs: 0.84 to 0.94.
- `tests/test_x_dynscreen.py` (15 tests): BOCPD equals the atlas recursion (itself equal to enumeration), its run length
  resets at a known break, ACI's long-run miscoverage on an iid series is within 0.02 of 0.10 at both gammas, discounted
  Thompson sampling follows a switch of the best arm under bandit feedback, the 14/60/90-day window arithmetic by hand,
  the net's units by hand, and a no-lookahead test that replaces every price and funding value after day 230 with noise
  and finds the same trades and daily gross before it for all nine books.
- Inputs: 1,982 bar and funding files, hashes in `results/inputs.csv`; the last row used is 2026-09-30 23:00 UTC.

## Implementation notes (decided on synthetic data, before the run)
- **An entry must satisfy the book's own hold rule on its day** (C1, C2). The engine runs exits before entries, so the
  literal combination "R275's entry, conformal hold" reopened on the same day a pair that the hold rule had just closed,
  paying a round trip a day (562 trades in 229 synthetic days). "Hold while L >= 0" was read as a condition on every day's
  holdings, entry days included. No rule parameter changed.
- Two bugs were found on synthetic data and fixed before the run: the ACI update skipped days when alpha_t had left
  (0, 1) (Q = ±inf), which froze alpha below 0; and the BOCPD step overflowed on empty run lengths, which would have
  frozen a series' posterior after an outlier. Both have tests.
- The engine's `dead` exit knows a leg's last traded day in the file (hindsight that R565 also noted). All books share
  it, and the stale exit after 3 untraded days fires before it in most cases (stale 58 against dead 13 exits for R275).

## What this closes and what it does not
- **Closed at gate 0:** these four rules at their literature defaults on this universe. With an MDE of 0.30 to 1.0
  bp/day, C1, C2 and C3 are not small misses: each is 0.73 to 0.97 bp/day worse than the static rule, t −4 to −6.
- **Not closed:** C4's cost-saving side at high costs (+0.40, t 3.21 at 3x on G10, but −2.83 on the Kraken pairs, so not
  a rule for the one pair a French client can hold); tuned versions of any of the four (they would need a fresh sample);
  BOCPD with a heavy-tailed or unknown-variance model.
- **Phase 2 (R631) did not run.** No candidate passed gate 0, so no reserved sample was read and no read budget was
  used.
- Multiplicity: 6 trials (C1, C2, C2b, C3, C4, C4b) against 9,786,585 program trials; nothing here would survive that
  denominator even if a t of 2 had appeared.
