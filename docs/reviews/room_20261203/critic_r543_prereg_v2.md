# Critic report 2: maker_latency_v1 (R543) PREREG, before the freeze

Room 20261203, critic. Scope: `experiments/maker_latency_v1/PREREG.md`, `scripts/run_maker_latency.py`,
`tests/test_maker_latency.py`, and R513's `simulate`, `check_data`, `daily_test`, `coin_table` and `check_inputs`
(`scripts/run_passive_kraken.py`), with R513's `FINDINGS.md`. Nothing was run on the real data. Unit tests: 8 OK
(`.venv/bin/python -m unittest tests.test_maker_latency`). Synthetic checks only, in the scratchpad.

**Lab history (step 0).** Two lines. The lab has not measured a latency or first-candle-delay cell on R513's data:
the "latency" hits are the rejected v1 critic, `reader_maker.md:25` and `reader_limit_fills.md:122` ("Latency between
decision and order arrival is unmodelled"), and EDGE_MAP and DIRECTION notes on other lanes. The "first candle" hits
are triage and audit notes on other data (`room_20261125d/critic_triage.md:19`, `room_20261202/audit_blocked_a.md:27`).

**Headline.** The reproduction and the window arithmetic are right. The problems are in the decision rule (it reads a
level, not a dependence), in the forecast (its probabilities do not follow from its own ranges), in the benchmark
(latency is charged to the maker only), and in the input block (it does not hash the data's sources).

## Findings, ranked by severity

| # | path:line | quote | problem | fix |
|---|---|---|---|---|
| 1 | `PREREG.md:50` | "mean ≥ 2.5 bp (half of R513's +4.91) and NW t ≥ 2.0" | ROBUST is a level test at lat 5. It says "does not rest on the first five minutes" (`PREREG.md:63-64`), but a fall of up to half (4.91 to 2.5) passes. The paired difference lat5 minus lat0 is reported only (`PREREG.md:57-59`). It shares almost all fills with lat0, so its SE should be far below the level SE. That makes it the better-powered decider. (SE not computed here.) | Decide on the paired daily difference and its NW t, with a stated drop threshold. Keep the level as reported. Or rename ROBUST to "saving ≥ 2.5 bp at 5-min lag". |
| 2 | `PREREG.md:86` | "P(ROBUST) = 0.35, P(WEAK) = 0.40, P(FRAGILE) = 0.25" | Does not follow from `PREREG.md:80-85`. With f1 uniform on 10-30%, r uniform on 50-95% (my priors, the PREREG gives only ranges) and M_new 90: P(fall ≤ 1.7 bp, needed for ROBUST) ≈ 0.13 and P(fall ≥ 4.9, FRAGILE) ≈ 0.41. At M_new 60 (the floor), P(ROBUST) ≈ 0.23 and P(FRAGILE) ≈ 0.20. No M_new in 60-155 gives P(ROBUST) ≥ 0.35. The central case (fall 2.5, mean about 2.4) sits below the ROBUST line (about 3.2), so WEAK is the mode. | Derive the three probabilities from the stated ranges and write the derivation. State the priors used. Write the row in `registry/forecasts.csv` (no R543 row exists yet; grep). |
| 3 | `PREREG.md:81` | "60-155 bp (assumed)" and "(M_new + 9.29)/100" | Neither bound is sourced. 9.29 should be mean(hs) − 2 over the newly missed orders. The coin-equal mean of thin-coin hs is 11.67 bp (median 9.59), which gives 9.67, not 9.29. The order-weighted value is not given. The 60 floor is unexplained. The R513 average excess of misses is 133 bp over taker (`experiments/passive_kraken_v1/FINDINGS.md:32`), so the total miss is about 153; newly missed orders are orders that dipped through the limit and never again, so their drift may sit below that average. | Source each number with path:line, or report M_new as a range from the run's own misses (the run is the place to compute it, not this review). Widen the floor until it is justified. |
| 4 | `PREREG.md:77` | "f1: 10-30% (assumed; 63.6% of thin orders fill within 1 h)" | "63.6%" has no path:line. `FINDINGS.md:41-48` gives fill rates by bucket only (51%, 75%, 96%...). Likewise 0.852 (`PREREG.md:80`) has no citation (`FINDINGS.md:30` says "85%"). | Cite `passive_kraken_v1/results/report.json` keys or `FINDINGS.md` lines for each number. |
| 5 | `run_maker_latency.py:66` vs `:62` and `run_passive_kraken.py:184` | `sel = inside & (tt >= t0 + lat * 60_000)` | Benchmark asymmetry. Latency is applied to the maker order only. The taker comparison (`taker_bp`, `:45`) is an immediate order at t0 on the t0 mid, and the miss charge uses the mark at t0. A bot's taker would also arrive late. The saving therefore measures "maker late against taker on time". The PREREG says the latency is in the rule (`PREREG.md:89-90`) but not the benchmark. | State the benchmark in the PREREG. Either delay the taker alternative too (using the 1-min data in fix 7) or say the saving is against a zero-latency taker, and that the verdict only bounds the maker's fill loss. |
| 6 | `run_maker_latency.py:121` | `"share_abs_above_hs": float((gap.gap_bp.abs() > gap.hs_bp).mean()),` | Bug. `gap_bp` is NaN when the t0 candle has no volume (`:52`), and NaN > x is False, so NaN coin-days stay in the denominator. The mean on the line above (`:119`) drops them. Synthetic check: `coin_days` came out 1 (the NaN row is dropped there), so the share uses a different denominator; by code reading it is over 2. | Use `gap.loc[gap.gap_bp.notna()]` before both statistics, or divide by `coin_days`. |
| 7 | `PREREG.md:89-90`; `run_maker_latency.py:66` | "Five minutes is coarser than a real order's latency (seconds)." | Lat 5 drops the whole first candle, so it is a pessimistic cell for a seconds-latency bot, which keeps most of the first candle's later prints. The bracket "lat 0 and lat 5 cells bracket it" holds only if fills are monotone in lat (not measured). Kraken's 1-minute candles would give lat 1 and lat 2 cheaply, and the lab already fetches Kraken charts. Whether 1-min candles exist for these symbols and how far back is unchecked here. | Fetch 1-min trade candles for the thin coins (data first, step 4) and add lat 1 and lat 2 as cells. Or state that the bracket is by monotonicity and unmeasured. |
| 8 | `run_maker_latency.py:115-124`, `PREREG.md:45`, `FINDINGS.md:35` | "Sides: buys saved +8.05 bp, sells +1.77 bp at H = 6 h. Prices fell over most of the window." | The decided verdict pools both sides. Direction in the window could move the lat effect (buys fill more in falling prices). The PREREG reports sides (`PREREG.md:57-59`) but does not decide on them. | Decide on the side-balanced mean (average of buy and sell daily means), and require each side to be at least WEAK in the reported table. |
| 9 | `tests/test_maker_latency.py:19` | `MARK = pd.DataFrame({"t": [T0, T0 + H, T0 + 6 * H], "open": [100.0, 100.0, 100.0]})` | The mark never moves, so the miss drift branch (`run_passive_kraken.py:189`, copied in `run_maker_latency.py:59`) is never exercised, and every test uses H = 1 only (`:30`, `:38`, ...). The equivalence test would not catch a sign or horizon error in the drift term. The real `reproduce()` would catch it on the real data, but only after the run. | Add a randomized equivalence test: random-walk marks, several t0 and horizons (1, 6), both sides, lat 0, k 1, against `R513.simulate` row by row. Synthetic data, allowed. |
| 10 | `run_maker_latency.py:133-134` | `raise SystemExit("results exist: this lane is read once")` | The once-guard checks only `summary.json`. A reproduction failure (`:148-149`), a crash, or a SystemExit before `:163` leaves no record. The lane can then be re-run after a code change. `rows_h6.parquet` is written before the summary (`:162`). | Write a `started` marker before the first statistic, and refuse if it exists. Record a reproduction failure in the result, as a fail. |
| 11 | `PREREG.md:104-115` (inputs) | `SHA scripts/run_maker_latency.py` ... `SHA results/rows.parquet` | Not hashed: the sources of `coin_table()` (`run_passive_kraken.py:111-116`: `symbols.csv`, `books_20261118.json`, `books_20261119.json`, `kraken_volume.csv`, `volume.csv`), which set the thin flag and every hs. Also the 132 receipts (`run_passive_kraken.py:198-206`): `check_data` trusts them, so a rewritten receipt passes silently. (Placeholders and the missing sidecar are the usual pre-freeze steps, not findings.) | Add those files to the inputs block, plus the receipts directory (as a list or as a manifest hash). |
| 12 | `PREREG.md:63-64`; `run_maker_latency.py:82` | "ROBUST ... mean ≥ 2.5 bp" with `verdict`: `if test["mean_bp"] >= MATERIAL_BP and test["nw_t"] >= 2.0` | The 2.5 floor never binds. At R513's SE (4.91 / 3.03 = 1.62, `PREREG.md:84`), t ≥ 2 needs a mean of 3.24, above 2.5. The floor is a dead condition at this SE, and the text suggests two independent tests. | Drop the floor, or raise it to the mean that makes the t condition meaningful. |
| 13 | `PREREG.md:72` | "Costs at 1x/2x/3x (CLAUDE.md, step 4) do not apply" | The exemption is reasoned but CLAUDE.md does not grant it. The lane changes the Kraken leg's cost in the carry books (`FINDINGS.md:55-58`, R508 at 2x). | Keep the exemption, but report what the verdict does to R508's 2x line in one line. |
| 14 | `PREREG.md` (no row) | (no base rate) | CLAUDE.md asks for the family's pass share. `scripts/base_rates.py` gives carry 0.55 (29 decided). The PREREG cites none. | Add the carry base rate and the prior used. |
| 15 | `run_maker_latency.py:114-125` | `"signed_gap_on_first_candle_fills_bp": float(np.nanmean(...))` | Sign is right under the limit-side reading: buy `-gap` (positive when open below mark), sell `+gap`. But "on the order's side of the mark" is ambiguous for a buy. A first-candle fill set with none gives "Mean of empty slice" (checked). | Say "on the side where the limit sits". Guard empty sets. |
| 16 | `PREREG.md:65-66`, `:67-68` | "The maker route stays an upside in the Kraken legs' cost model" | WEAK and ROBUST both keep the maker as upside, with real fills (N2) as the test. Acceptable, but "stays in the cost model" should not be read as adopted. | State "not adopted". |
| 17 | `tests/test_maker_latency.py` (absent) | (no test) | No test for `describe()`, `paired()` with missing cells, `reproduce()` on an index mismatch, or the 2.5 and 2.0 boundaries in `verdict` (`:82`). | Add the four, all synthetic. |

## Answers to checks 1-6

1. **lat 0, k 1 reproduces R513.** Yes, as far as the code goes. The window is correct: `tt >= t0 + lat * 60_000`
   drops exactly one 5-min candle at lat 5 and three at lat 15, and `tt + M5 <= end` is R513's strict close (`:184`).
   The strict `<` and `>` (`:186-188` vs `run_maker_latency.py:63`) match. The limit is `mid * (1 - sgn * k * hs_bp / 1e4)`,
   which equals R513's `mid * (1 - sgn * hs)` exactly at k = 1 (sgn ±1, so no rounding change). The miss, taker and
   maker costs match (`:45`, `:59`, `:68`). The mark is the same dictionary. `reproduce()` aligns on
   `(key, t, side, h)` with `sort_index()` on both sides and an `equals` check, and it filters R513's rows on
   `thin` and `h in (1, 6)`. That matches how R513 saved them (`run_passive_kraken.py:236, 253`). No off-by-one found.
   The synthetic test only covers constant prices, so the real check is the run's own `reproduce()`, which stops the
   run on a mismatch (`:148-149`).
2. **Latency design.** It tests a level, not a dependence (finding 1). The benchmark is asymmetric (finding 5). The
   5-minute grid is coarse (finding 7). The decided cell, lat 5 at k 1 and H 6 h, is a sensible single pre-set choice
   (R513's own decided horizon, one candle of delay). The verdict thresholds are not proportionate: ROBUST allows a
   fall of up to 49% (4.91 to 2.5) and is described as "does not rest on the first five minutes"; WEAK covers
   everything from 0 to 3.2, which includes a fall that a reader would call material; FRAGILE is a pessimistic
   cell's result and drives a cost-model decision (`PREREG.md:70`). The text should say FRAGILE is "at a
   five-minute lag that drops a whole candle". "Rests on" is never defined.
3. **Forecast.** The decomposition arithmetic is right. Newly missed = 0.852 f1 (1 − r): f1 0.2, r 0.85 gives 2.6
   points, and 0.4-12.8 points at the ends (`PREREG.md:80`). The per-point cost is M_new + hs − 2, which is the miss
   cost minus the filled price, and the 9.29 is the unsourced mean hs − 2 (finding 3). The probabilities do not follow
   (finding 2). The power line is right: 4.91 / 3.03 = 1.62 SE. ROBUST then needs about 3.24 (t 2), a fall of
   about 1.67. FRAGILE needs a fall of 4.91 (`PREREG.md:84-85`). The power covers the level only. It has no power to
   tell a fall of 2 bp from none, which is what "rests on" needs.
4. **describe().** The signed gap's sign is consistent with the limit side: buy `-gap` is positive when the open is
   below the mark (`run_maker_latency.py:115`). `first_candle_fill` means the fill whose t0 candle went through the
   limit (`:64`), and `first_candle_fill` is only True where `fill` is True at lat 0 (correct). The dedupe on
   `(key, t)` is right because the gap is the same for both sides (`:114`). Bugs: the NaN denominator (finding 6),
   the empty nanmean (finding 15). The merge on `key` is fine (`:112`).
5. **Code bugs and tests.** Findings 6, 10, 15, 17. The `reproduce()` check compares `fill` as `fill_cons` (`:105`).
   That is right, since R513's `fill_opt` equals `fill_cons` (the PREREG notes this). `verdict` with NaN means: a NaN
   mean with a finite t cannot happen. Otherwise it is correct.
6. **The earlier critic's 18 rows.** Addressed: 1, 2 (queue claim dropped), 3 (k in half-spreads), 8 (latency
   modelled), 10 (1 trial, `PREREG.md:101`), 12 (row-level reproduction), 13 (`rows_h6.parquet` saved),
   15 (UNDEFINED branch). Partly: 6 (floor now redundant, finding 12), 7 (fetch cost, but the FRAGILE/ROBUST actions
   are still stated as cost-model moves), 9 (placeholders, the sidecar and forecast row are pre-freeze steps), 11
   (exempted, not granted), 14 (sell-side equality now tested, the drift branch and t0 boundary not). Not applicable
   to this lane: 4 (newly-missed charge, now the forecast's M_new, finding 3), 5 (forecast, finding 2), 16 (volume),
   17 (fill by distance), 18 (addendum sentence removed). Open: 4 and 5 are the same question as findings 2 and 3.

## What I could not check

- The run and any statistic on the real data (not allowed). So the paired SE, the true M_new of first-candle-only
  fills, the lat-5 mean and the side split are all unknown here. The probabilities in finding 2 rest on my uniform
  priors over the PREREG's ranges.
- Whether Kraken's charts API serves 1-minute trade candles for these symbols back to August (finding 7).
- The source of 0.852, 63.6% and 9.29 beyond the R513 text (finding 4 and 3).
- `lab/stats.newey_west_t` was read only as far as its signature and return. Its lag handling was not checked
  against the daily series.
- `run_clockflow.check_inputs` was read only for its line format ("SHA <path>" per line). The placeholder
  replacement and the sidecar were not checked, as instructed.
- The forecast row, the lane-families row and the sidecar do not exist yet (grep). Their format was checked against
  existing rows only.
- The quality of the 5-minute `volume` column for R513 and whether it moves with the thin coins' books.
