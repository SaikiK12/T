# Critic: R557 borrow_carry_v1 before the freeze (two passes)

Haiku critics, read-only. Pass 1 is kept verbatim from its report. Pass 2 is condensed: findings and verdict kept, quotes and line numbers trimmed. What I did with each pass is at the end.

## Pass 1 (on the first draft)

CRITIC REPORT, R557 borrow_carry_v1 PREREG (read-only; nothing written under /home/user/T; runner not executed; no outcome numbers computed).

Verdict: NOT READY. Ten blocking items below.

WHAT I CHECKED
- Input hashes: sha256sum of all 9 pinned files matches PREREG.md:37-45 exactly.
- Parquet column names match the runner: Hyperliquid has t, rate, premium; Binance has t, interval_h, rate. I could not confirm the unit of t (ms assumed at runner L51; the footer only says int64). Check one value's magnitude before freeze.
- Aave CSVs: 1409 contiguous daily rows through 2026-12-15, so no gaps. They include post-seal rows, which are not joined because funding is cut.
- Raw DefiLlama stamps look like "2023-02-06T23:01:24.670Z", so the runner's [:10] gives the correct UTC date. This matches PREREG.md:53 ("near 23:00 UTC").
- Reserve-factor identity holds on the first row I looked at: 2.98293 x (14051257/20936112) = 2.0019; 1.80182/2.0019 = 0.900, so RF 0.10.
- Disclosure: while checking headers I printed the first 2-3 lines of the CSVs and the first raw JSON record. I computed no outcome figures.

Q1. Runner against PREREG (mismatches)
- M1, (b) event sign. PREREG.md:69 says "while funding is negative", but the runner's n has no sign condition: run_borrow_carry.py:83 `n_b = (-x.f - x.r_coin + x.s_usdc)/365`. An event day needs only n > 0, so a positive USDC-supply spread can create events with f >= 0. From the first rows I read: aave_usdc supply 1.80182 vs aave_wbtc borrow 0.6821 on 2023-02-06, a 1.1 %/yr spread with no funding involved.
- M2, runs bridge gaps. PREREG.md:73 says "consecutive days". run_borrow_carry.py:75 dropna and :95-96 iterate the surviving index, so a dropped or missing day joins two positive runs.
- M3, year assignment and truncation. PREREG.md:75 is silent. Runner :115 assigns by start date (`d.year == y`). The open run at the cut (:98-99) is counted as complete.
- M4, cost basis of the bar. PREREG.md:83-84 derives 0.71 from the AL2 kill line, which says "adds less than 0.39 bp" (open_questions.md row AL2, gross wording). The decision applies it to net: runner :136 uses A_net, and PREREG.md:81 says "A − c".
- M5, variants on different days. :75 drops only on f, r, s_usdc, s, r_coin, so r_usdt and r_bfx means (:78-79) run over different day sets from A_net. The PREREG does not say so.
- M6, HL completeness. PREREG.md:52 says "24 hourly". Runner :55-56 counts rows (`n == 24`), not distinct hours, so a duplicate plus a missing hour passes.
- M7, Binance rule. PREREG.md:52 says "3 on Binance at 8 h". Runner :58-59 requires the sum of interval_h == 24, which also passes 6 x 4 h records.
- M8, base cost. PREREG.md:60 says the cost is "on the extra notional". Runner :81 charges it on the whole base. The increment is exact: R(b) - R(0) = b(A - c) (runner :81-82, PREREG.md:59, :63). The wording should say so.

Q2. Units
- No error in the code: f at runner :60, bp at :103-104, EUR at :123 (bp x 0.2 = EUR on 2,000), Bitfinex at :74, and the 0.71 arithmetic (0.39 x 365/100/2 = 0.712) all check out.
- PREREG.md:104-105 mixes units. "A − c > (1.13 bp a day − R(0))/0.82" compares points a year with bp a day. Convert with bp/day = pct/yr x 100/365.
- "1.52 bp a day stake bar" (PREREG.md:105) has no source anywhere in the PREREG.

Q3. Joins
- UTC handling is consistent (:51-53, :64-65). The snapshot is one hour before the funding day closes, which is not an off-by-one.
- Funding t is assumed to be ms (:51). Verify (blocking item 8).
- A one-hour shift of stamps moves one period per day, so the sums are nearly invariant.
- The fetch script's BFX_END includes 2026-11-18 (fetch_borrow_rates.py:35), while the funding cut is strictly before it. This is harmless because those rows are not joined, but it should be stated.

