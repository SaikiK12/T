# Critic report R565 carry_band_v1 (before the freeze)

Scope: PREREG, runner, lab module, tests, v1/v2 engine parts, carry.md section 4, paper eqs 4, 5, 12, 13.
Nothing run on data/. No pair() call. Unit tests and synthetic checks only, outputs in the scratchpad critic565/.
Unit tests: 22 of 22 pass (with PYTHONDONTWRITEBYTECODE=1 and NUMBA_CACHE_DIR in scratch).

## BLOCKING

1. **The universe is not "203 of 882 for every pair".** PREREG.md:54-55: "Coins: the keys of its `symbols.csv` that Kraken, Bitfinex or Deribit also lists (203 of 882), for every pair." The code takes all 882 keys (`scripts/run_carry_v2_audit.py:58` reads `spec["symbols"]`; `scripts/run_carry_band.py:139` calls its `load`). A coin enters a pair when both of its venues have data. Counts from `symbols.csv`: kraken+binance 178, kraken+hyperliquid 113, binance+gate 860 (201 of them in the 203-set), binance+kucoin 660, hyperliquid+kucoin 190. The 203-set does not even cover the six pairs among the four non-Kraken venues. Fix: before the freeze, either filter the symbols to the 203 in the runner and keep the sentence, or rewrite PREREG 54-55 to "every key both venues list (113 to 860 coins)". Then the text and the code say the same thing.

2. **The T1 window ends one day late, and the boundary instant is not sealed.** PREREG.md:61-62: "2026-05-01 to 2026-09-29." Code: `scripts/run_carry_band.py:185` takes every row after 2026-04-30. The last replayed row is 2026-09-30 (`lab/xfund_v2.py:190`, `range(w0, u.nd - 1)`; verified: last index 2098 = 2026-09-30). So T1 has 153 days, not 152. `tests/test_run_carry_band.py:156` builds a table that stops on 09-29 and `:179` asserts 152, so the test passes against the wrong code. The row for 09-30 also uses the interval to 2026-10-01 00:00. The loader keeps `d < nd` (`lab/xfund.py:33` and `:56`), so a funding settlement stamped exactly 2026-10-01 00:00 enters the 09-30 row through `fund_on(d+1)` (`lab/xfund_v2.py:173`). I could not check the files (data/ is off limits). Fix: set T1 to `d <= 2026-09-29` in the code and test the real `pair()` output shape, and make the loader drop instants at or after 2026-10-01 (`d < nd - 1`).

3. **The power and false-alarm table uses a monthly shock 10 times too small.** `experiments/carry_band_v1/power_sim.py:11-12`: `shock*np.sqrt(1/15)`. The PREREG says "15% of the variance shared within a calendar month" (PREREG.md:73-74). The code shares 1.2% (0.01 of 0.86). I reran the same simulation (200 runs a case, decide() unchanged), with and without the fix:

   | case (T1, T2 bp a day) | as coded PASS / HARM | with 15% share PASS / HARM | PREREG table PASS / HARM |
   |---|---|---|---|
   | 0, 0 | 0.025 / 0.045 | 0.065 / **0.100** | 0.03 / 0.04 |
   | 0, 0.5 | 0.515 / 0.035 | 0.235 / 0.080 | 0.46 / 0.04 |
   | 1.6, 0.5 | 0.775 / 0.000 | 0.375 / 0.020 | 0.74 / 0.01 |
   | 3.2, 0.5 | 0.890 / 0.005 | 0.435 / 0.015 | 0.94 / 0.00 |

   The HARM guard fires on 10% of null runs, not 4%, and the power for the expected effects roughly halves. Fix: remove `np.sqrt(1/15)`, rerun the table with at least 2000 runs a case, and state in the PREREG that all 14 pairs of a set get the same simulated series (`power_sim.py:13-14`). The T1 noise is then the noise of one series, not of their mean.

4. **The signal is not demeaned, but the fit assumes a zero mean.** `lab/carry_band.py:78` demeans each coin for the moments. The same fit then runs the filter on raw y (`:141`, and `scripts/run_carry_band.py:81` on the full history). `ar1` uses the uncentred regression (`:125`). PREREG.md:40-41 says "a zero long-run mean for each coin" is assumed. Synthetic check (40 coins, coin means sd 4 bp, state rho 0.9, one seed): raw y gives h 2.0, a −1.28, b 6.34; demeaned y gives h 0, a −4.08, b 4.08. The band is off centre by 50% and the exit is slow for positive-mean coins. The PREREG expects this effect in its text rather than fixing it. Fix before the freeze: centre each coin on its trailing in-window mean before the filter, at every refit (causal). Or declare the mean part of the state and drop the claim that the rule is the paper's.

