# PREREG: bitstamp_px_fwd (R551), the forward (gate 1) version of R550 bitstamp_px_v1, on days nobody has read

Freeze with `lab.prereg.freeze()` before any real fetch or run. After that this file is never edited; a changed idea is a
new lane. **This file is not frozen in the authoring sessions (the first draft and its revision that added look 3): no `PREREG.sha256` is created, no data are fetched, no real-data
statistic is computed. The only executions are `--selftest`, the unit tests on synthetic fixtures under `/tmp`, `--status`
(read-only) and `--print-inputs` (hashes of code only).** Unlike R549 and R550, this lane pins **code only** in its frozen
inputs block, because the data do not exist yet: each look fetches its data at read time and the fetch writes a manifest
that the runner hashes into its receipt (section "Data, fetched at read time").

- **Registry id:** R551
- **Method id:** M575
- **Owner (single writer):** the session that freezes it
- **Date registered (UTC):** 2026-12-06
- **Parent lanes:** R550 `bitstamp_px_v1` (M574, frozen: PARTIAL on seen data) and R549 `bitstamp_gap_v1` (M573, frozen:
  DATA_PASS on funding only). Both runners are hash-pinned by their own frozen lanes and are **not edited**.
- **Code:** `scripts/run_bitstamp_px_fwd.py` (runner; `--selftest`, `--status`, `--print-inputs`, `--look 1|2|3`),
  `scripts/fetch_bitstamp_px_fwd.py` (thin fetch wrapper), `tests/test_run_bitstamp_px_fwd.py`. The runner executes the exact
  bytes of `scripts/run_bitstamp_px.py` (R550's `evaluate_px`, statistics and views) and of `scripts/run_bitstamp_gap.py`
  (R549's engine) after verifying them against the inputs block below, and imports nothing from disk afterwards.
- **Trials:** 2 (the look-2 PASS cell and the look-3 PASS cell; they share one alpha, see "Alpha shared by looks 2 and 3"). Look 1
  can only stop the lane and can never pass it, so it adds no chance to pass and is counted as a stopping rule, not a trial (if the
  owner prefers to count it, the lane has 3 trials; nothing else changes). The first draft counted 1 trial because it had one
  PASS cell.
- **Mode:** forward mechanism screen on daily bars, not a trading verdict.

## What this lane earns (read first)

**The lane earns no money.** A PASS at look 2 or at look 3 earns only the right to ask the owner to verify access to the venue (can a
French resident trade Bitstamp perps, directly or through Robinhood Europe, and at which fee) and to consider a small calibration
position. **The owner places any order; this lane places none, holds no key and moves no money.** A NULL or FUTILITY_NULL closes the
idea. An INCONCLUSIVE look says the data were too thin to read; it is not a NULL.

**This is a slow lane.** The first chance to pass is 2027-06-05 (look 2, 180 days) and the last is 2027-12-07 (look 3, 365 days), a
year after the freeze. A look 1 or look 2 futility stop ends it earlier. Waiting a year is the price of a test that does not lean on
the seen days; it is not a trading result and nothing is earned in the meantime.

## Question

R549 found that the daily funding gap `G_d = H_d - B_d` between Hyperliquid and the Bitstamp-by-Robinhood perpetuals covers a
flat 6.5 bp per unit of position change under a trailing sign rule (funding only, seen data). R550 added the price legs on the
same seen window: PARTIAL, 2x net +8.64 %/yr on one-leg notional, NW t 4.58, both halves positive, top-10-day share 0.521
against a bar of 0.5 (this lane drops that bar, see "Look 2"), price legs uncorrelated with the gap (that was the question R525's finding had raised). Both lanes were
run on days the author and the owner had already looked at, with 13 coins that both venues list today (survivors). **Does the
same unchanged rule still pay at 2x cost on days that did not exist when it was frozen?** That is the only question here.

**Not measured, and stated plainly:** no fill model, no intraday path, no margin call or liquidation, no borrow, no transfer or
withdrawal cost, no capacity beyond a descriptive volume line, **no cost for rebalancing the two legs back to equal notional each
day and no drift of the two notionals** (optimistic for a position held for weeks), and the **Bitstamp funding formula and unit
remain unverified** (`docs/reviews/room_20261204/bitstamp_verify.md` section 1.4).

## What was seen, and what is unread

- **Scored days (never read by anyone, by construction):** axis days **2026-12-07 .. the look's last day**. The first scored day
  starts at 2026-12-07 00:00 UTC, after this file's date. Window start is fixed here and cannot move.
- **Seen, signal input only, never scored:** the trailing sign rule at the first scored days needs funding of the 14 days before
  the window (axis days 2026-11-23 .. 2026-12-06). These pre-window days are already public and were seen (R549/R550 scored
  through 2026-11-30; 2026-12-01 .. 2026-12-06 were looked at by the requester). **The trailing mean of the signal at the first
  scored day is therefore computed from pre-window days only, which were seen. The signal at day d uses funding up to d-1;
  the scored P&L of day d is unread.** Funding is fetched from 2026-11-22 so that the trailing window is complete from day one;
  prices are needed only from the bar opened 2026-12-05 (the price at axis day 2026-12-06 is the first price leg's start).
- A Bitstamp funding print stamped 2026-12-06 08:00 UTC sits in R549's pinned Bitstamp CSVs and belongs to axis day 2026-12-07.
  No statistic has used it; the fresh fetch re-reads it. No other value of an axis day on or after 2026-12-07 exists in any file
  the lane pins.
- **R550's result (PARTIAL; top-10 share 0.521) was seen** and is the prior for the forecast. The rule, the 13 coins and every
  constant of R550 are unchanged and were frozen before any forward day existed; the lane does not search any parameter.
- **Hindsight selection of coins:** the 13 coins are those that R549 selected because both venues list them on 2026-12-06. A coin
  that fails later is not removed (a dormant or delisted coin earns nothing and may make the data INCONCLUSIVE, see below).

## Rule (unchanged from R550; executed from R550's pinned bytes)

Same 13 coins (BTC ETH SOL XRP DOGE SUI ADA AVAX LINK ENA HYPE TAO ASTER). `G_d = H_d - B_d`; a day is observed only with 3 Bitstamp
and 24 Hyperliquid prints on distinct hours. Signal `S_d` = sign of the **trailing mean of G over days d-14..d-1** with at least
10 observed days and `|mean| * 365 >= 5 %`, else 0. Weight `1 / max(10, n_active)` (10 slots). Costs 2 bp (Bitstamp) + 4.5 bp
(Hyperliquid) per leg-side, i.e. 6.5 bp per unit of `|position change|` at 1x, with **1x, 2x and 3x reported at every look** (L-09);
entry on the first position day, liquidation on the coin's last scored day. Price at axis day d = close of the daily bar that
OPENED on d-1, on each venue; price gap `pg(d) = r_B(d) - r_H(d)` of simple returns; earned per unit of position `S_d * (G_d + pg(d))`,
equal one-leg notional on each leg rebalanced daily at no cost. **A coin-day with any of `P_B(d), P_B(d-1), P_H(d), P_H(d-1)` missing
earns nothing (funding and price), keeps its position and its cost, and is counted.** The 2 % mark-mismatch guard reports and never
drops. Statistics: annualised net = mean daily net over defined days x 365 as a fraction of ONE-LEG notional; Newey-West t with
**NW lag 20** on the calendar-day net series; halves = first ceil(n/2) defined days and the rest; **net after removing the ten best days** = the mean of the daily nets that remain
after deleting the 10 largest daily nets of the portfolio series (days, not coin-days), times 365 (undefined with 10 or fewer defined
days); top-10-day share = sum of the ten largest daily nets over the total net (undefined when the total is not positive or there are
fewer than 10 days), **reported as a description and never a condition**. The funding-only
recomputation must equal the pinned R549 engine to 1e-12 on the forward window, or the run stops with nothing written.

## Window and the three looks (exact)

| | Look 1 | Look 2 | Look 3 |
|---|---|---|---|
| Scored axis days | **90 scored axis days** | **180 scored axis days** | **365 scored axis days** |
| Window (inclusive) | 2026-12-07 .. 2027-03-06 | 2026-12-07 .. 2027-06-04 | 2026-12-07 .. 2027-12-06 |
| First read allowed | on or after **2027-03-07 00:00 UTC** | on or after **2027-06-05 00:00 UTC** | on or after **2027-12-07 00:00 UTC** |
| Output | status only, never a pass | PASS, NULL, CONTINUE or INCONCLUSIVE | PASS, NULL or INCONCLUSIVE |

The read date is the day after the window's last axis day, at every look. Look 3's last axis day is 2027-12-06 (2026-12-07 plus 364
days), so its read date is **2027-12-07**. (The revision request said "first read on or after 2027-12-06"; that is the last scored
day itself. The lane's rule for looks 1 and 2 is kept, and a read one day later cannot use a look on an incomplete window, while a read
one day early could, so the date is 2027-12-07; see "Interpretation choices", item 8.) The windows are nested: all three start on
2026-12-07, look 2 includes look 1's 90 days and look 3 includes look 2's 180 days.

**LOOK 1 (status only, unchanged).** On the 90 days, 2x cost, funding + price legs, one-leg notional:
- **FUTILITY_NULL (the lane stops, verdict NULL)** if the 2x net `<= 0`, **or** the **5th percentile** of the 2x net's moving-block
  bootstrap (30-day blocks, 2000 resamples, **seed 551**, 5th and 95th percentiles of the annualised mean) is **below -5%/yr** (strict).
- **CONTINUE** otherwise.
- **INCONCLUSIVE** when the coverage rule below fails (no return is computed). It is a used look; the lane continues to look 2.
- The look-1 report carries the 1x, 2x and 3x nets, the bootstrap interval, the coverage table and nothing else: no t, no halves,
  no top-10-day share, never a pass (the status words are FUTILITY_NULL, CONTINUE and INCONCLUSIVE only).

**LOOK 2 (decision).** On the 180 days, 2x cost, funding + price legs, one-leg notional:
- **PASS** (the lane stops) if **all** hold: 2x net `> 0`; Newey-West (**NW lag 20**) **t >= 2.0**; the 2x net of **both halves** of the
  180 days `> 0` (first 90 and last 90 days); and the **2x net after removing the 10 largest daily nets** (the ten best days of the
  180-day portfolio series, days and not coin-days; the mean of the remaining 170 days times 365) `> 0`.
- **NULL (futility, the lane stops)** if the 2x net is `<= 0` or undefined.
- **CONTINUE** if the 2x net is `> 0` and the PASS rule is not met (look 3 may run). It is not a verdict.
- **INCONCLUSIVE** when the coverage rule fails (never NULL). It is a used look; look 3 may still run.
- An undefined t, half or removal value (for example fewer than 11 defined days) fails the test it enters.
- **Reported, not required:** the old **top-10-day share** of the 2x net (descriptive only: it depends on the window length, so at
  180 days it cannot be met unless the mean is above about 10.5 %/yr, which is why it is no longer a condition); the 2x net net of the **4.13 %/yr bill on the two-leg-capital basis** (1x margin on each leg,
  capital = 2 x one-leg notional, so net / 2 minus 0.0413); the stake view at 2x leverage; the net after removing the ten best days at 1x
  and 3x; every other number R550 reports (components, correlations, mismatch guard, volume, weekday, missing-price counts,
  `keep_funding_on_missing_price`), all with no gate. The bootstrap in the summary is this lane's (seed 551, 30-day blocks), not R550's (seed 550).

**What the new concentration test says, plainly.** The 2x net after removing the ten best days is positive exactly when the total net
exceeds the sum of the ten best days, that is, when the top-10-day share is **below 1** (given a positive total). It is scale-free, so
it does not get harder with a shorter window, but it is also much weaker than the share below 0.6 it replaces: it asks only that the
edge survive losing its ten best days, not that it be spread over many days.

**LOOK 3 (decision, last look).** On the 365 days, 2x cost, funding + price legs, one-leg notional:
- **PASS** (the lane stops) under the same rule as look 2: 2x net `> 0`; NW lag-20 **t >= 2.0**; both halves of the 365 days `> 0`
  (first 183 and last 182 days); 2x net after removing the ten best days (the mean of the remaining 355 days times 365) `> 0`.
- **NULL** otherwise, including the futility case (2x net `<= 0` or undefined). There is no look after look 3.
- **INCONCLUSIVE** when the coverage rule fails (never NULL). With no look after it, the lane ends without a verdict.
- The same reported numbers as look 2.

**Alpha shared by looks 2 and 3.** The PASS rule uses a one-sided test, `t >= 2.0`, at each of the two looks. A negative t never passes.
Under the null and a normal approximation each look has a false-pass probability of 1 - Phi(2.0) = **0.0228**. The two looks are not
independent: look 3 contains look 2's days. For the mean of a stationary series the correlation between the t statistics at 180 and 365
days is about sqrt(180 / 365) = **0.70**. Then:
- the union bound gives P(false pass at look 2 or look 3) <= 0.0228 + 0.0228 = **0.0455**, below 0.05, whatever the correlation;
- with correlation 0.70, the probability that both exceed 2.0 is **0.0074** (bivariate normal, numerical integration), so the
  probability of at least one is 0.0455 - 0.0074 = **0.038**; independent looks would give 0.045. The correlation lowers the rate by
  less than 0.01, and the family-wise false-pass rate is "about 0.04, bounded by about 0.05";
- **not overclaimed:** these are nominal normal-theory rates. The lag-20 Newey-West t is liberal for persistent positions (R549's
  lag-10 t of 7.26 fell to 4.26 at lag 60), so the true rate on this kind of series can be higher than 0.038. The "0.05" is a nominal
  bound, not a guarantee. The two extra PASS conditions (both halves positive, best-ten-days removal) and look 1's futility stop can
  only lower the false-pass rate, and none of that reduction is credited here. No alpha-spending function is used: the boundary is flat.

**Gating (enforced by the runner).**
- The runner **refuses to run before the look's read date**, comparing against a UTC clock that only the unit tests inject (there is
  no clock, `--data` or `--out` flag). The check precedes every file read.
- It **refuses a second run of the same look**: `experiments/bitstamp_px_fwd/results_look1/`, `results_look2/` or `results_look3/`
  exists once the look ran, whatever its status (including INCONCLUSIVE, FUTILITY_NULL and NULL). A fetch that failed before the
  runner started computing (a fetcher exit code, a manifest with failures, a PREREG or pin mismatch) leaves no results directory and
  does not use the look.
- **Look order is 1, 2, 3.** Look 2 runs only after look 1 ran and did not stop the lane (`FUTILITY_NULL` stops it). **Look 3 runs
  only after look 2 ran and its status was CONTINUE or INCONCLUSIVE:** a look-2 NULL (futility) stops the lane, and a look-2 **PASS stops the
  lane** (look 3 does not run and nothing is re-tested). A look may be run late, but the earlier looks must have run first. An INCONCLUSIVE look
  1 or look 2 does not stop the lane.
- Verification before and after the measurement; results are written to a temporary directory and renamed into place only after
  the second verification passed (L-01, L-02, see below).

## Data coverage: INCONCLUSIVE, not NULL (exact)

Each look verifies that every fetched file **covers the window**. There are 52 data files (13 coins x {Bitstamp price,
Hyperliquid price, Bitstamp funding, Hyperliquid funding}). A file **misses an axis day** when it has no bar that closes on that
day (price) or no observed day (funding: exactly 3 Bitstamp or 24 Hyperliquid prints on distinct hours). A file fails when
`missing * 100 > 3 * n_days` (**3%** of the window's axis days, integer arithmetic: at most 2 of 90, at most 5 of 180 and at most 10 of
365 axis days may be missing; 3 of 90, 6 of 180 and 11 of 365 fail). A file that is absent (the fetcher listed it as without data) misses every day. If
any file fails, or if the portfolio has fewer scored days than the look requires, the look is **INCONCLUSIVE**: the summary lists
the failing files and the pooled missing coin-days, and **no return, net or statistic is computed**. The pooled count of
coin-days with a missing price leg or an unobserved gap is reported, not tested.

**State plainly:** R550's FINDINGS report Bitstamp ENA with 4 daily bars in the scored window (and zero funding prints), missing days
for ADA, AVAX, LINK (20 to 28 each) and others, and 549 missing-price coin-days in the overlap (306 with a position). ENA, and
probably ADA, AVAX and LINK, would have failed the per-file 3% test on the seen window. With the same 13 coins, the rule is
likely to make a look INCONCLUSIVE if those listings stay dormant or gappy. The rule is the requester's and is not relaxed here; the
cost is that the lane may end without a verdict, which is an honest outcome (an INCONCLUSIVE look 3 ends the lane with no verdict).
The 365-day window allows 10 missing days per file (about the same 3 %), which does not rescue a listing that prints 4 bars.
No coin is replaced or dropped in this lane.

## Data, fetched at read time (exact)

Nothing is fetched now. At a look's read date the owner runs, in this order (the wrapper refuses before the date, refuses unless
this PREREG is frozen and the three pinned fetchers match their pins, and refuses when `look<N>` or `look<N>.partial` exists):

```
.venv/bin/python scripts/run_bitstamp_px_fwd.py --status
.venv/bin/python scripts/fetch_bitstamp_px_fwd.py --look 1 --start 2026-12-07 --end 2027-03-06 --out data/bitstamp_px_fwd/look1
.venv/bin/python scripts/run_bitstamp_px_fwd.py --look 1
# look 2, on or after 2027-06-05, only if look 1 did not stop the lane:
.venv/bin/python scripts/fetch_bitstamp_px_fwd.py --look 2 --start 2026-12-07 --end 2027-06-04 --out data/bitstamp_px_fwd/look2
.venv/bin/python scripts/run_bitstamp_px_fwd.py --look 2
# look 3, on or after 2027-12-07, only if look 2 ran and was CONTINUE or INCONCLUSIVE (a look-2 PASS or NULL ends the lane):
.venv/bin/python scripts/fetch_bitstamp_px_fwd.py --look 3 --start 2026-12-07 --end 2027-12-06 --out data/bitstamp_px_fwd/look3
.venv/bin/python scripts/run_bitstamp_px_fwd.py --look 3
```

Each look is a fresh fetch of its whole window into its own directory: look 3 does not reuse look 2's files. A look-3 fetch made
when the lane is already over is harmless: the runner refuses look 3 after a look-2 PASS or NULL, and an unused fetch uses no look.
Request cost: about 200 to 300 paced requests at looks 1 and 2, and up to about 450 at look 3 (Hyperliquid funding is 500 rows per
request, Bitstamp funding 100 prints per request, 3 a day, so about 12 pages for each of 13 contracts against the budget of 600).

The wrapper executes the exact bytes of the three pinned fetchers (no edit to any of them) into a **new** directory
`data/bitstamp_px_fwd/look<N>/` (staged in `look<N>.partial`, renamed only when all three exited 0 and the manifest is written):
- `px/`: `scripts/fetch_bitstamp_hl_prices.py --start <first axis day - 2 d> --end <last axis day 00:00 UTC>`: Bitstamp
  `ohlc` and Hyperliquid `candleSnapshot`, daily bars opened in `[2026-12-05, last axis day)`, still-forming bars dropped.
- `hl_funding/`: `scripts/fetch_hl_funding_bitstamp.py --start 2026-11-22T00:00:00Z --end <last axis day 01:00 UTC>`.
- `bs_perps/`: Bitstamp funding through `scripts/record_bitstamp_perps.py --out <new dir> --only <13 contracts> --max-requests 600`.
  The recorder merges into a directory and never shrinks it, so the wrapper first **copies** the 13 pinned CSVs of
  `data/bitstamp_perps/funding` into the new directory and the recorder pages back from now until it reaches them. **Nothing is
  written into `data/bitstamp_perps`, `data/bitstamp_gap/hl_funding` or `data/bitstamp_px`** (all pinned by frozen lanes). The
  command is the wrapper's; the recorder cannot be pointed at the pinned directory by this lane.
- `fwd_manifest.json`, written last: look, window, fetch time (UTC), the arguments used, the sha256 of the seed copies and of the fetcher
  bytes, and sha256 + size of every file under the directory. **The runner pins the data through this manifest**: before and after
  the measurement it re-reads every file, checks every sha256 and size against the manifest, requires the file set to equal the
  manifest's (no unlisted file, no symlink, no path leaving the repository), checks that each per-source manifest records no
  failure, covers the request window and lists every CSV with its own sha256, requires the manifest's window and look to be this
  look's and its fetch time to be on or after the read date, and writes the manifest's sha256 into `receipt.json`.

Data after the window's last axis day (the Bitstamp recorder fetches up to now) may sit in a file and are never read; a fixture
with poisoned values after the window proves the result is unchanged.

## Frozen inputs (code pinned now; data pinned at read time through `fwd_manifest.json`)

The runner hashes every line below against the exact bytes it then executes (including R550's runner, R549's engine and
`lab/stats.py`), refuses a symlink or a path leaving the repository, requires the block to list **exactly** these nine files, and
repeats the whole verification after the measurement. The real run has no `--data`, `--out` or clock option. The six files that the frozen R550 PREREG
also pins (R549's engine and fetcher, R550's runner and price fetcher, `lab/stats.py`, `lab/prereg.py`) are byte-identical to its pins;
`record_bitstamp_perps.py` and the two new scripts are new pins (the three scripts are untracked in git: commit them before the freeze). After any later edit of a pinned file, print the lines again with
`--print-inputs` and replace them here **before** the freeze; after the freeze the file is never edited.

```inputs
5b47345d6d9311a0bfef60de7015b03bfc5aaf872aee5a422861c30c39cae9b6  scripts/fetch_hl_funding_bitstamp.py
2786d05e28a8e7e24f77222a6ece3b245db3d9f2335f42bde7a827a17d2ba6bb  scripts/fetch_bitstamp_hl_prices.py
a54feb8057d8c56a14f83b85a83def272ab1943f7e3eb9ad516929df95f3b85d  scripts/record_bitstamp_perps.py
5f430da723b1caa666be9d52576935fc7634651e5581d5d1cfd486a0591bfd24  scripts/fetch_bitstamp_px_fwd.py
2139cd6504941c34162ca34ff1d3c698c5eb84385b9adc65aa430ed480309416  scripts/run_bitstamp_gap.py
e9a7be83b6b7897fa9d32b9d17a78334790acbf17b8cc3f591e22df51a31686f  scripts/run_bitstamp_px.py
8491b0e2e92e37d31455bf9d10dc2b4d9413fca9f0a61fd1b5f52668a888ec5e  scripts/run_bitstamp_px_fwd.py
bc323ae56d57077dcace41ea9e0af02dfc03c0d954cf7eb736979350a537ca34  lab/stats.py
3574d23d3218e86f32305e670c492091bc2d6aa65d2e8a72675be3971b66c508  lab/prereg.py
```

## Freeze procedure (owner)

1. `.venv/bin/python -B scripts/run_bitstamp_px_fwd.py --selftest` and `.venv/bin/python -m unittest tests.test_run_bitstamp_px_fwd`.
2. `.venv/bin/python scripts/run_bitstamp_px_fwd.py --print-inputs`; every line must equal the block above (a `# MISSING` line, or a
   different hash for an R549/R550 file, means the lane is invalid).
3. `lab.prereg.freeze()` this file, register round R551 (2 trials, method M575) and the forecast below, **before 2026-12-07**.
4. Use `--status` at any time (it opens no data file and computes no return). Run the fetch and the look only on or after the read date.
   Print the `--print-inputs` lines twice and diff them; the second print must be byte-identical to the first.

## Outputs (exact)

`experiments/bitstamp_px_fwd/results_look<N>/` (written only by the real run, to `results_look<N>.tmp.*` renamed into place after
the second verification passed; the run refuses when it already exists):
- `summary.json`: ids, look, window, coverage table, and either the status-only futility block (look 1), the decision block with
  `primary` and R550's report (looks 2 and 3), or the INCONCLUSIVE reason. The decision block carries the 1x, 2x and 3x nets, the NW t,
  both halves, the net after removing the ten best days at each cost level, the descriptive top-10-day share and the prior look's status.
- `receipt.json`: look, status, run time (UTC), `prereg_sha256`, **`fwd_manifest_sha256`**, the fetch time, the code pins, the sha256
  of every data file and of every output file.
- Looks 2 and 3 only (when not INCONCLUSIVE): `portfolio_daily.csv`, `coin_days.csv` (R550's columns), scored days 2026-12-07 .. 2027-06-04
  (look 2) or 2026-12-07 .. 2027-12-06 (look 3).

## Forecast (outside view, written before the freeze)

**P(PASS by look 3) = 0.20** (P(PASS at look 2) = 0.11). No forward day existed when this was written. Registry forecast: owner's to append.
This replaces the first draft's 0.02, which priced a t bar of 2.5 and a top-10-day share bar of 0.6 at 180 days. The rise comes from the
loosened bars and the second look, not from new evidence about the effect.

- **Seen evidence:** R549 DATA_PASS (funding only) and R550 PARTIAL (2x +8.64 %/yr, NW t 4.58 over 361 days, top-10-day share 0.521
  against 0.5) on days both seen and selected. Decay is the default: R525 measured about -30 %/yr and R541's realised shrink was
  0.37 to 0.56.
- **Prior that the effect is real, pi = 0.35.** The funding gap here is a floor-versus-no-floor artefact (R533) and the price legs
  were uncorrelated with it on seen data; neither is a measurement on unread days. After shrink the effect is taken at **half**:
  8.64 / 2 = **4.32 %/yr**.
- **Standard errors, from the numbers quoted in `experiments/bitstamp_px_v1/FINDINGS.md` only** (2x +8.64 %/yr, NW t 4.58 over 361 days;
  no other result of R550 was read): SE = 8.64 / 4.58 = **1.89 %/yr** at 361 days. Then SE at 180 days = 1.89 x sqrt(361/180) = **2.68**
  and SE at 365 days = 1.89 x sqrt(361/365) = **1.88**.
- **Power of the t test alone at half effect (4.32 %/yr), one-sided t >= 2.0:**
  - at 180 days the mean must reach 2.0 x 2.68 = 5.35 %/yr: power = 1 - Phi((5.35 - 4.32) / 2.68) = 1 - Phi(0.385) = **0.35**;
  - at 365 days the mean must reach 2.0 x 1.88 = 3.76 %/yr: power = 1 - Phi((3.76 - 4.32) / 1.88) = 1 - Phi(-0.298) = **0.62**.
- **Power of either look (the lane passes if look 2 or look 3 passes):** the two t statistics are correlated, corr = sqrt(180/365) = 0.70,
  with means 4.32 / 2.68 = 1.61 and 4.32 / 1.88 = 2.30. P(t_180 >= 2.0 or t_365 >= 2.0) = **0.65** (bivariate normal, numerical
  integration). Treating the looks as independent would give 1 - (1 - 0.35)(1 - 0.62) = 0.75, which overstates; it is not used. (Look 3 is
  only run if look 2 did not pass, but "pass at 2 or at 3" is the same event.)
- **Cost of the new concentration condition, an assumption: a further factor 0.8.** The condition (the 2x net after removing the ten best
  days must stay above 0) is taken to remove one in five of the paths that already pass on t, at both looks. Combined power =
  0.65 x 0.8 = **0.52** (0.35 x 0.8 = 0.28 at look 2 alone, 0.62 x 0.8 = 0.49 at look 3 alone). The both-halves-positive condition is
  not priced separately here (the first draft used 0.9 for it; see the sensitivities).
- **Size under no persistent effect: 0.03 for the two looks together,** the requester's value. The nominal normal-theory rate of the
  t test alone is 0.038 (section "Alpha shared by looks 2 and 3"); 0.03 assumes that the halves and removal conditions take off a fifth
  of those false passes, and it ignores that the lag-20 NW t is liberal under persistence. At look 2 alone the nominal size is 0.0228.
- **P(PASS by look 3) = pi x power_combined + (1 - pi) x size = 0.35 x 0.52 + 0.65 x 0.03 = 0.182 + 0.0195 = 0.20.**
  **P(PASS at look 2) = 0.35 x 0.28 + 0.65 x 0.0228 = 0.113, rounded to 0.11** (my derivation from the same inputs).
- **Sensitivity (the 0.8 is the least secure number):** with the best-ten-days factor at 0.5 instead of 0.8, P(PASS by look 3) =
  0.35 x 0.65 x 0.5 + 0.0195 = 0.13; with the first draft's 0.9 for both halves positive on top of 0.8, 0.18; with the nominal size 0.038
  in place of 0.03, 0.21.
- **Why the 0.8 may be generous, from the quoted numbers.** R550's shares and nets imply a top-10-day sum that does not depend on the cost
  level (0.44 x 10.24, 0.521 x 8.64 and 0.63 x 7.04 are 4.51, 4.50 and 4.44, in %/yr x share), about 4.45 % of one-leg notional over
  361 days: the ten best days carry about 4.45 points of return. Removal needs the whole-window total to exceed that sum. At 365 days that
  is a mean above about 4.45 %/yr, which is just above the half effect of 4.32 (about even odds on this condition, given the effect). At 180 days
  the ten best days carry perhaps 70 to 100 % of 4.45 (a judgement), so the mean must exceed about 6.3 to 9.0 %/yr, above the t bar of 5.35 and
  more than the half effect, so at look 2 the removal condition binds harder than t. A factor nearer 0.5 is plausible; 0.8 follows
  the request.
- **What a PASS would mean, on these inputs:** P(effect real | PASS by look 3) = 0.182 / (0.182 + 0.0195) = 0.90. That figure inherits
  every judgement above (pi, the 0.8 and the size of 0.03) and is lower if the false-pass rate under persistence is higher than 0.03.
- **Look 1 and coverage reduce it a little more, not priced in:** at half effect the chance that the 90-day 2x net is <= 0 is about
  0.13 (SE at 90 days 3.8 %/yr), more with the bootstrap bar; and the per-file 3% coverage rule may make a look INCONCLUSIVE
  (section above). P(INCONCLUSIVE at some look) is not estimated here; R550's seen window would have failed it. An INCONCLUSIVE look 3
  ends the lane with no verdict.
- **Slow lane, and what it earns.** The answer arrives between 2027-06-05 and 2027-12-07, a year at most. P(PASS by look 3) is above 10
  percent, so no cheap-null argument is needed, but the cost is about 200 to 450 paced requests per look and no capital. A PASS earns the
  owner's decision on access and calibration, nothing else; a NULL (or a futility stop at day 90 or 180) closes the idea cleanly.

## Pre-mortem: "it failed because..."

1. **The Bitstamp funding formula is unverified.** If the published prints are not what is paid (unit, interest term, clamp), the
   screen measures a number that no account earns.
2. **Access and fee route.** A French resident may trade Bitstamp perps only through Robinhood Europe at 2 bp + 0 to 2 bp, not the
   -0.5 / +1.5 bp the cost scale brackets; a PASS would still not authorise anything until the owner checks access.
3. **Decay.** The seen effect was selected on seen days (R525 -30 %/yr, R541 shrink 0.37-0.56): half or less is the base case, and at
   half the effect reaches t >= 2.0 in 180 days about one time in three and in 365 days about three in five, before the removal of the
   ten best days and the two-halves condition.
4. **Forming candles and thin-market staleness.** Last-trade closes on a thin Bitstamp book are stale or noisy, ENA and others print
   few bars, so files fail the 3% coverage and the look is INCONCLUSIVE; the guard may flag many coin-days.
5. **Hindsight selection of coins.** The 13 coins are today's survivors; the rule is not searched, but the universe was chosen after
   seeing which pairs exist, and equal-notional daily rebalancing is free here and not in life.
6. **A weaker bar passes easier, and that includes luck.** Two chances at t >= 2.0 and a concentration test that only asks the edge to
   survive losing its ten best days give a false-pass rate near 0.04 (nominal) and higher if the lag-20 t is liberal on persistent
   positions. A PASS here is a reason to verify access and calibrate small, not a finding.

## Reported, not decided

Everything R550 reports and this lane does not gate: components (gross funding, gross price leg, cost drag at 1x, 2x, 3x), funding-only
nets, price-to-funding ratio, correlations of the price gap with the funding gap, the mismatch guard and its "without" variant, Bitstamp
daily notional (median, 10th percentile, share below 50k USD), weekday split, the missing-price counts and `keep_funding_on_missing_price`,
per-coin rows, the three capital bases each minus the 4.13 % bill, and the top-10-day share (descriptive since the revision). These appear at looks 2 and 3 only.

## Multiplicity

2 trials (the look-2 and look-3 PASS cells, one lane, one shared alpha: one-sided t >= 2.0 at each, family-wise false-pass rate about
0.04 and bounded by about 0.05 on nominal normal theory, see "Alpha shared by looks 2 and 3"); no parameter search; every threshold, the 13
coins, the windows, the looks and the coverage rule are fixed here before any forward day exists. Program trials so far: 9,785,840 after R550 (raw sum of
`registry/rounds.csv`, bookkeeping, not an effective independent-test count); R551 would make it 9,785,842. The registry row, the method
row M575 and the forecast row are the owner's to append; the authoring sessions do not write them.

## Stop rules

- The authoring sessions (the first draft and the revision that added look 3) create or edit exactly four files: this PREREG,
  `scripts/run_bitstamp_px_fwd.py`, `scripts/fetch_bitstamp_px_fwd.py` and `tests/test_run_bitstamp_px_fwd.py`. They create no `PREREG.sha256` and no
  FINDINGS, do not freeze, touch no registry, methods or forecast file and no other existing file, write nothing under `data/`, run no
  fetch and compute no real-data statistic.
- FUTILITY_NULL at look 1 ends the lane; so does a NULL or a PASS at look 2 (look 3 does not run). After a look ran, no new coin, window, threshold, cost, slot count, guard or exclusion may be
  added; a changed idea is a new lane id. A failed second verification, a changed PREREG, a changed pinned file or fetched file, a funding-only
  recomputation that differs from the pinned engine, or a data error stops the run with nothing written; the fix is a new fetch directory
  (move the failed one aside by hand; nothing is deleted), never an edit of a hashed file.
- No real orders, no money movement, no credentials, no deleted data.

## Selftest and tests

`.venv/bin/python -B scripts/run_bitstamp_px_fwd.py --selftest` builds synthetic fixtures under `/tmp` only, removes them, and checks that
`data/bitstamp_px_fwd`, `data/bitstamp_px`, `data/bitstamp_perps`, `data/bitstamp_gap` and all three results directories are unchanged. Every decision
constant has a boundary fixture (audit L-08): the read dates to the second for all three looks (23:59:59 refused, 00:00:00 allowed, naive and non-UTC
clocks; look 3 at 2027-12-06 23:59:59 refused and 2027-12-07 00:00:00 allowed), the 90, 180 and 365 day counts and the window ends, the 3% coverage at
2 / 3 of 90, 5 / 6 of 180 and 10 / 11 of 365 for each of the four file kinds and at both window edges, an absent file, fewer scored days than the look
needs (364 at look 3), the futility rule at 2x net 0 and 1e-12, at a 5th percentile of -0.05 and -0.0500001 and with 1x > 0 > 2x and 1x > 2x > 0 > 3x
fixtures (the 2x column decides), a fixture with a positive mean and a bootstrap 5th percentile below -5%/yr, the PASS rule at **t 1.99 / 1.9999999 /
2.0 / 2.0000001**, the net after removing the ten best days at exactly **10 days (undefined), 11 days (one day left)**, at 0, 1e-12 and -1e-12, with
non-finite days, removing the largest and not the smallest days, and positive exactly when the total beats the ten best days; a 180-day fixture with
ten +2 % price-gap days (top-10-day share about 0.56) and one with ten +4 % days (share about 0.71, above the old bar of 0.6, still PASS), a fixture
where only the removal fails (a spiked series on a negative drift: t above 2, both halves positive, share above 1: CONTINUE at look 2, NULL at look 3),
a fixture where only the second half fails (CONTINUE), a weak positive fixture (t below 2, CONTINUE at look 2, NULL at look 3), decision blocks whose
1x, 2x and 3x columns disagree so that only the 2x column can decide (net, t, halves and the removal), the outcome words by look (CONTINUE only at look
2 and only with 2x net > 0), zero and tiny nets, each half, undefined values, every cost column in turn, the bootstrap against an independent loop at
90, 100, 180 and 365 days, the 4.13 % bill and the two-leg-capital net / 2, hand-computed 1x, 2x and 3x nets at looks 1, 2 and 3, the look chain
(no look 1; look 1 futility; no look 2; look 2 NULL, PASS, CONTINUE and INCONCLUSIVE before look 3; look 3 one second early), a second run refused
before any file is read, a results directory appearing during the run, `--status` at the day boundaries of all three looks with an audit hook proving
it opens no data file, and the absence of `--data`, `--out`, `--now`. The L-01 / L-02 pipeline: every pinned code file edited before the run, every
kind of data file edited (a flipped byte of equal length, a wrong size, a wrong per-source manifest hash re-sealed into `fwd_manifest.json`, an
unlisted or unexpected file, a missing one, a symlink, a symlinked parent directory), a PREREG edited, unfrozen, symlinked or with a wrong pin set, a fetch
manifest of another look, window or fetch time, per-source manifests with failures or windows one second short, edits between the measurement and
the second check (data, manifest, code, PREREG, PREREG re-frozen: nothing written, no temporary directory left), and engines taken from patched
pinned bytes. `tests/test_run_bitstamp_px_fwd.py` repeats the rule checks, recomputes the shared-alpha arithmetic (rho 0.70, 0.0228 per look,
0.0455 union bound, 0.0074 overlap, 0.038 at least one), drives the fetch wrapper with stub fetchers end to end into the runner (arguments, staging,
refusals, failures, seeds untouched, look 3 included), checks this PREREG against the code (pins, constants, the forecast arithmetic), and runs
**mutation tests**: edited in-memory copies of the runner (flipped inequalities, shifted dates and day counts, wrong columns, removed verifications,
the removal test dropped or weakened, a look-3 gate removed or reading the wrong look) and of the fetch wrapper, each of which must fail the runner's
own `--selftest` (or the wrapper probe).

## Interpretation choices (resolved here, not by the data)

1. "90 scored axis days" is the calendar window 2026-12-07 .. 2027-03-06; a look is INCONCLUSIVE if the portfolio has fewer defined days.
2. "Every fetched file covers the window with no more than 3% missing coin-days" is read **per file** (52 files), the strictest reading;
   the pooled coin-day count is reported only.
3. "90-day block-bootstrap 5th percentile" is the 5th percentile of R550's bootstrap design (30-day moving blocks, 2000 resamples) applied to the
   90 days, with a new seed 551 (R550 used seed 550).
4. FUTILITY compares the 2x net to 0 with `<=` and the bootstrap 5th percentile to -0.05 with `<` (a value exactly at the bar continues).
5. INCONCLUSIVE uses the look, to prevent re-fetching until the data look better; it does not stop the lane. A fetcher failure or an unclean
   manifest is a data error and uses no look.
6. The Bitstamp fetch re-reads the pinned history (seed copy) and pages forward; the pre-window values come from the seed and are seen.
7. The look-1 report is status only; it omits t, halves, the removal and the share on purpose.
8. **The look-3 read date is 2027-12-07, not 2027-12-06.** The revision request gave 2027-12-06 with 365 scored days. 365 days from
   2026-12-07 end on 2027-12-06, and the lane's rule is that a look is read on the day after its last axis day (looks 1 and 2: 2027-03-07 and
   2027-06-05). Reading on 2027-12-06 could run with 364 completed days and, as every look is a single run, waste it as INCONCLUSIVE;
   reading a day later costs a day. If 2027-12-06 is wanted, it is one constant in the runner and the wrapper, the unit test that ties each read date
   to its last axis day, and this file, before the freeze.
9. **CONTINUE at look 2 is a status word, not a verdict.** The request keeps futility (2x net <= 0, NULL) at looks 2 and 3 and makes look 3
   follow look 2 unless it was a futility NULL or a PASS. So a look-2 non-pass with a positive 2x net must be neither PASS nor NULL; it is CONTINUE
   (as at look 1). At look 3 every non-pass is NULL. An undefined 2x net at either look is futility.
10. **Net after removing the ten best days** is the mean of the remaining defined days times 365, with the ten largest finite daily nets of the
    2x portfolio series removed (ties removed in sorted order; it does not matter which of equal days goes). Its sign equals the sign of
    (total - ten best days), so the mean-versus-sum convention cannot change a decision. It is undefined, and fails, with 10 or fewer defined
    days. It is the series that R550's `evaluate_px` returns, not the coin-days.
11. **Trials are 2** (item in the header), because there are now two cells that can pass; the first draft's 1 was for one cell.
12. The old top-10-day share stays in the report (same function R549 and R550 use) so that the seen windows and the forward window can be
    compared; it carries no gate.

