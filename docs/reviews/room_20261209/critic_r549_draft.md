# Critic of the R549 draft 1 (pendle_pt_v1), 2026-12-09

A Haiku critic read `experiments/pendle_pt_v1/DRAFT.md` (draft 1), `power_sim.py`, the dossier, GATES.md and the
census files. It read no Pendle series, price or rate, and wrote no file under the repo; its report came back as a
message. It is copied below with what I verified, item by item. Draft 2 answers each item in its closing table.

## What I verified
- **Item 1 (exit). Right, and the fix differs.** Pendle's `PendleYieldToken.sol` (main, read 2026-12-09) pays
  `assetToSy(index, amountPY)` with `index = max(SY.exchangeRate(), _pyIndexStored)` (lines 331, 358 and 406).
  - The index never falls, so draft 1's 1/exchangeRate hid any fall in the SY's rate.
  - The critic's recollection of a "PY index stored at the first post-expiry touch" is half right. `firstPYIndex`
    fixes only the treasury's share (lines 359-361). The holder redeems at the current index.
- **Items 2-4 (identity). Right.** Draft 2 replaces the approximate identity with an exact decomposition on the
  book's own markets.
  - The 90-day hazard argument of item 2 does not apply to h defined on the exit, which does not depend on the
    holding window.
  - But the population mismatch of item 3 does apply, and so do the missing fee and the compounding of item 4.
- **Item 5 (power). Right, and worse than stated.** On the decision as written, the cluster bootstrap passes 41%
  at a true yield exactly on the bar: a sample without a failure looks tight.
  - Draft 2 uses a null simulated from a failure model fitted on the book. At the bar, PROMISING is then 0.01-0.06.
- **Item 18. Wrong on the counts.** The dossier's "sUSDe 5, sUSDS 3, USDe 2, USDS 1" reproduces from
  `scripts/pendle_census_summary.py`'s "stable flagged assets (case-folded)" line: susde 5, susds 3, usde 2, usds 1.
  The critic counted the census names differently.
- **Item 10.** "What????" and "PTEST" are in the non-stable class, so they are outside the universe anyway. A name
  rule for "test" is added all the same.
- **Item 11 (pre-reads). Right.** They are disclosed in draft 2. The xUSD market's history was read for the dossier
  before this design.

## The report (verbatim)

CRITIC REPORT, R549 draft (pendle_pt_v1). Read: DRAFT.md, power_sim.py, docs/methods/pendle_pt.md, GATES.md, rounds.csv R547 row, census/lists files. No Pendle series, price or rate read. Power sim run with bar 0 (draft's "5th pct > 0") and 1.52 in scratchpad (no files written under /home/user/T).

BLOCKING

1. Exit formula contradicts the dossier. DRAFT line 17: "at maturity the PT pays the SY's yield token at the SY's own exchange rate". Line 153: "Redeemed, it pays 1 / exchangeRate_T yield tokens." The dossier (docs/methods/pendle_pt.md:9-10) quotes Pendle: PT "is redeemable 1:1 for the accounting asset, NOT the underlying asset". Those cannot both hold. Also unverified: the redeemed amount may use a PY index stored at the first post-expiry touch and kept non-decreasing (my recollection of YieldContracts; check the source), not exchangeRate at the maturity block. Fix: read the redemption path in the PT/YT contracts; define V_T as the amount a holder actually receives (simulate redeemPyToSy at the first post-expiry block), and use exchangeRate_T only as a check.

2. h·L/τ̄ annualisation mixes two holding periods. DRAFT line 75: h is measured "each held from 90 days before expiry", so the window is τ_m = 0.247 yr. The book's τ̄ is 0.37 (DRAFT line 23, assumed). Per-year loss is (h/τ_m)·L, not h·L/τ̄. Arithmetic: break-even h at τ=0.37 is (12−5.55)%×0.37/0.75 = 3.2% (the draft's "about 3%" is right). At τ=0.247 it is 2.1%. At h=3%, L=0.75: the draft's identity gives 6.1%/yr, so Y≈5.9% (pass); the hazard-consistent form gives 9.1%/yr, so Y≈2.9% (CLOSED). The identity can turn a CLOSED result into PROMISING. Fix: write h as failures per position-year on the book's own holding profile, and show the algebra.

3. Population mismatch. DRAFT line 75-77: h, L from "every matured stablecoin market" (8% for unknown), while ī is the mean of the filter's positions (TVL ≥ $2.5m, implied ≥ 8%, DRAFT line 67). The filter selects high-implied, possibly higher-hazard markets. The decision (line 87) compares the two populations. Fix: measure h and L on filter-satisfying markets (listed) and on the bound (flagged); report both; state the transfer assumption if they differ.

