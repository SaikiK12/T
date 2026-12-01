# Critic report: docs/reviews/reflection_20261201_quants.md (second pass, after the R186/R187 change)

The page changed after my first read. I checked the current text (211 lines). The old Fermi section is gone, so my earlier
Fermi points are withdrawn. The Fermi arithmetic itself was right (mean gross 5.4, mean cost 7.4, ratio 0.73, net +1.7 and
+0.3), but its key input (full overlap of the four cells' trades) was never shown.

## Answers to the coordinator

**Q1. Is "combination was tried and failed at costs, so execution cost is the binding constraint" right?**
No, not as written. The claim leans favourable.
- "Both failed at costs" is wrong for R187. Its primary run (A, session-aware) failed on gross: `-1.7% (-0.09)` gross,
  `-62.7% (-3.31)` net at 1x (`experiments/merge_v2/FINDINGS.md`, numbers table, row "A 180 d, session-aware (primary)").
- For R186, the frozen primary is M1 (365 d). Its gross is `+23.6% (1.27)` and its net is `-32.6% (-1.77)`
  (`experiments/merge_v1/FINDINGS.md`, numbers table, row "M1 main+clock, 365 d (primary)"). The page's table leaves this row out
  and shows only M2 and M1s, the two runs whose gross is near +50%.
- Costs do bind on the runs with a positive gross. M1s breaks even at 1.01x, M2 at 0.72x. R187 B and D are negative at 1x,
  and R187 is still negative at 0.5x. So cost is a real second hurdle.
- The first hurdle is the gross. It is weak at the frozen primary (t 1.27). It moves with the window: M1 gives +23.6%, M1s
  gives +50.3%, on the same data. It comes from a search over 3,564 trials in R186 and 1,008 in R187. R186's best
  configuration has a Deflated Sharpe of 0.00003 (same FINDINGS, "Best configuration at 1x in M2").
- Better wording: the composites failed first on gross stability and significance. Costs then killed the variants that
  still had a gross. Cost is not the binding constraint on its own.

**Q2. Does the N1 pricing lean toward a pass?** Yes. The page prices N1 "at Hyperliquid's fees" (page line 184). The
comparison has two faults (see E3 and E4). A maker at 1.5 bp is `0.19-0.25x` of the tier cost, which is under the M2
break-even of 0.72x. That would make R186 look positive on paper. But R186's FINDINGS prices every run at tier cost and does
not simulate maker fills. The maker route is untested, so it is not evidence.

**Q3. Other "never" claims that a wider registry search contradicts.** I searched `registry/rounds.csv` titles and notes for
composite, merge, blend, pool, mix, netting, combin, portfolio, and equal-weight.
- **"signals tested since 10-19 were never pooled"** (line 95). Contradicted by rounds that combine books or signals:
  R228 (10-19, allocation of flow books A/B/X2), R233 (10-20, regime-gated mix of A/B/X2), R257 (10-20, mixed targets),
  R309 (10-23, capital mix of carry books), R414 (11-06, equal-capital switching across 12 streams), R523 and R527 (11-23,
  equal-weight combinations of carry books on common days), R525 and R535 (equal-weight portfolio of 12 carry books), and
  R281 (six carry books sized together). These pool P&L or capital. They do not net trades per coin. The page must define
  "pooled". With the narrow meaning (trades netted per coin), I found no round that contradicts it.
- **"R186's frozen rule was never run on the 15 held months"** (line 97). Not contradicted. R187's FINDINGS also stops at
  2025-06, so the held months look unused. But the page never says which R186 configuration is "frozen".
- **"lanes save summary books, not positions by coin"** (line 94). Not checked. The git tree holds 25 `daily.csv.gz`, 23
  `cells.csv` and 17 `strategies.csv` under `experiments/*/results/`. I did not open them. The page must open one before
  it says a netting test cannot be run from saved files.
- The old "portfolio family never tested it" sentence is gone from the current page. No replacement needs a check.

## Numbers table (section 1), row by row

- OK: Perp-spot Sharpe 3.35, 3.27 and 11.65 (2212.06888 lines ~147, ~1728). Decline of about 22 points a year (line ~1899).
- OK: 15.9% mean correlation and 0.6-6.4 days (1601.00991 abstract). "101 production alphas" overstates the paper's "real-life".
- OK: Proposition 3 formula and parts 2 and 3 (dmnu.txt pp. 17-18, eq. 18 and Part 3). Page p. 17-18 is right.
- OK: 24.09%, 6.71%, 72.15%, 5.47%, and 6 to 15 (dmnu.txt abstract and §4.2). The 6 to 15 result is for the parametric
  portfolio under costs, not for equal-weight netting.
- OK: Kaunitz 265 bets, $957.50, 8.5% (1710.02824 line ~665). Quote "severely limit our accounts" at line ~713. Paper-trading
  three months, then $50 real bets (lines ~649, ~657-663).
- OK: Polymarket about $40M (abstract) and top-10 share 20.7% (Table 1 sum 8.18M over 39.59M). The share assumes ε = $1 per
  trade (§7.4). Not stated on the page.
- OK: Base-rate shares. Old 25% to new 19%; carry 60 to 55; flow 17 to 7; xsec 23 to 14; events 14 to 8. The printed table
  matches. I reproduced the old figures from `git show HEAD:scripts/base_rates.py`.
- OK: 26 of 250 lanes change class. My reproduction agrees. Each new class matches its leading verdict word (I printed all 26).
- WRONG (split): "8 false passes, 15 missed fails, 3 fails that are other". Actual: other to fail 14, fail to other 4. Six of
  the "false passes" are pass to other, not pass to fail.
- WRONG (count): "six NULL lanes in charts, options and xsec were other and are now fails". Actual: ten (see E14).
- OK: Forward folders, 4 of 41.
- UNCHECKABLE: "Real euros ever traded: 0". `AGENTS.md:13` is a rule, not a ledger.
- OK: December stake excess of about €40-50 a year (`december_decision_20261125.md:24`).
- UNCHECKABLE here: McLean and Pontiff 26% and 58% (the page's own note says the abstract matches; I did not open the JF text).
- UNCHECKABLE here: Barber (reader only), Frazzini (abstract only, though the quote in quants_institutional.md:30-31 matches),
  Chague 97% (IDEAS abstract only).

## ERRORS

**E1. Page lines 90-92 and 99: "both failed at costs" and "the cost line is the binding constraint."** Wrong for R187. Its
primary failed on gross (`merge_v2/FINDINGS.md`, row A: `-1.7% (-0.09)`). Leans favourable: it turns a gross-selection failure
into a cost failure that a cheaper fee could fix.

**E2. Page lines 71-75 (table) and 77-78 (quarter-cost row): selective numbers.** The table omits the frozen primary (M1 365 d:
gross `+23.6% (1.27)`, net `-32.6% (-1.77)`), the best-configuration Deflated Sharpe of 0.00003, and R187's B run (`+32.3% (1.93)`
gross, which contradicts "R187 lost the gross"). The M2 placebo (`-8.3% (t -0.63)`) is left out too, though it supports the signal
and should stay in as balance. Leans favourable for R186. The R187 omission cuts the other way on R187.

**E3. Page lines 79-82: the fee comparison mixes costs.** `lab/engine.py:42`: tiers are "fee plus assumed slippage" (the
docstring of `cost_matrix`). Hyperliquid's 4.5 bp taker is a fee only. Comparing the two makes the tier costs look too high.
"About 0.6-0.75x of R186's top-50 tier cost" also mixes two tiers: 4.5/8 = 0.56 and 4.5/6 = 0.75. The fee figure comes from
a search summary, not the fee page. Leans favourable.

**E4. Page line 83: "A maker pays about 0.2-0.25x."** This implies R186 clears its break-even. But maker fills were never
simulated in R186, and the same sentence admits adverse selection and missed fills. Leans favourable.

**E5. Page line 95: "signals tested since 10-19 were never pooled."** Contradicted by R228, R233, R257, R309, R414, R523,
R525, R527, R535 and R281 (see Q3). Leans favourable: it makes the netting gap look like an untested frontier.

**E6. Page line 69: "Funds are built this way: 101 alphas at 15.9% mean correlation, combined (Kakushadze)."** The paper
(1601.00991, text near lines 52-57) calls combining alphas a challenge ("One of the challenges in combining alphas is the usual
'too many variables'"). It says nothing about how funds are built. Leans favourable.

**E7. Page lines 52-53: "Carry is also the lab's only family that passes."** False. `scripts/base_rates.py` prints passes for
carry 16, infra 2, xsec 3, flow 1, events 1, calendar 2, carry_tradfi 2 and settle 3. Leans favourable (it flatters the lab's
main book).

**E8. Page line 52: He et al.'s Sharpe 3.35 as evidence for a retail carry account.** The figure is an author backtest
(`docs/reviews/room_20261201/quants_crypto.md:133`, "author backtest"). The same paper says deviations fell "about 22
percentage points a year" (2212.06888, text near line 1899). So the 3.35 comes from earlier years. The page quotes the decay on
line 57 but never applies it to the 3.35. Leans favourable.

**E9. Page lines 112-113 (AGENTS.md rule 6) and the N2 pick (page lines 189, 195-197): N2 is framed to loosen the owner's rule.**
AGENTS.md rule 6 says "Real money only after paper proves a net gain... placed by the owner." The page calls a real-order
calibration "a measurement, not a strategy", which puts real money before any paper proof. It then ranks N2 first (value 69,
"Pick 1") and asks the lab to "write the N2 protocol for the owner." That is pressure on the owner to change their own rule. The
page's own note at `december_decision_20261125.md:25` already calls stake 1 "a calibration, not an income". Leans favourable.
Answer to Q5: yes, it pressures the owner.

**E10. Page line 189: N2's P is 0.5, with no base rate ("assumed; no family").** CLAUDE.md step 2 says "P from the family's base
rate... never my own feel." Also P × value ignores the step that must happen first: the owner's act. N2 scores highest only
because its P is unsourced and its cost counts only the lab's hours. Leans favourable.

**E11. Page line 190: G1 score "1.0-2.5" does not follow from its P.** At P 0.02, 0.02 × 300 / 6 = 1.0. The 2.5 needs P 0.05,
which the row gives as its own Laplace. The row picks 0.02 without a reason. Direction: neutral.

**E12. Page line 187: C1's mid value of 50 contradicts the row's own fact.** The row says KuCoin perps are closed to French
residents. The source is `docs/reviews/venue_access_fr_20261110.md:33` ("**Excluded.**... France is a 'Restricted Location'").
With that fact the value is about 0 and the score about 0, not 4.2. P 0.67 is 2 of 3 decided infra tests (base_rates: pass 2,
fail 1). A Laplace estimate is 0.6. Leans favourable to C1.

**E13. Page line 137: "six NULL lanes in charts, options and xsec were other and are now fails."** The count is ten: charts 5
(chartxm, fxindex, ictlevels, lmw, tsbattery), options 3 (cbprem, dvolbeta, volrisk), xsec 2 (amihud, pairs). All ten read NULL.
Direction: neutral (a count error).

**E14. Page line 41: "8 false passes, 15 missed fails, 3 fails that are other."** My count: other to fail 14, fail to other 4.
Direction: neutral.

**E15. Page lines 208-209: "so did all five room agents."** No room report mentions R186, R187, merge, or composite
(`grep` over `docs/reviews/room_20261201/*.md`). So the claim that the agents used the same words is not shown. Direction: neutral.

**E16. Page lines 210-211: "None of them carries a decision here."** False. Frazzini et al. is the stated basis for "Funds
measure costs on their own fills" (line 105) and for N2. The BIS paper, read as HTML only, underpins §2's carry claim. Chague's
97% is §2 evidence. Leans favourable: it understates how much rests on unverified sources.

## WEAK points

**W1. Lines 52-54: the Brazil 97% is used as evidence that speed is not a small player's edge.** The 97% is about day-trader
losses (quants_small.md:49). It says nothing about speed. Non-sequitur.

**W2. Line 63: "the number of signals that matter rises from 6 to 15" sits inside the netting argument.** In the paper it is a
parametric-portfolio result under costs (dmnu.txt abstract, lines 14 and 128-131). It is not Proposition 3's netting.

**W3. Line 66: "a mix trades about 1/√K as much (−72%...)".** 1/√51 predicts −86%. The paper says the measured 72% is "similar
in magnitude" to that prediction (dmnu.txt, near line 763). The page blurs the two.

**W4. Lines 66-68 and 79: the stock result is the page's main argument.** The paper is monthly, US stocks, same-asset trades.
Section 8 says so, but §3's headline ("the lab is wrong") is stronger than §8 allows. Netting needs overlap in coin and bar.
The page never measures that overlap. This matters for N1's pricing (E3 and E4).

**W5. Line 70: "one forecast per coin traded with hysteresis, so the trades of the cells net."** Hysteresis and netting do not
appear in the merge_v1 FINDINGS lines I read (1-25). Not checked.

**W6. Line 97 and §6 "R186's frozen composite."** The page never names the frozen configuration. The FINDINGS primary is M1
(365 d). The table uses M2 and M1s.

**W7. Line 81: the Hyperliquid fee comes from a search summary.** Labelled in the page, but it sets the N1 pricing, so it needs
the primary page.

**W8. Line 210 (§8): "a design R187 could not reproduce."** R187 did test a fee-aware row, at 0.5x, and it is negative in all
four runs (-27.4, -21.6, -9.4, -14.4). So "could not reproduce" is a loose summary. Say what R187 tested.

**W9. Line 108: "535 rounds."** `registry/rounds.csv` has 314 rows (R143 to R535). 535 is the highest round id.

**W10. Line 47: "Real euros ever traded: 0"** cites a rule (AGENTS.md:13), not a ledger.

**W11. Line 57: "the lab measured its own carry decay (about 30% a year)."** The cited December note states the figure without a
measurement source.

**W12. Around line 120: "every probability I wrote from the old table since 11-23 was too high."** A lower base rate lowers P
only where P used the base rate directly. The page does not show that.

**W13. §8, "97 lanes with no capitalised verdict word."** With the script's own rule I count 56. The page should show the command.

**W14. §5, auditor row 3: the rebuttal is right, but it needs ε.** Under price-time priority, a trade below P means the bids at P
were filled first, so queue position does not change the fill. The fill rule `low < p*(1-eps)` (`lab/maker.py:47`) and its default
`eps=2e-4` (`lab/maker.py:108`) carry the argument. The page should name ε, since without the buffer the claim fails.

**W15. Balance the page leaves out.** The M2 placebo is negative (`-8.3%`) against +50.1% for M2. That supports a gross that is
not zero. It should be in §3 with the R186 numbers.

**W16. Line 105-106: "Their live return (8.5%) differed from the simulation (3.5%)."** The direction is missing. Live beat the
simulation (265 bets). That cuts against the page's own claim that paper results are optimistic. Say which way it went.

**W17. Line 28-29 and §2: "Carry is the lab's only family that passes" aside, the §2 claim that BIS carry "works" rests on HTML only.**
Covered in E16. Listed here for completeness.

## Verdict

Not ready for the owner: the netting story leans toward cost, R187 is misreported, the N2 pick pressures the owner's rule 6 and
rests on an unsourced P, and at least five counts or claims (E7, E8, E13, E14, E12) are wrong.
