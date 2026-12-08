# Core code correctness and test coverage audit, 2026-12-08

Auditor: room member, id prefix CT. Read-only; no test suite run, no scripts run, nothing written to the repo except this file.

## Scope and what I checked / did not check

**Checked (read in full or in the cited ranges):**
- `lab/xfund.py` (frozen v1 twin, 267 lines), `lab/xfund_v2.py` (215 lines), `lab/inference.py` (231), `lab/registry.py` (100), `lab/gate.py` (72), `lab/sizing.py` (62), `lab/carry.py` (82), `lab/stats.py` (24), `lab/carrylane.py` (762; header, loaders, merge/fill, refresh, universe, ready, tick, Lane init), `lab/spot_quote_costs.py` (first 120 lines), `lab/flow.py` (reducers, download loop), `lab/flowfeat.py` (feature construction), `lab/panel.py` (funding grid), `lab/engine.py` (forward_returns, cost_matrix), `lab/sessions.py` and `lab/volatility_validation.py` (slicing), `lab/tearsheet.py` (Newey-West, PERIODS).
- Annualisation constants across `lab/*.py` (grep for 365, 365.25, 252, 8760, YEAR_H, PERIODS).
- `grep -n "TODO|FIXME|XXX|HACK" lab/` (0 hits), mutable default arguments (0 hits), bare `except:` (0 hits), `except Exception` sites (21, all listed below where they matter).
- Import coverage: AST walk of `tests/**/*.py` and `scripts/**/*.py` for `from lab.X` / `import lab.X` / `from lab import X` (the grep first pass missed the `from lab import X` form; the AST pass is the one reported).
- Tests with no assertions: AST walk of all `test*` functions in `tests/`.
- Venv and test requirements for pytest.

**Not checked:**
- Test suite not run (per room rules). Nothing below is a claim about a test's pass or fail.
- No network: I did not verify any venue API response shape (KuCoin candle columns, Hyperliquid funding units, MEXC/Binance bookDepth dtypes). Findings that depend on them are marked "unverified".
- Not read in full: `lab/carrylane.py` lines 245-320 (Lighter client), `lab/spot_quote_costs.py` lines 120-174, `lab/carry_snapshot_cost.py`, `lab/funding_values.py`, `lab/funding_notional.py`, `lab/fee_routes.py`, `lab/events.py`, `lab/daily.py` (only the annualisation site), `lab/screen.py`, `lab/panel.py` beyond the funding grid, and the Rust engine (out of area).
- Money/owner-rule matters (what counts as a pass) are not decided here; findings only say where a rule is silent.

**Note on the "untested" ranking.** `tests=N` below means N test files import the module. A file that imports a module is not a test of it: `tests=1` can still mean one smoke test. Per-function coverage was not measured.

### Untested and thinly tested lab modules (AST import count)

Zero test files import these directly:

| module | test files | scripts importing it |
|---|---|---|
| `lab/flowfeat.py` | 0 | 18 |
| `lab/flow.py` | 0 | 1 (and `flowfeat` depends on it through the download layout) |

One test file imports each of these, ranked by script use (the top of the list is the risk):

| module | test files | scripts |
|---|---|---|
| events | 1 | 34 |
| inference | 1 | 18 |
| screen | 1 | 16 |
| live | 1 | 11 |
| gate | 1 | 11 |
| venues | 1 | 7 |
| search | 1 | 6 |
| kraken | 1 | 5 |
| carry | 1 | 5 |
| tearsheet | 1 | 1 |

Modules with the most test files (for contrast): `prereg` 31 test files, `stats` 3 (120 scripts), `data` 3 (112 scripts), `carrylane` 5 (21 scripts), `registry` 6 (20 scripts), `xfund_v2` 6 (18 scripts).

Full table (124 modules) is in the scratch file `/tmp/claude-0/-home-user-T/a4c99094-0eba-54d5-9f6a-3abc85cabed2/scratchpad/ct_ast.txt`.

**Environment (item 4).**
- `.venv` is Python 3.13.18 (`.venv/pyvenv.cfg`). `ls .venv/lib/python3.13/site-packages | grep -i pytest` returns nothing. pytest is absent.
- `requirements-test.in` and `requirements-test.lock` do not list pytest (0 matches).
- The lock is compiled for Python 3.12 while the venv is 3.13 (see CT-17).
- 447 of the test files use `unittest` and 0 import pytest, so `python -m unittest` runs the suite without pytest. The lead should confirm the runner in use.