4. Identity omits the fee and mixes compounding. Y ≈ ī − h·L/τ̄ (DRAFT line 48) has no entry-fee term (0.2% at line 69: about 0.54 pp/yr at τ=0.37). It also mixes annual compounding of ī with the simple bp/day convention: (1.12)^0.37−1 = 4.28%, i.e. 11.6%/yr, not 12%. Together about 1 pp, against a 5.55% bar. Fix: write Y = ī_eff − fee/τ − hL/τ in one convention, and check it on the no-failure positions.

5. The power sim does not test the decision. DRAFT lines 31-33 describe the gate as "cluster-bootstrap 5th percentile > 0 and leave-top-issuer-out ≥ 1.52". DRAFT lines 84-88 (decision) have no bootstrap lower bound on Y_book and add the h·L upper bound. power_sim.py decide() returns only "y >= 1.52 and lo > LO_BAR and loo >= 1.52", with no h·L term. The P(PASS) table and "power near 0.5" therefore describe a different gate. Also the sim's false-pass rate is large: the below-bar truth (1.16 bp/day) passes 0.39 at bar 0 and 0.25 at bar 1.52. Fix: re-run with the decision as written, h and L drawn from the population, and true Y ∈ {0, 1.0, 1.5, 2.0, 3.0} bp/day; report P(PROMISING) at each.

6. Forecast arithmetic uses the wrong null branch. DRAFT line 99: "P(PROMISING) is about 0.30 × 0.5 + 0.70 × 0.05 ≈ 0.19". The 0.05 is the "failures eat the excess" scenario (median Y −3.04 bp/day), not the below-bar null. With the sim's own below-bar figure, the mix is 0.30×0.5 + 0.70×0.39 ≈ 0.42. The prior 0.30 (line 98) has no derivation. CLAUDE.md requires scripts/base_rates.py (the family's 16/29 and vaults 0/2 are stated but not cited). Fix: run base_rates.py, cite its output, state α, and write P into registry/forecasts.csv with the corrected branches.

7. Missing-price reading is not chosen. DRAFT lines 63-64 value missing yield-token prices "at 0 in the bound" and "at its accounting value in a second reading. Both are reported". The decision (lines 84-88) does not say which reading must pass. Also the exit uses DefiLlama marks, not an executable exit, and the yield-token sale cost is unmeasured (pre-mortem 5 covers entry only). Fix: PROMISING must hold under the 0-reading; state that marks are an upper bound on exit value, or measure the exit at a stated size.

8. Redemption paused at expiry is not covered. DRAFT lines 70-72 define exit at maturity with no case for markets where redemption is not enabled at T (the dossier, line 11, says value matches accounting asset "when redemption is enabled"). Fix: specify the first redeemable block, or the PT market price at T, labelled, and state which markets fall in each case.

9. The accounting file cited as existing is absent. DRAFT line 51 and line 123 cite accounting_20261209.csv; lines 80-81 build the issuer clusters from it. data/pendle_census/ holds only census_20261209.csv, factory_logs_20261209.json and lists_20261209.json. Also missing from the hash list (line 123): factory_logs_20261209.json, which the census was built from. Fix: produce the issuer table and hash it before freeze; add the factory logs to Inputs.

10. Flagged bound: inclusion is not fixed. DRAFT lines 71-72 enter "every flagged stablecoin market" at full stake, with no TVL test and no exclusion for test or spam markets. Census flagged names include "What????" (4) and "PTEST" (0 by name in the 404 set, 3 in the dossier). The 4 "not found" markets (census) have no stated treatment. The 6 unclassed markets are "listed by hand before the freeze" (line 54), and all 6 are flagged "unsafe", so hand-classing the most failure-prone group after seeing its flag is a researcher choice. Fix: fix test/spam exclusion by a name rule now; state whether the 4 "not found" are in; classify the 6 from the SY's on-chain asset, or report both answers.

11. Pre-freeze reads of outcome variables, against the draft's own statement. DRAFT lines 3-4: "No Pendle series (implied rate, TVL or price) has been read for this design". But line 18 gives xUSD at 0.05, line 154-155 gives the xUSD SY exchangeRate on 2026-12-09, and the dossier (lines 70, 111) gives xUSD and sdeUSD prices from a scout's DefiLlama read. These are outcome inputs for failed markets, and xUSD's market (matured 2025-09-25) is in the universe. Fix: state these reads in the draft, exclude those markets from the statistic or re-run without them, and correct line 3-4.

12. Frozen universe undefined for 25% of listed markets. DRAFT line 75: each market "held from 90 days before expiry, at its own implied rate where history exists". Census: of 473 matured listed markets with history, 116 start after expiry−90 days (history-start check from census dates). Fix: define the window for late-history markets (enter at first history day, or exclude and report).

13. Expiry source for unlisted markets is not written. DRAFT line 53 gives "expiry from 2023-01-01 to 2026-11-30", but the census has no expiry column for the 177 unlisted markets (171 PT symbols parse a date; 6 do not). Fix: take expiry on-chain at creation (Market.expiry(), immutable, per the dossier line 78) and state it.

