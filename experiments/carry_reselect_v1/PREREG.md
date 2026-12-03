# PREREG: carry_reselect_v1 (R541). Chosen from past data only, each year, does R275's best carry book keep its edge out of sample, and does choosing beat holding every book? (240 books without a MEXC leg)

- **Registry id:** R541
- **Family:** carry (`registry/lane_families.csv`).
- **Origin:**
  - The owner, 2026-12-03: "Essaye de corréler tes suite et essaies avc des livres à lire." The chain that answers it
    is `docs/reviews/reading_chain_20261203.md`; this is its step 1.
  - Rung i of `docs/methods/carry.md` (line 111): re-select the rule out of sample.
- **Code:** `scripts/run_carry_reselect.py`. Tests: `tests/test_carry_reselect.py` (10 OK before the freeze).
- **Critic before the freeze:** `docs/reviews/room_20261203/critic_chain_r541.md` (29 findings). The design below
  takes its rows 9-25; its rows 1-8 and 26-29 are about the chain page.
- **Run:** `python scripts/run_carry_reselect.py`. It verifies this file's sidecar and every input hash listed
  below, replays R275's spec with the engine, checks the reproduction, then reads the daily rows once.
- **Gate 0, seen data.** R275 read 2021-01..2026-09 in full. This is a test of a method (the choice of rule), not new
  evidence of the carry edge, and it moves no money by itself.

## What the lab and the field already know
- **The lab.**
  - R275 (`experiments/xfund_v1/FINDINGS.md:3,50`): 212 of 560 books clear every gate; the reality-check null's 95th
    percentile is t 4.27. Its pre-committed choice, the best passing book by 1x t (gate+hyperliquid L14d th5% K20),
    was made on the whole window, with hindsight. The A cards use that rule.
  - No carry test chose the crypto rule from past data. The one walk-forward test of a rule choice is R506, on CME
    (`docs/reviews/room_20261202/audit_carry_tests.md:172`). R531's purged walk-forward trained a filter on top of a
    fixed rule (`audit_carry_tests.md:120`).
  - Sizing today shrinks the edge to one half by rule (Thorp). `docs/SIZING_EVIDENCE.md:73-76` derives
    c = max(0, 1 − 1/t²) but needs "the deflated, out-of-sample t", never measured for this rule.
- **What I have seen of R275's per-book table** (`experiments/xfund_v1/results/strategies.csv`, published), on the 240
  kept books:
  - the mean 2x annual net is +5.26% (median +6.38%); 115 pass R275's gates;
  - the ten books with the highest 1x t are all Hyperliquid sets with K = 20, and their second-half daily mean is
    0.47 of their first-half mean on average; over all 240 books the ratio of the mean halves is 0.86;
  - the binance+gate books average +3.74% at 2x; the best by 1x t is L14d th10% K20 (t 5.73, +8.33%);
  - windows start 2021-01-22 (80 binance+gate books) and 2023-05-12..25 (160 books of the two Hyperliquid sets).
- **What I saw before the freeze (the reproduction pre-check, 2026-12-03).** I replayed R275's own spec with the
  current engine into the session scratchpad and compared only `strategies.csv`, without reading any daily row (the
  daily and trades files were deleted unread):
  - on binance+gate, binance+hyperliquid and gate+hyperliquid, every per-book statistic matches R275's to 0.000
    (annual nets at 1x and 2x, t, NW t, halves, recent mean, trades);
  - three pass flags differ (binance+hyperliquid L7d th80% K5, gate+hyperliquid L7d th20% K5 and L1d th10% K5), all
    through R275's family-wide reality check (p_rc 0.048-0.050 then, 0.051-0.053 now), whose max t includes the MEXC
    books;
  - the four sets with a MEXC leg do not reproduce (annual net off by up to 8.97 points; windows start 29 days
    later). `data/mexc_hist` was refetched after R275: none of the 1,823 file hashes in
    `docs/provenance/mexc_hist.json` match (1,659 changed, 164 missing), and MEXC's funding history now starts
    2025-05-27 for BTC. The MEXC sets are therefore left out of this test.
