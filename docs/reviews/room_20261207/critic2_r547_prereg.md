# Critic 2: R547 stockperp_gap_v1 PREREG (second pass, room 2026-12-07)

Critic: Haiku room critic, second pass. Scope: the rewritten `experiments/stockperp_gap_v1/PREREG.md`, `scripts/run_stockperp_gap.py`, `tests/test_run_stockperp_gap.py`, `docs/GATES.md` (reserved section), and the first critic's items A1-A11.

Not read: anything under `data/*/reserved/`, any `journal/`, `data/hip3list` rows at or after 2026-11-16. No MCP tool called. `run` not executed.
Checks run: `unittest tests.test_run_stockperp_gap` (16 tests, OK); sha256 of every non-reserved row of the PREREG table (all match); recomputation on open files with `t < cut` (scratch scripts in the session scratchpad); `scripts/base_rates.py --family carry_tradfi`; listing dates from `data/kraken_hist/contracts.csv` (public metadata, the PREREG's own source).

## Verdict

Not ready to freeze. The code is mostly sound: no PASS path found, C2 is never decided, the hashes match. Three things block the freeze. (1) The reserved sample is read by hashing before the read-once sentinel. (2) The stated side is described as "fixed from the venues' rules", but it was reversed by the open set. The open-set analogue of the decision already fails 2 of 4 checks, and the P(PASS) = 0.27 forecast ignores that. (3) The power section uses an iid model, while the daily nets have lag-1 autocorrelation of -0.58, so the t-statistic depends on the estimator.

## (a) First-critic items A1-A11 on the rewritten PREREG

| Item | Status | Why (path:line, short quote) |
|---|---|---|
| A1 GATES conflict, single lane | **Partly** | GATES now has a Kraken paragraph and a "Kraken 1" row (`docs/GATES.md:69-72`, `:87`). But the paragraph is "written here 2026-12-07", by this lane's author. The rule still says "One frozen batch PREREG lists every candidate, with Bonferroni over the batch" (`:75-76`). C2 is run on the same reserved sample, so it is a candidate under that rule (see (c)). The owner or GATES must ratify. |
| A2 false "no lane has read" claim | **Resolved** | PREREG `:15-21` now names R525's open names and labels the open set "gate 0, seen data" (`:47`). The reserved-name claim was not re-checked against `gap_breadth_v1/symbols.csv`. |
| A3 stale input hashes | **Resolved for now** | All 60+ non-reserved rows of the table (`:178-281`) match the files today. I did not hash the reserved parquet rows (reading them is forbidden). The table must be refreshed after any runner edit. |
| A4 read-once guard | **Partly** | Sentinel is now exclusive-create before the reads (`run_stockperp_gap.py:359-362`). But `check_inputs` hashes all reserved parquet bytes at `:356`, before the sentinel. Inside one run the sample is loaded 4-5 times (`:282`, `:294`, `:307`, `:371`). |
| A5 EUR placebo | **Partly** | EUR is reported (symbols.csv `decides=no`; PREREG `:127-131`), and a sign is predicted (`:137-138`, `:149-150`). No decision contrast is pre-registered. The mechanism ("less leverage demand") is not derived. |
| A6 dividends | **Not resolved** | PREREG `:107-112` keeps dividends "in the book" with no ex-date rule. The sign of the cost on each leg is left as "not known" (xyz adjustment). |
| A7 forecast prior | **Partly** | Family is now carry_tradfi, but "Both pull π to 0.45" (`:149-150`) is asserted. `base_rates --family carry_tradfi` prints "implied prior 0.66" using size 0.0026, not the PREREG's 0.05 (with 0.05 and 0.33 the prior is 0.62). |
| A8 gap formula and clamp | **Partly** | The formula is written (`:29-31`), c is not given. "xyz caps what its longs pay near the half floor" (`:33`) conflicts with the open-set xyz mean of 7.1%/yr against 5.48 (see (b)). |
| A9 cadence and unit | **Mostly resolved** | Cadence assert in code (`:114-122`, `:375-379`) and PREREG (`:97-98`). Kraken manifest is in the table (`:193`). The "rate_usd / rate within 0.3%" claim (`:51`) is false (see (b)). |
| A10 missing files fail open | **Mostly resolved** | `check_files` precedes the loads (`:89-94`, `:103`). It runs per set, so the files of `reserved_all` are checked after `reserved_stocks` has been read (`:294`, `:371`). |
| A11 GOLD_GLD in the decided set | **Resolved** | `symbols.csv` GOLD_GLD `decides=no`; PREREG `:73`. |

## (b) Numbers in §4 and the open-set pilot against `pilot_open/pilot.json` and open-file recomputation

| PREREG claim (line) | JSON or recomputation | Verdict |
|---|---|---|
| Kraken 13.8-44.6 (mean 28.4), xyz 2.0-9.5 (mean 7.1), gap -4.4 to -37.9, mean -21.3; Kraken above on 59-92% (`:39-40`) | `funding_gap_pct_yr` for the 7 stock pairs: 13.82-44.61 (28.35), 1.99-9.47 (7.10), -4.35 to -37.94 (-21.25); shares 0.59-0.92 | Match |
| Half the gap 10.6%/yr, 2.9 bp/day (`:40-41`) | 21.3/2 = 10.65; 10.65/365 = 2.9 bp | Match (arithmetic) |
| Both venues ≥20 settlements on ≥96% of settled days (`:50`) | min `cadence_share` 0.9615 (PLTR/Kraken) | Match |
| "rate_usd / rate equals the day's close within 0.3%" (`:51`) | Recomputed on open files: median |error| 0.5-2.1%, share within 0.3% only 15-48% | **Mismatch** |
| SKHY/SKHX median log ratio -1.97, price ratio 0.14 (`:52`) | -1.9707; exp = 0.139 | Match |
| "Its price legs lost 2.97% of a slot in 52 days" (`:53`) | not in JSON (`by_coin` omits SKHX) | **Unverified** |
| Other nine within ±0.2% (`:54`) | max |log ratio| 0.15% (NBIS) | Match |
| Stocks w/o SKHX: 52 days, 0.39 bp, 0.72 on capital in use, 54%, NW t 1.01, 2x -0.19, 3x -0.77 (`:55-56`) | n 52, 0.388, 0.7235, 0.536, 1.008, -0.189, -0.766 | Match |
| With gold, silver: 95 days, 0.47 bp, 1.07, 44%, t 2.15, 2x +0.15, 3x -0.16 (`:56-57`) | n 95, 0.468, 1.075, 0.435, 2.147, +0.152, -0.164 | Match |
| By month: Aug 0.30, Sep 0.27, Oct 0.97, Nov 0.05 (`:57`) | 0.297, 0.267, 0.968, 0.052 | Match |
| Funding added 13.0% of a slot, price legs +0.4% (`:58`) | not in JSON; `funding_share` 0.966 is a share of gross | **Unverified** |
| C2 -0.07 (stocks), +0.04 (all) (`:59`) | -0.075, +0.038 | Match |
| Gap Sep -3.4 (five pairs), Oct -16.9, Nov -18.3 (`:60`) | not in JSON. Recomputed (simple daily means, both legs settled): Sep -3.0 (five incl. SKHX); Oct -20.0 (eight incl. SKHX; -23.7 for seven stocks); Nov -18.3 (eight incl. SKHX) | Nov matches; **Sep and Oct do not**; pairs and weighting unstated |
| Predictions: "NW t ran 1.7-2.2 times the iid t" (`:143`) | daily iid t vs NW: open stocks 0.40 vs 1.01 (2.55×); open all 1.01 vs 2.15 (2.12×); C2 stocks 2.58× | **Mismatch** for the decided analogue |
| "At a mean of 0.6 bp and sd 5 over 250 days the iid t is 1.9 and the NW t 1.9-3.8" (`:143-144`) | iid t = 1.90 (match). With 1.7-2.2× the NW t is 3.2-4.2, not 1.9-3.8 | **Internal mismatch** |
| Capital in use about 0.76 (six from early March, three from early September) (`:137-138`) | `contracts.csv` `listed_ms`: six on 2026-02-06 (TSLA, NVDA, HOOD, GOOGL, CRCL, AAPL), three on 2026-08-05 (AMZN, COIN, META). Eligibility at listing + ~30 days gives 0.76 | Match; PREREG names only META's date |
| Break-even 0.12 bp/day at 1x over 250 days, 0.25 at 2x (`:139-141`) | 30 bp of capital over 250 days = 0.12; 60 bp / 250 = 0.24 | Match |
| P(C1 PASS) = 0.45×0.55 + 0.55×0.05 (`:146`) | 0.275, written 0.27 | Rounding (minor) |
| Prior "0.66 at power 0.5" (`:147`) | base_rates uses size 0.0026: (0.33-0.0026)/(0.5-0.0026) = 0.66. With the PREREG's 0.05 it is 0.62 | **Inconsistent α** |
| Runner docstring "Kraken ~23%/yr against ~9% on xyz" (`run_stockperp_gap.py:12-13`) | open stocks: 28.4 and 7.1 | **Mismatch** (file is hashed) |

Other numbers checked and matching: SKHY ratio, cadence threshold, 9 names, §0 R475 "+10.11%/yr" not re-checked (registry not read).

Unit check, daily structure (this is the key number the PREREG does not show): open stocks C1 daily nets have lag-1 autocorrelation **-0.58** (lag 2 +0.12, lag 3 -0.25); all nine pairs -0.56. Funding is 97% of gross. The daily sd of 4.5-7.1 bp is mostly price-leg noise that reverses. Iid t on 5-day sums is 1.83 (n 10), on daily nets 0.40, and the NW t is 1.01 (open stocks). The verdict depends on the estimator.

## (c) Code

- **Read before checks.** `check_inputs` hashes every reserved parquet listed in the table (`run_stockperp_gap.py:356`; table `:195-260`), before the sentinel at `:359`. The PREREG says the sentinel is created "before the first reserved read" (`PREREG:92`). This is false as written. `check_t` runs after the read (`:67-68`, `:74-75`), and the PREREG says "every t lies in [2025, cut)... before anything is read" (`:94`). Fails closed, but the wording is wrong.
- **Read twice.** Yes, within one run: decided set (`:371`), `reserved_all` (`:371`), EUR (`:371`), reload of `kept` (`:307`), and `spikes()` re-reads funding (`:282`). No information leak (same data, no decision on the second read), but "read once" means "one run".
- **PASS leaks.** None found. `decide()` is NaN-safe (`:257-260`: NaN compares False). Cadence failure overrides verdicts (`:375-379`). Fewer than 5 kept pairs raises (`:302-303`). Exceptions go to the UNREADABLE path with no `books` (`:381-383`). `summarize` returns no p below 3 days (`:221-223`), which decides UNREADABLE.
- **C2 never decided.** Confirmed: `verdict = decide(r) if (name == decides_name and cand == "C1_fixed")` (`:313`).
- **`level()` / `level_pass()`.** Match the PREREG (`:125-138`, ±log 1.02). A pair with fewer than 20 common fresh days is dropped silently (`:133`), which the PREREG does not state.
- **Reload in `books()`.** `kept` is reloaded (`:306-307`) and K = len(kept) (`:309`). Consistent with the PREREG.
- **ALPHA.** 0.05 one-sided, `p <= alpha` (`:46`, `:257`). Consistent with the PREREG only if C2 is not a candidate. GATES says "one frozen batch PREREG lists every candidate, with Bonferroni over the batch" (`GATES.md:75-76`). C2 is a second rule run on the same reserved sample and reported with its p-value. Either α = 0.025 for C1, or C2 is not a candidate and the PREREG says so.
- **Cut.** `nd` covers 2026-11-16 (`:100`), so the last interval marks at the cut instant (first critic C3). It is documented in PREREG `:84-85`.
- **Tests.** 16 pass. None covers the sentinel, the order of the hash and the read, the missing-file path with a second set, or the cut-spanning bar.

## (d) Power and forecast arithmetic

- **Power is the wrong model.** PREREG `:143-145` uses iid daily sd. With lag-1 autocorrelation -0.58 the sd of the mean is not sd/√n. The NW ratio is 2.55 for the decided analogue, not 1.7-2.2.
- **The decided rule on open stocks already fails 2 of 4 checks.** Open stocks C1: NW p = 0.157 (fails p ≤ 0.05), 2x = -0.19 (fails), trimmed +0.33 (passes), leave-two-out +0.14 (passes). The forecast P(PASS) = 0.27 (`:146`) is not conditioned on this. The "all" set passes p and 2x, but it includes gold and silver, which are not in the decided set.
- **Conjunction power "taken as 0.55"** (`:145`) is not derived. The leave-two-out check subtracts the two best pairs' P&L; on the open stocks that was 0.25 bp/day out of 0.39. At a true mean of 0.3 the check is near zero.
- **1x mean 0.3-1.2 bp/day** (`:137`) is consistent with the pilot scaled by capital in use (0.39 × 0.76/0.54 ≈ 0.55). Plausible, but the Fermi gap-to-yield link (2.9 bp/day at full capital for -21.3%) is not reconciled with the realised 0.39 bp in the pilot.
- **Gap band -30 to -5** (`:134`) contains the open-set mean, but the open months move from -3 (Sep) to -18/-20 (Oct-Nov). The P(gap in band) = 0.55 is not derived.
- **What I would change:** simulate power for the four-check conjunction on the open pilot's daily structure (block bootstrap of `pilot_daily.csv` nets, scaled to the predicted gap band and 0.76 capital in use). Then P(PASS) = π·power + (1-π)·α with π from the open analogue, not from the family pass rate.

## (e) Forks beyond what the PREREG lists

1. **Side provenance.** The Method line says "side fixed from the venues' rules" (`PREREG:7-8`), but the side was reversed after the open set (`:11-13`; runner `:11-13`: "fixed before the freeze from the open set"). The Method line is misleading.
2. **Estimator.** Daily NW lag 10 is chosen. Weekly aggregation moves the open-stock t from 1.0 to 1.8. The block-bootstrap p (reported) is not a decision. No pre-commitment.
3. **Two-pair leave-out** is chosen from the reserved P&L (`run_stockperp_gap.py:227-228`). Known and designed, but it is a post-hoc selection on the same sample.
4. **Level tolerance 2% and cadence 90%** were set after the open set (SKHX at 0.14; open cadence min 96%). No effect on the nine names, but disclose.
5. **Dividends.** "Stay in the book", with an unknown xyz adjustment. The sign of the ex-date effect is chosen after the data design.
6. **Costs 15 bp per leg** are assumed; the xyz 9 bp taker is a reader's reading (`PREREG:110-112`). A 2x/3x check depends on this.
7. **Batch α** (see (c)).

## (f) Fix before freeze, in order

**MUST**
1. Restate the side provenance (`PREREG:7-8`; runner `:11-13`): the side was chosen after the open-set pilot reversed the first draft. Put the open-stock analogue (NW p 0.16, 2x -0.19) in §4 beside the forecast. Re-derive P(PASS) (0.27 is not supported by it).
2. Batch α. Decide whether C2 is a candidate. If yes, α = 0.025 for C1 (GATES "Bonferroni over the batch"). If no, say so in the PREREG and in the GATES row, and do not headline C2.
3. Read-once order in `run()`: check all rows' files and non-reserved hashes first; create the sentinel; only then hash or read the reserved rows. Call `check_files` for every row before the first `load`. Change "read once" to "one run reads the sample N times". Add a test for the order. Refresh the hash table (runner, test, PREREG) after the edit.
4. Estimator: pre-commit NW lag 10 as the decided estimator with a reason (ACF -0.58), and state the open-stock result for 5-day sums (1.83) and daily NW (1.01) so a reader can see the sensitivity.
5. Power: replace the iid calculation with the simulation in (d). Fix "1.7-2.2×" (2.55 on open stocks) and "1.9-3.8".
6. Dividends: pre-register either an ex-date exclusion, or a sensitivity with xyz adjusted and unadjusted, and the sign of each leg's cost.
7. Correct numbers: "rate_usd / rate within 0.3%" (actual median 0.5-2.1%); Sep -3.4 and Oct -16.9 (recomputed -3.0 and -20.0; Nov -18.3 matches), with the pairs and weighting stated; "2.97% of a slot" and "13.0% of a slot, price legs +0.4%" (not in `pilot.json`; cite a file or drop); prior 0.66 (base_rates uses α 0.0026, PREREG 0.05); P = 0.275 not 0.27; runner docstring 23%/9% vs JSON 28.4/7.1 (requires re-hash).
8. xyz mechanism: state c, and reconcile "caps near the half floor" with the open-set xyz mean of 7.1%/yr (above 5.48).
9. GATES: the Kraken paragraph and row were written by this lane on 2026-12-07. The owner or GATES must ratify the sample and the batch before the freeze.

**NICE TO HAVE**
- Say the pair with fewer than 20 common fresh days is dropped (`:133`).
- Fix the wording "before anything is read" for `check_t` (`PREREG:94`).
- Tests for the sentinel, the file check before loads, and the cut-spanning bar.
- List AMZN and COIN (2026-08-05, from `contracts.csv`) with META.
- Unobserved days per leg in the report (D9 of the first critic).
- Define the leave-two-out mean ("the two pairs earned zero, capital idle") in the PREREG.

## Rule check

No rule broken. No MCP tool was called. No reserved file was opened (the `contracts.csv` listing dates are public metadata the PREREG names as its source). No `journal/` folder was opened. `run_stockperp_gap.py run` was not executed. Open files and `data/hip3list` rows were read only with `t < 2026-11-16`. Scratch scripts are in the session scratchpad. This report is the only file written under the repo.
