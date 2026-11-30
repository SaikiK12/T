# Critic on reflection_20261130_where_passes_live.md

Checked: each table round against `registry/rounds.csv` and FINDINGS.md headlines (no journal read). Counts and
one-sided Fisher tests recomputed on the page's own counts.

## 1. Numbers table (lines 16-40)

Match, no change: R507, R508, R525 (PASS); R519 (FAIL); R465, R468, R475-R478 (PARTIAL); R464, R470, R481, R442,
R436, R433-R435, R450, R452, R484, R486, R461, R430, R432, R444, R409, R410, R416, R431, R460, R488, R471, R472,
R473 (as written); R532 (NULL).

- [error] line 21, R462 "PARTIAL": FINDINGS says "PASS (gate 0, exploratory)"; registry says PARTIAL by convention.
  Fix: "PASS gate 0 (recorded PARTIAL)".
- [error] line 31, R485 "NULL": FINDINGS says "INSUFFICIENT (recorded as NULL)", 4 events against a floor of 20.
  Fix: label INSUFFICIENT, drop from the denominator (thin + event 8, still 0 passes).
- [error] line 18, R516 outcome "pays per trade, 'dried up'" is not an outcome word; FINDINGS: "PASS ... gate 0".
  Fix: "PASS gate 0; supply dried up".
- [weak] line 30, "vault selection and vault signals" for R452 and R486: R452 is an operator-pool selection; R486 is
  LIT's buyback share. Fix: name them.
- [weak] line 35, R409, R410, R416 "pattern/flow": "flow" is undefined (method lines 9-10 define two payers). A
  volatility premium is paid by option demand, a structural payer. Fix: define a third class.

## 2. Recount (lines 42-47)

- [error] line 45, thin + rule "18 | 12": the listed passes are R507, R508, R516, R525, R462, R465, R468, R475-R478,
  which is **11**. Decided rows are **17** (R507, R508, R516, R519, R525, R462, R465, R468, R475-R478, R464, R470,
  R481, R442, R436). Corrected share **65%** (page 67%).
- [error] line 47, deep "16 | 1": decided rows are **15** (share 7%, page 6%) (R430, R432, R444, R409, R410, R416, R431, R460, R488, R471,
  R472, R473, R528, R529, R532). Share **7%** (page 6%).

## 3. Decided rounds the page omits (R430-R532; verdict not PENDING, not DATA_PASS)

- R437, R438, R439 (carry audits, CONFIRMED), R483 (CONFIRMED PASS vs sUSDe): thin + rule passes, +4.
- R531 carry_meta_v1: registry PENDING (stale), FINDINGS "FAIL", run 2026-11-26: thin + rule FAIL, +1.
- R466 xvwknd_v1: registry PENDING, FINDINGS "INCONCLUSIVE" (55 events under a floor of 100): thin + pattern, +1, 0 pass.
- R487 adlstress_v1: PARTIAL, but FINDINGS says "A bound tests no return": a measurement; exclude and say why.
- [error] lines 4-5, "every decided round since R430 that measured a strategy": seven are missing. Fix: list them.
- Effect: thin + rule 15/22 = 68% (+3.5 points over 65%); with R487 as PARTIAL, 16/23 = 70% (+4.9). No share moves
  more than 5 points. The omissions favour the page's story.

## 4. Tagging challenges

- [error] line 19, R519 depth "thin": the Deribit leg is on liquid coins (`gap_breadth_v1/FINDINGS.md:54`). Make it "mixed".
- [error] line 20, R525 depth "thin": at least five of its twelve pairs are Deribit or Bitfinex pairs; the largest piece
  is Kraken's thin coins. Make it "mixed" and list the pairs.
- [error] lines 17, 19, 20: R508 and R519 are pairs inside R525. Three rows are one design-gap data set; count one family.
- [weak] lines 38-40, R472, R473, R529, R532 "flow": a mandated rebalance or roll is not a venue rule. Folding them into
  rule gives deep-rule 1/7 and deep-pattern 0/8. Conclusion holds; define the class.
- [weak] lines 21-22, R462 and R465: one hypothesis on two venues; count as one. R475-R478: one design, one window.
- [weak] lines 84-85, R432 (Binance TradFi perps, thin by volume): if thin, deep becomes 0/14. Conclusion holds.
- Family view (my grouping): 4 of 5 thin + rule families pass (roll carry mixed, stock perp carry NULL), against
  11 of 17 rounds. The families were chosen after their results.
## 5. Prose: claims beyond the table, status words, comparisons

- [error] line 55, "The record splits on depth before it splits on idea": the table does not show this. Thin + pattern
  0/9 against deep 1/15 has one-sided Fisher p = 1.0. The split the table shows is thin + rule 11/17 against the rest
  (p = 0.001 against deep). Deep + rule is 0/3, too few to name depth. Fix: name the payer rule in thin markets as the split.
- [error] line 56, "12 of 18 did": 11 of 17.
- [error] line 63, "a deep-market test with no barrier passes about 1 time in 16": no row is tagged for barrier, so the
  rate is not measured. Fix: add a barrier column first, or delete.
- [error] line 74, "starts at the thin-rule rate (about 67% in sample...)": imports the in-sample rate as a prior, the
  very risk section 4 names. Fix: no prior until a family has a blind forward read.
- [error] line 51, "Costs on thin venues are 2-3 times the 1x assumption (STRATEGY_BOOK A1)": A1 is Kraken + Hyperliquid
  only (its "Coûts réels" row). Fix: name the venue.
- [weak] line 58, "The design gap's 97% comes from coins under $100k a day on Kraken": A1's Kraken book only.
- [weak] line 59, "about $5k a trade": `docs/reviews/approach_20261124.md:64`, "cycle 4", not re-measured. Label assumed.
- [weak] line 60, "A professional fund cannot deploy there; a €2-10k account can.": no source. Label assumed.
- [weak] line 62, "Its approach page said 'barrier: none for knowing'": the quote is in
  `docs/reviews/reflection_20261126_closeclock.md:57-58`, a reflection page.
- [weak] line 50, "The thin passes are mostly in sample": true for R525, R508, and the gate-0 reads; not for R475-R478,
  frozen before the fetch. Fix: name the 4 of 11 that are blind.

## 6. Is "smallness is the barrier" supported? (lines 57-60)

No, not on this page.

1. The table shows no depth split (line 55 above). Thin + pattern, with no barrier, passes 0 of 9. The payer rule decides.
2. Liquid-market rule payers pass: Deribit liquid-coin pairs make +6-7%/yr in R525. A smallness barrier predicts NULL
   there. The page's own mechanism (floorless against floor venue) is a design barrier.
3. The deep rule-payer group is three NULL rounds, with no power or MDE tabulated.
4. In-sample testing on noisy thin data explains the split at least as well, and is the stronger reading:
   - the design gap came from R275's best-of-560 pick on these same venues (R439 FINDINGS);
   - R508 and R525 are in sample by their own FINDINGS; R525 says pairs sharing a floorless venue "move together";
   - thin t-statistics rest on few coins and windows, and A1's 2-3x cost factor is not in the rate the page reports.
   Against this: R475-R478 were frozen before the fetch and passed. Four blind passes, on one window.

Conclusion: this table cannot separate "smallness" from "discovery and testing on the same thin data". The forward
reads (R509, R510, R512, R520, R524) and a pre-registered deep rule-payer test with its power line can. Until then:
"thin rule-payer rounds, mostly in sample, one discovery", not "the barrier is smallness".