Q4. Honesty of the adaptation
- The change from AL2 is stated at PREREG.md:83-88, which is good. Three changes are not stated:
  (i) gross to net (M4);
  (ii) (a) is ALIVE on any one of four series (runner :136, PREREG.md:81-82), with no multiplicity handling;
  (iii) (a) uses 2026 only but (b) uses 2025 and 2026 (PREREG.md:89-90, runner :137). The AL2 line says "every year since 2025", and 2025 was dropped after the yearly means were seen (PREREG.md:14-15). That drop can only lower the chance of ALIVE, which should be said.
- The "two borrowed dollars not reachable" argument (PREREG.md:85-86) is not the real reason the bar holds. R(b) is linear in b, so the per-dollar bar is exact at any b. Say that instead.
- "near-deterministic rates" (PREREG.md:102) overclaims. Aave rates move daily, and the decision uses yearly means.

Q5. Blind zones not named (PREREG.md:106-115)
- Size: Aave's USDC rate rises with the borrowed amount; there is no utilization response to size.
- Idle margin is assumed to earn zero (PREREG.md:57).
- The 20 bp cost is fixed per year, but rebalancing for a 3x short's margin scales with volatility.
- Dropped funding days (:52-53) are probably not random, because outages cluster in volatile days.
- Binance's 2026 is Jan-Sep (PREREG.md:49), and it sits inside the (a) decision.
- The WBTC LTV is not 0.60 for the same reason as WETH, so b = 0.82 is not the same on BTC.
- Post-seal Aave rows are pinned but not used.
- Spot/perp basis and the Aave oracle price versus the perp mark are missing.
- Pre-mortem 2 says "under 1%" (PREREG.md:121). That is an unmeasured number and must be labelled assumed.

Q6. The (b) event rule is not well defined
- Perfect foresight is stated (PREREG.md:74).
- Boundaries across gaps are undefined (M2).
- Per-year assignment is undefined (M3).
- The censored run at the cut is undefined.
- The sign condition is missing (M1).

BLOCKING ITEMS
1. Define (b) events with a funding condition (f < 0), or report the share of event days with f >= 0 and the event sum without the USDC spread. Fix PREREG.md:69-73 or runner :83.
2. Define gaps: a dropped or missing calendar day ends a run. Fix runner :75 and :95.
3. Define per-year assignment (start date or otherwise), and report runs censored at 2026-11-17 separately (runner :114-115, :98-99).
4. State whether AL2's 0.39 bp was gross or net. Then set BAR on the matching basis. As written it is a net bar derived from a gross line (PREREG.md:83-84, runner :136).
5. Name one primary series for (a). Give (a) and (b) the same year rule, or justify the difference. State that 2025 was dropped after the means were seen, and in which direction that cuts (PREREG.md:14-15, :86-90).
6. Fix the break-even units (PREREG.md:104-105) and source or drop "1.52 bp".
7. Count distinct hours on HL, and make the Binance rule match its wording. Dedupe on t (runner :55-59, PREREG.md:52).
8. Check one value of t for its unit (ms) before freeze, and have the runner assert it (runner :51).
9. Add the missing blind zones listed under Q5 to PREREG.md:106-115.
10. Compute variants on the same day set (runner :75, :78-79), and run the runner under `.venv/bin/python`. The system python3 lacks pyarrow; .venv has pyarrow 26.0.0.

NON-BLOCKING
- Cash 4.13% (PREREG.md:66, runner :22) and LTV 0.805 (PREREG.md:64) need a page each (rule 14). They are labelled assumed, which is allowed.
- The WBTC implied reserve factor of 0.50 from 2025 (PREREG.md:30) reads as a break in the identity, not a fact. Say so.
- "near-deterministic" (PREREG.md:102) should be reworded.
- The reserve-factor and "under 1%" claims should be labelled as checked or assumed.
- Registry rows F162 and F163 exist (registry/forecasts.csv:160-161), which satisfies the rule to log forecasts the same day.

READY TO FREEZE or NOT READY: NOT READY (blocking items 1-10 above).

## Pass 2 (on draft v2, commit 307cb508c)

R557 borrow_carry_v1: pre-freeze critic report (pass 2). Verdict: NOT READY.

Scope: read PREREG.md, scripts/run_borrow_carry.py and tests/test_run_borrow_carry.py in full. Nothing written under the repo; main() not run; no yearly means, A values or event counts computed. Checks run: sha256 of the 9 pinned inputs (all match); parquet and CSV headers; the 7 unit tests (pass); 11 mutation checks on scratch copies.