5. **Pre-registered outputs are missing from `run()`.** PREREG.md:103-105 promises "top coin's share of the difference and the result without it; turnover; price and funding parts". `run()` (`scripts/run_carry_band.py:219-225`) writes only the four contrasts with their by-year tables. Price and funding appear only in the printed `show` lines. Pre-mortem 4 (PREREG.md:98) reads "the largest coin's share" off the output, and nothing computes it. The `late` book's fits are not saved (`pair()` keeps `band.fits` only, line 156). Fix: add to `decision.json` the per-book net and turnover, the largest coin's share of each contrast and the result without it, the price and funding sums, and the fits for each book.

## SHOULD-FIX

6. **The clip at 60 bp covers only the estimation.** `lab/carry_band.py:135` clips the moments input and `:123` caps the AR(1) pairs, but the live signal stays unclipped (`scripts/run_carry_band.py:81`, `lab/carry_band.py:141`). Ranking is widest first on the unclipped |m| (`scripts/run_carry_band.py:115`). A coin at 150 bp a day enters ahead of a coin at 12 bp. The PREREG never mentions the clip. Decide now: state it, and apply it to m before ranking and threshold tests, or justify leaving it out.

7. **Forecast F504 uses the wrong power cell.** `registry/forecasts.csv` F504 and PREREG.md:90: "0.45 × 0.74 + 0.55 × 0.05 = 0.36". The 0.74 is the (T1 1.6, T2 0.5) cell. The prior is about T2 only, and the T2-only cell is 0.46 in the PREREG table, so the arithmetic is 0.22. With the shock fixed (item 3) it is about 0.14. Fix: recompute, and name the assumed T1 effect if the 0.74 is kept.

8. **NaN thresholds pass silently.** `lab/carry_band.py:142-152` returns whatever `ar1` and `solve` give. A synthetic window with every coin near +100 bp a day returns `{'rho': nan, 'beta': nan, 'a': nan, 'b': nan}`. `refit` stores it, then `scripts/run_carry_band.py:99` (`if not m > self.p["a"]`) closes every held pair the next day, and `np.abs(m) >= nan` never enters. No crash, no log. Fix: `if not np.all(np.isfinite([r, beta, a, b])): return None` in `fit`.

9. **`show()` crashes on a pair with no trades.** `scripts/run_carry_band.py:163` filters `trades.book` on `pd.DataFrame(trades)` (line 153). An empty list has no column: verified `AttributeError: 'DataFrame' object has no attribute 'book'`. In `run()` this happens after `decide()` (line 216) and before `decision.json` (line 226), so the "already run" guard (line 200) does not stop a second run on a half-written folder. Fix: build the frame with explicit columns.

10. **The no-fit and no-refit paths are not written down.** `run()` exits with "nothing is decided" when any pair has no first fit (`:205-208`). Separately, a failed fit on the 1st of a month returns silently (`:73-77`) and the stale fit is kept until the next month's 1st, against PREREG.md:46 "on the first day of each month". Fix: write the rule in the PREREG (retry on the next day with a fit, or drop the pair and say so), and log both cases.

11. **The "best linear estimate" claim is wrong for rho < 1.** PREREG.md:27-29 says the signal is "an exponentially weighted mean whose gain is the steady Kalman gain", and calls it the best linear estimate. The EWMA `(1-k)m + k y` (`lab/carry_band.py:114-117`) is not the Kalman recursion for an AR(1) state, which is `rho·m + k(y − rho·m)`. Synthetic check (rho 0.9, var_x 16, var_e 36, 200k steps): MSE of the EWMA with the same gain 8.03, exact steady Kalman 6.99. The rule is consistent, because it fits the AR(1) of m itself, but the text should say so. Also `lam, _ = steady_filter(...)` (`:139`) discards the filtered-state innovation sd, which is the Kalman quantity the PREREG describes. Fix: either use the exact recursion or write "EWMA at the steady Kalman gain, suboptimal for rho < 1".

12. **The dead-leg rule uses hindsight.** `lab/xfund.py:81` sets `last_fresh` to the last fresh day of the whole history. `lab/xfund_v2.py:124` and `scripts/run_carry_band.py:93` close a leg when `last_fresh < d`. So a leg silent for three days and then back is kept, while a leg silent for good is closed on the first silent day. That needs knowledge of the future. Both books share the rule, so the comparison is not biased by it, but the level is. Fix: define dead causally (no fresh bar for N consecutive days), or name the rule as hindsight-favoured in the PREREG.

13. **Claims the sources do not support.**
    - PREREG.md:7-8: "Every later round kept that rule (`docs/methods/carry.md` section 4: 75 of 93 tests use realized funding as is)." Section 4 counts realized-funding signals (75 of 93), not the 5%/2.5% rule. Its "held fixed by every round" list has no entry rule, and its entry tally is "threshold 60, static 17". Rewrite as "75 of 93 use realized funding".
    - PREREG.md:18-19: "No round used a filter, a no-trade band or an optimal threshold (searches ... 'threshold', 'Ornstein', 'half-life')." The lab's own rule is a two-threshold hysteresis band (enter 5%, exit 2.5%). The search terms left out "band" and "hysteresis". The lab already held this paper: `research/intake/source_methods_20261020.json:11371` and `docs/archive/PRIMARY_EQUATIONS.md:127` ("later OU/cube-root excerpts not adopted"). Rule 0 requires the PREREG to say so, and where the earlier read stopped.