- **The field** (room reports in `docs/reviews/room_20261203/`, quotes checked against the PDFs):
  - López de Prado (2018), pitfall 9: in a walk-forward "a single scenario is tested", and "the initial decisions are made on
    a smaller portion of the total sample"; his remedy is many paths (CPCV). So a CSCV probability of backtest
    overfitting is reported beside the single walk-forward path. Pitfall 10: every choice adds trials.
  - Thorp (2006, p.417): "We would expect returns in the future to regress towards the mean", so "“fractional Kelly” is
    prudent to the extent the results of the Kelly calculations reflect uncertainties." The realized shrink s below
    measures that regression for this rule.
  - Hastie, Tibshirani and Friedman (ESL, 2nd ed., §7.10.2, p. 245-246). Predictors chosen on all 50 samples, then
    cross-validated, gave "the average CV error rate was 3%" against a true 50%, because "the predictors have an
    unfair advantage, as they were chosen in step (1) on the basis of all of the samples". The rule: samples "must
    be “left out” before any selection or filtering steps are applied". R275's headline book was chosen on the whole
    window; here the choice is redone inside each training window, and the test year never influences it.
  - Efron and Hastie (CASI, §20.3, p. 409): the largest of 6,033 effects "has won a contest for bigness… it has
    almost certainly been lucky… This is the essence of selection bias". With a normal prior, Tweedie's correction is
    "(almost) the James–Stein estimator" (p. 410); `lab.inference.eb_shrink` has the same normal-normal form, with a
    method-of-moments prior over correlated books. Caveat (CASI
    §7.4, p. 103): "Shrinkage estimators work against cases that are genuinely outstanding", so the empirical-Bayes
    prediction is reported, not decided.
  - The reports: `docs/reviews/room_20261203/reader_selection.md`, `reader_lopez_pitfalls.md`, `reader_thorp_rest.md`;
    I checked the quotes above on the papers' text.

## Design (frozen)
- **Universe:** the 240 books of binance+gate, binance+hyperliquid and gate+hyperliquid. The engine still computes
  all 560; the MEXC books are filtered out as the daily file is loaded, and no statistic of theirs is computed. The
  universe (the 560-book grid, then the 240 kept after the MEXC exclusion) was chosen after R275 was read: the
  walk-forward cannot remove that hindsight, and the random-pick placebo below measures only the choice inside it.