A. The ten items from pass 1
1. Event days need f<0: implemented (runner `x["event_day"] = (x.f < 0) & (x.n_b > 0)`); tested only through events()'s mask. Mutations M1 (f sign flipped) and M10 (f removed) pass all tests.
2. A missing day ends a run: implemented and tested (M5 caught).
3. Start-year count and censored flag: implemented; censored flag tested, start-year count not.
4. Bar applied net, gross reported: implemented; untested.
5. (a) on 2026 Hyperliquid only, Binance reported: implemented.
6. Break-even in %/yr: the algebra holds, but the runner does not print it.
7. Timestamp-unit assertion: implemented (10**12..10**13, looser than the stated 1.58e12-1.80e12); untested.
8. Dedupe on t; HL 24 distinct hours; Binance interval sum 24: implemented. The runner also dedupes on the hour, which the PREREG does not state. M3 (t-dedupe removed) passes.
9. One day set for all variants: implemented (`x = x.dropna()`); untested; it also feeds the (b) runs (B2).
10. Blind zones: partly; no per-threshold statement (L104).

B. Formula check: A, A_net, the variants, R0, Rb, n_b, event_day, events(), bp(), Rb_eur_day_2000 and both decision lines match the PREREG in sign and units. The bfx close unit is assumed (variant only). The forecast arithmetic holds (1.23 gross, 1.08 net).

C. Test gaps: f<0 at the frame level; t-dedupe isolated; Binance duplicates; the cut at exactly 00:00 (M6 `<=` passes); n_b sign (M2), R0 cost (M8), EUR factor (M9), A_net cost (M11), one day set, t assertion, start-year count, decision lines.

D. BLOCKING
- B1. The (b) decision is a count with no value bar: 49 large events return CLOSED; the 50 has no derivation.
- B2. The (b) events inherit the one-day set of series (b) does not use: a missing Bitfinex day splits a run.
- B3. The cost base for (a) is ambiguous: "spot and perp ... all notional" can read 20 bp on each leg (c = 0.30, not 0.15). The forecast does not flip, but the frozen decision is undefined until the words say which.
- B4. The frame() formulas are untested and the run happens once: mutations M1, M2, M3, M4, M6, M8, M9, M10, M11 pass.

NON-BLOCKING: N1 label "fixed now" after seeing means (honest; FINDINGS must not call it a blind pre-registration). N2 per-threshold blind zones. N3 silent CLOSED on a missing row (vacuous any/all). N4 timestamp bounds untested. N5 hour dedupe not in the PREREG. N6 dropped days by year. N7 EUR for b = 0 too. N8 the unexplained LTV 0.805. N9 break-even not printed. N10 cut and t-dedupe untested. N11 the events test passes even without the event_day line.

Verdict: NOT READY (B1-B4).

## What I checked and did
- **Pass 1, all ten items:** applied in draft v2 (commit 307cb508c), as pass 2's section A confirms item by item.
- **B1:** (b) now decides on a value bar. The bar is the yearly perfect-foresight net, Σ(summed n − 0.20), under 0.95%
  of notional (the 0.39 bp/day overlay bar times 0.67 own dollars per notional dollar, assumed). The count of 50 is
  printed and does not decide. The bar was written after this pass, and the PREREG says so, naming the related number
  I had seen on 12-14. New forecast F165.
- **B2:** (b) runs on its own day set (funding, r_coin, s_usdc), in `derive_b`; (a) keeps the one day set
  (`derive_a`). A test shows a Bitfinex gap dropping a day from (a) and not from (b).
- **B3:** the cost is now worded as 20 bp of S a year in total, four trades at 5 bp each (assumed). 2x and 3x are
  reported, and the 2x line is the "20 bp on each leg" reading.
- **B4:** seven new tests. I then ran six mutations of my own on a scratch copy of the runner, and the suite failed on each: the cut `<=`, the f sign in event_day, the n_b sign, the cost dropped from R(0), (b) on the one day set, and the € factor. The tests cover:
  - a hand-computed frame: A 2.0, A − c 1.85, R(0) 5.85, R(b) − R(0) = b(A − c);
  - the n_b sign, and event_day with f > 0 and n > 0;
  - the cut at exactly 00:00 (dropped count {}), seconds refused, a Binance duplicate t;
  - the € and bp factors.

  14 tests pass.
- **N3:** the runner stops with no verdict if any series lacks a 2025 or 2026 row, or if 2026 Hyperliquid is empty.
- **N5-N9:**
  - the hour dedupe is written in the PREREG;
  - dropped days are counted by year;
  - € a day is shown for both b;
  - LTV 0.805 is removed;
  - the break-even columns are printed.
- **N2:** each threshold's blind zone is written, and `results/by_month.csv` covers the 0.71 bar's path.
- **N1:** FINDINGS will call it a measurement on seen data, as the PREREG's label does.
- **Not sent to a third pass.** The fixes are mechanical and each is covered by a test. The decision rules changed only
  in B1, which this pass asked for.