14. **The registered kill and pass levels disagree with the PREREG.** `docs/reviews/open_questions.md:91` (CEQ1) kills at "|t| < 2" and F502 says "t at or above 2". PREREG.md:65 and `run_carry_band.py:42` use 2.5. Fix: make the register match the PREREG.

15. **CLAUDE.md "Make" step 4 requirements are missing from the PREREG.** Before the freeze it asks for the break-even (edge per trade against cost per trade), the supply of chances per year, and the payoff line of rule 17 (skew, worst month, best month's share). None is in PREREG.md. Fix: add all three, using the 2x costs (Γ = 28 bp per open or close).

16. **The code is not committed.** `git status`: `M lab/carry_band.py` (46 insertions: `filtered`, `ar1`, `fit`), so the PREREG hash cannot cover the committed version. Commit, then write `PREREG.sha256` over the committed files.

## NOTE

17. PREREG.md:61-65: the contrast includes the first fit day itself (`t.index` starts at d0), although T2 says "after each pair's first fit". The HARM check runs before PASS (`run_carry_band.py:187`), which the PREREG does not say. Both should be written.
18. PREREG.md:23-24 and 66: the moments of the whole window to 2026-09-30 were printed before the split, and T1 is a window both books were already read on. The PREREG says so; the forecast F506 should carry the same caveat.
19. PREREG.md:20-22 (development numbers 7.12, 10.32, t 1.1), PREREG.md:73 ("22 for one pair"), and PREREG.md:16 (S1, "not in the repo" per carry.md section 4) cannot be checked from the repo. I did not run the development read because data/ is off limits. Save the development output in the repo, or drop the numbers.
20. The reader page `docs/reviews/room_20261222/reader_thresholds.md:83` says the cube-root law does not transfer to a full 0-to-1-to-0 switch, and line 110 says "Do not use the band as a threshold without a numerical solution". The code uses the numerical solver, and I checked it: on a long-only path with hurdle h = 0, 3, 6 and cost 28 bp per side, the solved (a, b) match a grid search of ±3 bp to within 0.0002 bp a day. The test file checks only h = 0 (`tests/test_carry_band.py:40-54`). Eq. 13 should be marked as a cross-check, not the rule.
21. `lab/carry_band.py:117`: `ignore_na=True` counts observation days, while `moments` uses calendar lags (`:80-85`). Matters only if funding days are missing.
22. `lab/carry_band.py:150-153` and `:129`: if no hurdle fills the slots, h = 0 is returned silently; a fill at h = 40 (the grid cap) is also returned silently. PREREG.md:36-37 says "largest h", with no fallback stated.
23. `scripts/run_carry_band.py:72`: the fit pool is the coins eligible on the refit day, so coins delisted inside the window are dropped from the fit. This is causal, but it is survivorship in the parameters.
24. PREREG.md:58 says rows at or after 2026-10-01 are in no file the runner reads. Under item 2 the code keeps the 10-01 00:00 instant. Check the boundary.

## Checked and correct

- Paper eqs 4 and 5 match the code's form `g = (s − h) + E[clip(g(s'), −Γ_out, Γ_in)]`, with entry at g = Γ and exit at g = −Γ. Eq. 12 (`lab/carry_band.py:24-29`, the Dawson form) and eq. 13 (`(1.5Γβ²)^(1/3)`, `:32-34`) match. The day alignment has no look-ahead: m[d] uses funding settled through instant d, entry prices use close d, and funding is earned from d+1, as in the engine.
- The R275 grid claim holds in `experiments/xfund_v1/results/strategies.csv`: at 5%, 20 slots, lookback 14 is best at 3x in all seven sets, and 1 and 3 days are negative or near zero at 3x. The "203 of 882" count is right (203 rows with kraken, bitfinex or deribit listed). The carry.md section 4 counts (93 tests, 75 realized funding) are right.
- Units and normalisation: Γ = 28 bp per open or close (two legs at 14 bp at 2x), net = (gross − cost × legs)/(2 × slots), slots 20 for both books, dead, blowout and spread exits in the same order in both books, same start day d0, same costs, same candidate filter. No unfairness found in these, apart from items 6 and 12.
- The decision rule matches PREREG §6 in form: 2x costs, Newey-West with 20 lags (`lab/stats.py:24` returns (n, mean, t), so index 2 is t), PASS needs one t ≥ 2.5 and the other mean above 0, HARM at t ≤ −2.5, the T1 and T2 pair sets (4 Kraken pairs; 4 Deribit pairs plus 6 pairs among the four). Only the T1 window end (item 2) differs.
- Unit tests: 22 pass. The signal uses only data through day d (fit window ends at d, `pair_corr` and `candidate` use days ≤ d), so no look-ahead in the refit or the entries, apart from items 12 and 23.