14. Decision and gate rules. GATES.md (Rules for gate 1, lines 26-31) requires: a one-sided test with a threshold calibrated by simulation under a dependent null; a trimmed mean (top and bottom 10 removed); leave-two-coins-out; and a stated days or markets needed for 80% power, or a futility label. The draft has none of these, gives power "near 0.5" (line 100), states no α, and names no gate. Its leave-out is one issuer. Fix: name the gate (archive window never read by anyone = gate 1 eligible), state α and the null calibration, add the trimmed and leave-two-issuer checks, and state the 80%-power sample size or label the lane a futility screen.

15. Decision coherence. DRAFT line 89 closes "at this rung" on the point estimate of h·L/τ̄, with no bound. Closing on a point breaks CLAUDE rule 5 ("a null closes only what it measured"). Condition 3 (line 87) uses ī as a point, not a bound; ī has sampling error. The rule does not say what happens when Y_book ≥ 1.52 but the identity says CLOSED. Fix: write a truth table over (Y_book test, bound test, point), require a bound for CLOSED, and bound ī from below.

MINOR

16. Line 45-46: "the share of positions whose exit value falls below 0.9 of the accounting unit" and "L: the mean loss given that event". The reference is undefined (par? A_T in USD? P_0?). Fix: V_T in USD over A_T in USD; L = 1 − V_T/A_T; separate the asset's depeg from the SY freeze.

17. Line 99 and dossier line 100 say 300 listed stables; dossier line 135 says 301 (census lists: 301 with stables before the stEUR exclusion). Say both, with the exclusion.

18. Line 55-56 and dossier 116: census pt_symbol is blank for all 522 listed rows, so the census's duplicate check cannot see listed duplicates. Use lists_20261209.json (address, name, expiry). The dossier's "sUSDe 5, sUSDS 3, USDe 2, USDS 1" (dossier line 114) does not reproduce from census names (sUSDS 0; sUSDe 3 by case-insensitive name). Cite the script line that made it.

19. Line 67-69: the daily snapshot time convention is not stated. Fix: entry at the next block after the snapshot, and say which snapshot.

20. Line 106 "DefiLlama has no price for a failed token (deUSD)" vs dossier line 82: "deUSD has no DefiLlama history. The PT-sdeUSD markets need the sdeUSD series, which exists." Name the token(s) with no series; the valuation rule depends on it.

21. Line 16 "YT buyers pay PT holders a fixed rate for floating yield and points" vs pre-mortem line 103-104. State once that points do not reach the PT holder.

22. Line 27 "the whole stablecoin universe" and line 25 "every factory market": the census covers five Ethereum factories only; the recorder lists all chains (GE2 in open_questions.md). Say "Ethereum stablecoin markets" and name the other chains as excluded.

23. Power sim (power_sim.py): "150 positions on 50 issuers" (draft line 31) has no source. τ ~ U(0.15, 0.6) does not match the 90-day design. Failures hit all of an issuer's positions regardless of timing. The 10%-issuer scenario gives h≈10%, outside the forecast range (line 95). MC error at 300 reps is about ±0.03. Label these as assumed and add the 90-day τ.

24. Forecast ranges (line 94-96: ī 10–16%, h 2–8%, L 0.5–0.95) include the break-even h of 3.2% at the central case, so the forecast does not discriminate the decision. Write P(CLOSED) and P(PROMISING) from them.

25. Line 71: flagged markets at 8% understate healthy-position returns if their real implied was higher (conservative for Y), but also set P_0 and so affect L. State the direction.

26. Line 31 and 128-129: the draft says the runner is still to be written (order step 1), but scripts/run_pendle_pt.py already exists and includes a historical-data fetch. Confirm it has not been run on the series, and hash it at freeze.

27. Line 52-53: the 5.55% bar is the lab's venue-risk hurdle (scripts/prove_best_edge.py:45, cash 4.13%/yr at :866), while the Fermi (lines 21-23) uses cash 4%. Name the source and the cash comparator.

28. Line 17-18 and line 154: the xUSD example mixes a 2025 price with a 12-09 exchangeRate. Label both dates.

29. Line 164-165: "Redemption has no fee (assumed, to check on Pendle's page)". Check it before the freeze, not after.

SUMMARY
1. The exit (items 1, 8), the h·L identity (items 2-4) and the decision (items 5-6, 14-15) would each change the verdict. The draft's power and P(PROMISING) describe a gate that is not the one written, with the wrong null branch.
2. Look-ahead is limited but real: the issuer table and the hand-classed 6 are not yet fixed, and xUSD/sdeUSD outcome reads (item 11) are already in the draft despite its "not read" statement.
3. Fix items 1-15 before freeze, then re-run power_sim.py on the written decision, and re-state P(PROMISING) with base_rates.py.