**Trivially passing tests (item 5).** No `assertTrue(True)`, no test function without an assertion except the two below, and no test file with zero asserts. `tests/test_check.py:10` `def test_pass` is a synthetic inner-class fixture for the gate test and is correct. `tests/test_run_llphouse_guards.py:62` has no assertion of its own (CT-16).

## Findings

Severity: critical = would misstate money or a registered result without any sign; high = a result or a live book can be wrong with no sign; medium = a rule or backtest is biased or a failure is silent in a limited case; low = robustness, hygiene, or consistency.

No critical bug found. The money arithmetic I traced (listed as verified below) is consistent with its docstrings.

| id | sev | path:line | quote | problem | fix | hours |
|---|---|---|---|---|---|---|
| CT-01 | medium | lab/xfund_v2.py:192; lab/xfund_v2.py:124; lab/xfund.py:198 | `forced = forced_fn(p, d) if forced_fn else (a.last_fresh < d or h.last_fresh < d)` | The "dead" exit reads `last_fresh`, the last fresh day of the WHOLE history, so it exits on the first day after the venue's final trade. A live trader cannot know that day in advance. `xfund_v2.replay` (line 192 calls `book.exits(u, d)`, no `forced_fn`, and `replay` has no such parameter) uses this rule, so every v2 backtest script inherits it (at least 10 in `scripts/` call `v2.replay` or `mod.replay`). Carrylane's live path replaces it with a causal `stale_days` rule (`lab/carrylane.py:695`), so backtests and paper books disagree on exit timing. Impact is probably small (the carried price is flat after death and funding stops), but it is look-ahead and unmeasured. | Add a `forced_fn` parameter to `replay` and use the causal stale rule as the default; rerun the parity test in `tests/test_xfund_v2.py:113` and report the delta on one book. | 3 |
| CT-02 | high | lab/gate.py:28; lab/gate.py:31; lab/gate.py:58 | `"enough_scored": n >= rules["min_scored"],` | `go_real` counts only finite returns. NaN days are silently dropped and nothing reports how many were dropped. `n >= 20` is the only coverage test, so 20 scored days out of 2,000 passes `enough_scored` and, with a positive mean, hit rate and no tail event, `pass` is True. `tests/test_lab.py:94` pins that NaN is unscored, so the behaviour is deliberate, but the output says nothing about the coverage it rests on. The gate is the owner's decision screen. | Return `n_missing` and `coverage = n / len(raw)` in the result and add a coverage check next to `enough_scored`. The threshold is the owner's; the report must show it. Add a test with 20 scored and 1,980 NaN. | 2 |
| CT-03 | medium | lab/carrylane.py:722; lab/carrylane.py:552 | `a venue that fails is left out (no forced exit from it).` | On a live day, if every venue's contract listing fails, `gone` is `{}`, and line 722 (`... if self.enter_delisted or not gone else self.entries(bk, u, d, off)`) then enters with no delisting filter at all. Even with one venue failing, that venue's coins are not in `off`, so they can be entered on a venue whose listing is unknown. The docstring accepts "no forced exit" for a failed venue; nothing says entries are unchecked. Paper books record these as real tickets. | On a live day, treat a missing listing for a needed venue as "not enterable on that venue" (add it to `off` for all coins), and set a status flag. Never fall back to unfiltered entries when `gone` is empty on a live day. Test with a `listed_fn` that raises. | 2 |
| CT-04 | medium | lab/carry.py:17; lab/carry.py:53-54; lab/carry.py:56-57 | `x = np.nan_to_num(np.asarray(fund_event, np.float64))` | Missing settlements are silently zero in two places. The trailing APR (line 17) sums a window with NaN set to 0, so a coin with half its settlements missing shows a low APR and is still eligible. In `_run` (line 53, `if not np.isnan(f):`) a held position with a missing settlement books zero funding income, and (line 56) a missing basis gives zero basis P&L on that hour. Neither case is counted or flagged. The bias direction on P&L is down (conservative), but the rule reads a window it does not have. | Count missing settlements in each trailing window and mark the coin ineligible below a coverage floor (say 90%). In `_run`, count and return the number of unbooked settlements per day so a result can be checked against them. Test: a coin with a gap in its window is not entered. | 3 |
| CT-05 | low | lab/carry.py:32; lab/carry.py:72 | `for t in range(t0, t1 - 1):` | The loop writes rows t0..t1-2 only. `run` then returns `out[t0:t1]` (line 72), so the last hour is a row of zeros: net 0, funding 0, `n_open` 0. Any average of `n_open` or any count of zero-net hours over the returned array includes a fabricated hour. | Return `out[t0:t1-1]`, or write NaN into `out[t1-1]`, and check the callers that average `n_open` (`scripts/run_carry.py`, `scripts/forward_carry.py`). | 1 |
| CT-06 | high | lab/flow.py:100; lab/flow.py:110; lab/flow.py:65-66; lab/flow.py:70-71 | `if s in manifest or (out / f"{s}.parquet").exists():` | A symbol is skipped forever once it is in the manifest, and the manifest is written even when some days failed (line 110 records `"used": len(parts)` against `"files": len(keys)`). `_one` returns None on any exception with no log (lines 65-66 and 70-71), so one failed day in a 3-year symbol is a permanent hole that the next run never fills. Research features then see NaN for that day (`flowfeat` and its 18 consumers) and nothing reports it. | Re-fetch keys absent from the parquet, log each failure with its key, and refuse to write a manifest row when `used < files` (or write it with `status: partial` and have `flowfeat.load` report the gap). | 3 |
| CT-07 | low | lab/sizing.py:29; lab/sizing.py:40-43 | `return r - (1 - factor) * r.mean()` | A NaN in the returns propagates: `scale_mean` returns all-NaN, `rck_leverage` never satisfies `float(np.mean(w ** (-lam))) <= 1.0` (NaN comparison is False), and it returns `(0.0, 0.0)` without an error. Zero leverage is conservative, so the failure is safe but silent, and `size()` then reports `binding` as "risk-constrained Kelly" for a zero it did not compute. | Raise `ValueError` if `not np.isfinite(r).all()` in `rck_leverage` (or in `size`). Test with one NaN. | 0.5 |
| CT-08 | low | lab/registry.py:66 | `row = {k: str(fields.get(k, "")) for k in FIELDS}` | `str(None)` writes the literal "None" into the register for any caller that passes `notes=None` or `prereg_sha=None`. The `_SHA` check (line 56) then rejects a "None" prereg, but a `None` note is stored as text. | `row = {k: "" if fields.get(k) is None else str(fields[k]) for k in FIELDS}`. | 0.5 |
| CT-09 | low | lab/tearsheet.py:55; lab/stats.py:5 | `def newey_west_t(r, lags=None):` | Two Newey-West implementations with different defaults and failure modes. `tearsheet` (lines 55-64) defaults to `max(10, 4*(n/100)**(2/9))` lags, has no NaN handling and returns `None` for a non-positive variance; `stats` requires `lag`, drops NaN with calendar-lag gaps, and returns NaN. A number from one and the other can disagree on the same series. `events.py:92` uses `stats`; `tearsheet.py:111` uses its own. | Make `tearsheet` call `stats.newey_west_t` (with the same lag), and add a parity test on one series. | 2 |
| CT-10 | low | lab/carrylane.py:473; lab/carrylane.py:493 | `one coin's failure leaves its file as it was` | The read or seed on line 473 (`old_p = pd.read_parquet(pf) if pf.exists() else self.seed(...)`) sits before the try block (which starts at line 476), so it is not covered by the handler. A corrupt parquet raises out of `one`, out of `ex.map` and out of `refresh`, so one bad file aborts the whole tick. The failure is loud, not silent, but the comment says the opposite. | Move lines 473-474 inside the try, or fix the comment. | 0.5 |
| CT-11 | low | lab/inference.py:76 | `var = (m @ s2) / n_obs - mean ** 2` | Variance by E[x²] − mean² loses precision when the mean is large against the spread. `np.maximum(var, 1e-30)` (line 77) then turns a cancellation to zero into a very large Sharpe, which the PBO rank uses. The bias is in the direction of looking like a winner. Unmeasured on this lab's return scale. | Compute the per-combination variance from centred blocks, or subtract the full-sample mean per column first. Test with a constant plus 1e-9 noise. | 1 |
| CT-12 | low | lab/inference.py:123 | `a_n = np.sqrt(2.0 * np.log(np.log(n)))` | For n ≤ 2 the inner log is negative or zero, `a_n` is NaN, and `poor = ... <= -a_n` is all False, so SPA's consistent variant silently stops distinguishing poor models. | Raise for n < 3 in `spa`. | 0.25 |
| CT-13 | low | lab/inference.py:29 | `denom = np.sqrt(1.0 - skew * sr + (kurt - 1.0) / 4.0 * sr ** 2)` | Extreme skew with a large `sr` makes the radicand negative, `psr` returns NaN silently, and `dsr` then returns NaN. Correct per the formula, but nothing reports it. | Return NaN explicitly with a flag, or raise, in `psr` when the radicand is ≤ 0. | 0.5 |
| CT-14 | low | lab/flowfeat.py:73; lab/flowfeat.py:80 | `vol24 = roll(np.nan_to_num(qvol), 24, "sum")` | Missing volume is silently zero in the trailing 24h sum, which inflates `oi_turnover` (the denominator is zero only when the whole window is missing) and `liq`. A thin day reads as high leverage crowding. | Use NaN-aware rolling sums and require a minimum count of valid hours. | 1 |
| CT-15 | medium | lab/xfund_v2.py:94-95 | `mark = None` | When the mark file is missing or unreadable, `load_daily` falls back silently to last-trade valuation. The blowout exit (line 126) and the held valuation (line 74) then change meaning with no flag in the output. A result can be run on the fallback without anyone seeing it. | Record the valuation source (mark or trade) in `Daily`, and have `replay` return it with the trades. Raise when a run asks for marks and they are absent. | 1 |
| CT-16 | low | tests/test_run_llphouse_guards.py:62-63 | `lh.check_raw(lh.RAW)` | `test_the_lane_raw_dir_matches_its_manifest` has no assert. It passes only if `check_raw` raises nothing; the implied assertion is `SystemExit` on failure, and the test depends on `data/` being present on the machine that runs it, so on a clone without data it fails rather than skips. | Use `unittest.skipUnless(lh.RAW.exists(), ...)` and assert the return value of `check_raw` (or its absence of error) explicitly. | 0.5 |
| CT-17 | low | requirements-test.lock:2; requirements-test.in:2 | `# Python 3.12; regenerate deliberately with uv pip compile --generate-hashes.` | The lock and input are compiled for Python 3.12 (`--python-version 3.12`), but `.venv` is Python 3.13.18 (`.venv/pyvenv.cfg`). pytest is absent from both. The test suite is `unittest` (447 files), so this does not block the suite, but the lock does not describe the environment that runs it. | Regenerate the lock for the interpreter actually used, or record which interpreter the lock serves. Document the unittest runner. | 1 |
| CT-18 | low | lab/okx_eea_public.py:97; lab/exposure.py:28 | `term = (int(row["expTime"]) - int(row["listTime"])) / (365.25 * 86400000)` | The year is 365.25 days here and in `lab/exposure.py:28` (`YEAR_MS = 365.25 * 86_400_000`), but 365 everywhere else (`lab/xfund.py:170`, `lab/xfund_v2.py:130`, `lab/tearsheet.py:30`, `lab/events.py:91`, `lab/daily.py:393`, `lab/carry.py:12`, which uses 24*365 hours). A ratio of 1.0007 between conventions. Small, but two annualised numbers from one book can disagree. | Put one constant in `lab/config.py` (`YEAR_DAYS = 365`) and import it. | 1 |
| CT-19 | low | lab/flow.py:55 | `w[c] = np.nan` | `reduce_book` silently fills any missing depth column (`b1..b5`, `a1..a5`) with NaN. If the bookDepth `percentage` values arrive as floats (`-1.0`), `cols` (line 26, `f"b{-p}"`) names them `b1.0` and every column becomes NaN with no error. Unverified: the dtype of `percentage` in the archive. | Assert that every expected column is present and non-NaN for a day before writing it. Add a test with float percentages. | 1 |
| CT-20 | medium | lab/flowfeat.py:1 (no test); tests/ (0 imports) | `"""Order-flow features from the hourly metrics and bookDepth tables`  | `flowfeat` is imported by 18 research scripts and by no test file. Its look-ahead conventions (the hour-close rule in the docstring, the quadrant encoding in `raw_features`, the `roll` windows, and `build`'s clock assertion, `lab/flowfeat.py:118`) have no test. That `assert` is skipped under `python -O`. | Add `tests/test_flowfeat.py`: a synthetic hour grid checking that row t uses only data stamped before t+1h, quadrant codes 0-3, and a NaN gap propagates. Replace the assert with a raise. | 4 |
| CT-21 | low | lab/carrylane.py:208 | `df = pd.DataFrame([r[:7] for r in out], columns=["t", "open", "high", "low", "close", "volume", "turnover"])` | Unverified against the API: the code assumes KuCoin kline rows carry seven fields. If a row has six, pandas raises (loud). If the field order differs, `close` may silently be another field, which is worse. | Check one raw response against the field order in the vendor docs, and assert the column names by key, not position. | 1 |

## Top 5 (ordered by value: what breaks money, truth of results, or the lab's rules first)

1. **CT-02 (gate, high).** `lab/gate.py:58`. The go-real screen can pass on a small slice of its days, and nothing reports the coverage. The owner reads `pass` as a result. Fix: report coverage and missing count beside the pass, and let the owner set the coverage rule. 2 hours.
2. **CT-06 (flow, high).** `lab/flow.py:100`. A partial order-flow download is never repaired, and its gaps are silent in every feature built from it. This touches 18 scripts. Fix: re-fetch missing keys and write a partial status. 3 hours.
3. **CT-01 (v2 replay look-ahead, medium).** `lab/xfund_v2.py:192` with `lab/xfund.py:198`. Every v2 backtest uses the full-history "dead" test to exit. Impact probably small, but it is look-ahead in a rule that the paper books do not use. Fix: pass the causal stale rule into `replay` and measure the delta on one book. 3 hours.
4. **CT-03 (carrylane entries, medium).** `lab/carrylane.py:722`. On a live day with a failed listing, a paper book can enter an unlisted contract, and the ticket is recorded as a real trade. Fix: block entries on any venue whose listing is unknown. 2 hours.
5. **CT-04 (carry funding gaps, medium).** `lab/carry.py:17`, `lab/carry.py:53-54`. Missing funding is silently zero in both the eligibility window and the realised P&L. Fix: a coverage floor for eligibility and a count of unbooked settlements per day. 3 hours.

What I verified as correct, so the lead does not spend time there: the signs in `xfund_v2.Book.interval` (lines 166 and 173: a long leg gains on a rise, funding paid by the long and received by the short); the ceiling-day buckets in `daily_prices` and `daily_marks` (no bar used before its close); `Daily.window` coverage (`xfund.py:85`); the window slice in `carry.trailing_apr` (`carry.py:21`, rows t-look+1..t); the charge sign and lead in `engine.forward_returns` (`engine.py:14`); `carrylane.fill_adj` (both branches reconcile to the close-to-fill gap); `merge` keeps only closed bars (`carrylane.py:31`); `inference.psr`, `expected_max_sr`, `cscv_pbo` rank (1 = worst) and the logit convention; `spa` and `model_confidence_set` structure; `lord_plus` gamma indexing; `bh`; `eb_shrink` posterior; `sizing` liquidation cap algebra (`0.5/(g+m)` equals the docstring `1/(2(g+m))`); `stats.newey_west_t` variance (`/n` on the sum, with Bartlett weights); `flowfeat` quadrant encoding (`flowfeat.py` line 26 of `raw_features`); `flow.needed_days` "warmup days before each" (`lab/flow.py:74-86`). No TODO, FIXME, XXX or HACK in `lab/`. No mutable defaults and no bare `except:`.

## Enhancements (things not broken but worth building)

- **Causal exit everywhere.** One stale-day exit rule, used by `xfund.py`, `xfund_v2.py` and `carrylane.py`, instead of three (CT-01). Evidence: `lab/carrylane.py:695`, `lab/xfund_v2.py:124`.
- **Coverage in every result.** A standard `coverage` and `n_missing` in `gate.go_real`, `carry.run` and `flow.build`, so a pass or a net shows its data share next to it (CT-02, CT-04, CT-06). Evidence: `lab/gate.py:28-31`, `lab/flow.py:110`.
- **One Newey-West.** Delete `lab/tearsheet.py:55-64` and call `lab/stats.py:5` (CT-09).
- **Tests where the money is.** No direct test for `lab/flowfeat.py` (18 scripts) or `lab/flow.py`. `lab/gate.py` (11 scripts) has one test file and no coverage case. `lab/inference.py` (18 scripts) has one test file that covers the formulas but not the NaN or short-sample edges (CT-11, CT-12). Evidence: the AST table in Scope.
- **Parity test for the v1/v2 pair.** `tests/test_xfund_v2.py:113` checks that v2 matches the frozen rule when no fix binds. Add a second case where `forced_fn` is given, so the parity covers the exit rule (CT-01).
- **Valuation provenance.** Return the valuation source (mark or trade) with each `replay` (CT-15). Evidence: `lab/xfund_v2.py:94-95`.
- **Annualisation constant.** One `YEAR_DAYS` in `lab/config.py` (CT-18).
- **Lock for the real interpreter.** Regenerate `requirements-test.lock` for the Python in `.venv` or document the unittest runner (CT-17).