- **Data:** R275's frozen spec (`experiments/xfund_v1/spec.toml`) with three changes only: `name`, `keep_daily =
  560` (daily rows for every book) and `out` (the gitignored `cache/engine`). The same engine sources, data folders,
  costs and RC seed. Data digests today match R275's for `klines_1h` (77fffa8a9d94cae2) and `fundingRate`
  (d80aa377b9283329); `gate_hist` d7c914670871, `hyperliquid` 9c8ca0af334b, `mexc_hist` f40c28647bf7.
- **Reproduction first** (Feynman: reproduce the baseline before the variation). On the 240 kept books, the annual
  nets at 1x and 2x, the 1x t and NW t, both halves and the recent mean within 0.01, and the trade counts equal, to
  R275's frozen `strategies.csv`. Pass flags are reported, not required (see the pre-check). Otherwise the verdict
  is NO_REPRO and no daily row is read.
- **Cost:** the 2x line (14 bp per leg-side) decides; the 3x line (21 bp) is reported with the same picks. Real
  costs by venue (`docs/reviews/recost_20261130.md`): Kraken's thin legs measured at 2-3x the 7 bp line; KuCoin
  4-15x; Binance, Gate and Hyperliquid, the three venues here, are not measured at the books' sizes, and R498 found a
  Gate thin-contract pair at 141.8 bp by taker at $5k (`experiments/gatefill_fwd/FINDINGS.md:19`). So the 2x line can
  understate the cost of thin Gate legs.
- **Decision dates D:** 2023-01-01, 2024-01-01, 2025-01-01, 2026-01-01. A row's date is the end of its day's
  interval. Selection reads rows dated ≤ D; the hold period is rows dated in (D, next D], the last to 2026-10-01.
- **Eligible at D:** books with at least 180 rows dated ≤ D and a defined trailing t. In 2023 only the 80
  binance+gate books are eligible; from 2024 the Hyperliquid sets join (about 220 rows at 2024-01-01).
- **Selection statistic:** the Newey-West t (lag 20) of the book's daily 2x net over every row of its window dated
  ≤ D (expanding). Ties by label. The top books hold positions about 15-20 days and their iid t is 1.3-1.6 times their
  NW t (R275's table), so an iid ranking would favour autocorrelated books. The iid ranking is reported.
- **Held out of sample:**
  - **pick1**: the best book;
  - **top10**: the best ten at equal weight;
  - **ew**: every eligible book at equal weight (no selection).
- **Pooled series:** the four hold periods joined (2023-01-02..2026-10-01, about 1,369 days) for T1; the 2024-2026
  hold periods only (2024-01-02..2026-10-01, about 1,004 days, one universe of 240 books) for the selection trials.
  Newey-West t with lag 20; lags 10 and 40 reported.
- **Flat days:** the engine writes 0.0 for a day of a book's window with no position; a book is NaN only before its
  window starts. The run asserts this (`check_window`).

## Trials and decision (frozen)
| Trial | Rule |
|---|---|
| T1 (the pick pays) | pick1, 2023-2026: mean > 0 and NW t ≥ 2.0 (one-sided α about 0.023) |
| T2 (best book against all) | pick1 − ew, 2024-2026: NW t ≥ 2.24 adds, ≤ −2.24 hurts |
| T2b (best ten against all) | top10 − ew, 2024-2026: NW t ≥ 2.24 adds, ≤ −2.24 hurts |

- **α.** T2 and T2b are read on both sides: four one-sided tests at about 0.0125 each, so the selection family's α is
  at most 0.05. T1 is a separate family at about 0.023.
- **Two verdict words, read separately:**
  - T1: PICK_PAYS or PICK_FAILS;
  - selection: SELECTION_ADDS if a difference adds and none hurts; SELECTION_HURTS if one hurts and none adds;
    SELECTION_MIXED if both; SELECTION_NEUTRAL if neither. HURTS is read whatever T1 says.
- **Reported, not decided:**
  - s = pooled out-of-sample annual net of pick1 over its day-weighted in-sample annual net at selection (the
    realized shrink);
  - per decision date: eligible count, pick, trailing t, in-sample and out-of-sample annual nets, top10 and ew, the
    pick's out-of-sample rank among eligible books;
  - the empirical-Bayes posterior of the pick's daily mean (`lab.inference.eb_shrink`, Newey-West standard errors),
    and the day-weighted mean absolute error of three predictions of the pick's out-of-sample net: in-sample, half
    of in-sample, empirical Bayes;
  - a placebo: 500 random picks (one uniformly random eligible book at each date, seed 541), and the share of them
    whose pooled out-of-sample mean is at or above pick1's and top10's, over all years and over 2024-2026;
  - the same picks read at 3x cost; the iid-t ranking's picks and verdict; pooled t at lags 10 and 40;
  - CSCV probability of backtest overfitting (`lab.inference.cscv_pbo`, 16 blocks; it ranks by in-sample Sharpe,
    which is an iid criterion, not the NW t that decides), twice: on the days where all
    240 books have rows (from 2023-05-25: about 1,225 days, blocks of about 76 days), and on the 80 binance+gate books
    (from 2021-01-22: about 2,080 days, blocks of about 130 days). Neither has a purge or embargo (pitfall 8);
    positions cross block edges;
  - the by-year table for pick1, top10, ew and both differences, with the best year's share.
- **Trials:** 3 (gate 0).

## What a result would mean (written before the run)
- **s** is measured on seen data, inside a universe chosen with hindsight. It is an upper bound for the A cards'
  shrink, not their measured shrink.
- **PICK_PAYS:** a rule chosen from past data kept a positive edge out of sample at gate 0. **PICK_FAILS:** it did
  not; the chain's step 4 then sizes no stake on in-sample evidence alone, and waits for the December reads.
- **SELECTION_ADDS:** choosing among rules by past NW t beat holding them all; the yearly re-choice can become part
  of the book.
- **SELECTION_NEUTRAL:** the choice did not matter out of sample at this power. The cards' rule is then one draw
  among equivalent rules. A portfolio of rules is not tested here.
- **SELECTION_HURTS:** choosing by past NW t did worse than holding all books. The cards' rule choice is suspect,
  and the next test compares the cards' rule with ew on the A venues.
- **SELECTION_MIXED:** the best book and the best ten disagree in sign; read the by-year table.

## Size, power and forecast (written before any daily row exists)
- **Size of the pick** (R275's table, `strategies.csv`): the top book's 2x annual net is 8.51%, 2.33 bp a day. Its
  daily sd is about 7.35 bp (1x mean 2.67 bp, t 12.70 over 1,225 days), and its iid t is 1.47 times its NW t (lag
  10); I take 1.6 at lag 20 (assumed). The NW standard error of a 1,369-day mean is then about 0.32 bp, and T1 needs
  a mean of about 0.64 bp a day (2.3%/yr).
- **Power of T1 by the shrink s** (out-of-sample over in-sample): s = 0.5 → mean 1.17 bp, t about 3.7, power about
  0.95; s = 0.25 → 0.58 bp, t about 1.8, power about 0.43; s = 0 → α, about 0.023.
- **Power of T2.** The sd of pick1 − ew is assumed at 6.5 bp a day (the pick's 7.35 bp against an average of 240
  books, correlation about 0.5; not measured, since no daily row exists yet). Over 1,004 days with the factor 1.6, the
  standard error is about 0.33 bp, and t 2.24 needs a difference of about 0.73 bp a day (2.7%/yr). In R275's full
  window the top book's 2x net is 3.2 points above the 240-book mean (8.51 against 5.26), so if half of that gap
  survives, the power is about 0.25; if all of it survives, about 0.55. The sign is not known in advance.
- **The 2023 hold year** has only binance+gate books, whose level is lower (+3.74% mean at 2x in R275's full
  window), so T1's power there is lower; the pooled test still has about 1,369 days.
- **Forecasts** (`registry/forecasts.csv`), P = π × power + (1 − π) × α:
  - **T1 (PICK_PAYS).** Reference class: carry, 16 of 29 decided tests pass (`scripts/base_rates.py`), π = 0.55;
    power about 0.8 (the mean over s of 0.25-0.5); the base rate gives 0.55 × 0.8 + 0.45 × 0.023 = 0.45. **I write
    0.60.** The one lifting piece of evidence is R275's RECENT gate (seen): the top books' 2025-26 means were positive
    (about 1.7 bp a day at 1x).
  - **SELECTION_ADDS.** Reference class: portfolio, 0 of 8 decided pass, so the base rate gives about α = 0.025.
    **I write 0.10** (π 0.2, assumed: parameter quality such as K = 20 diversification is structural and may persist;
    power about 0.4).
  - **SELECTION_HURTS:** 0.10 (assumed).
  - **s < 0.5:** 0.50 (assumed; the seen top ten's second-half ratio is 0.47).
  - **PBO < 0.5 on the 240 books:** 0.60 (assumed).

## Pre-mortem: "it failed because…"
1. The data were rebuilt after R275 and the replay does not reproduce: NO_REPRO stops the run before any row is read.
2. Choosing by NW t picks low-variance books whose mean is below ew: that is an answer (t is the wrong criterion for
   money), and HURTS says so whatever T1 says.
3. One hold year dominates: the by-year table and the best year's share are read before the pooled line.
4. The eligible set changes in 2024 (the Hyperliquid sets join), so ew changes too. The selection trials read only
   2024-2026, one universe; 2023 is in the by-year table.
5. The empirical-Bayes prior assumes independent books, and the 240 books share coins and venues. It is reported,
   not decided (Efron's correlated z-values caveat).
6. Four hold years are four independent pieces of evidence at most, whatever the 1,369 days say; the by-year signs
   are read beside the pooled t.

## Inputs (sha256)
The engine binary is not hashed (the build is not hermetic); its sources and lock file are. The data folders are
fixed by their provenance records and by the reproduction check, which compares every kept book's statistics with
R275's frozen table.

```inputs
f9207107df093beb3b2ee4d04f45deb5eaafc086a34f3ffc3f4b51d24ad0b0de experiments/carry_reselect_v1/spec.toml
ffab653a52f37385103bd89ad11fd5d925caf905d0ff5c0aa5af1674de135874 experiments/xfund_v1/spec.toml
78201a341b9fc498b67f4893f1dd30d67d790d94ca8257a4b1a2ce8f569ab8e0 experiments/xfund_v1/symbols.csv
0ecfa28be6ec176d0eec715e2cd9a976443b0428e306a6992ff74da1bfec50dc experiments/xfund_v1/results/strategies.csv
adc2a36d6f579a475c4f0a00624591be9e132a1777758e4113913cfac908bb38 scripts/run_carry_reselect.py
002ed3cacc1af839bac7eb6ac41e4103baacf27cfc3ac452b7ba4d03200f6cb9 tests/test_carry_reselect.py
3eb47ec2ae78a6531a71f4f564ceac71987d1616097c50cdd8d2913009bd5dba scripts/run_clockflow.py
96053b6a8ba4e22469acfa4da4fb59f1d56e610e5b18460a50e40e82da8d4a6f lab/inference.py
bc323ae56d57077dcace41ea9e0af02dfc03c0d954cf7eb736979350a537ca34 lab/stats.py
3574d23d3218e86f32305e670c492091bc2d6aa65d2e8a72675be3971b66c508 lab/prereg.py
3f49b5c545fdaf0c03185d15da8b6c0adc0fec417463e5f4e93b80d8f22414d5 engine/src/spread.rs
4f4ea1ae3047da42db6c248bee0aeb192ac2eb9fb0709cbfa43a96005fb3a146 engine/src/data.rs
47e4160e525fadc15dc5ec9d53c713a0d07e92397c9ddd07f779ad1896ddb58d engine/src/events.rs
636eaef71ea28cedac413e728ba71470933b9f719a3ac40880b80a19ed65c31f engine/src/factors.rs
bbf7615e3fee7f523e5984f83cee841316f2fb77d465d2ea2afa42f3b0724c47 engine/src/stats.rs
2e523e2bd1d251096b10ee92bd9bca002a8afc1300aa8c0d3aa8281a5e107f45 engine/src/main.rs
02397aa28548fea14eaac24d311b0f658f74055eadab5cf6b3712375732d4ee6 engine/src/reserved.rs
9fc3e3a75a0275d0f3af29e1bfd901d358977e47fc9fe3413ef3318be791e11f engine/Cargo.lock
af64b8d2d3aa9b9e179615432249a058b5669c2e4c79b9fe4bc9a2a64b3c8d2c engine/Cargo.toml
55e45182aade91c169b5a58b94ea9c831a64bc7753828fd276b7c94ed26e8de6 docs/provenance/klines_1h.json
84a3aadbf5ac0439b99209714c85ab0484b775f1258701835a64029c1ec3e4de docs/provenance/fundingRate.json
e496f80737a33ccffd3be5fb2d119310d91930021f7477338e124290950563c0 docs/provenance/gate_hist.json
72a6204069af064911d82339e7e637079cba343df4e8914f83d88197396a065b docs/provenance/hyperliquid.json
```
