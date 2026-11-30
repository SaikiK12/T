# Critic report: self_review_20261130.md (self-review 5)

Three-line summary:
- 7 ERRORs, 12 weak (W12 is an OK check). Checked: cycles, measures, critics table, euro figure, R533/R535 claims, lag/convexity claim, D1-D3.
- Most important ERROR: the "convex to crashes" claim (line 86) rests on a sentence that the cited page itself retracted (decay §5 line 123), and the same sentence says a book's return is set by a quantity that the page's own lag data (0.27) does not support.
- Figures that match exactly: cycle times and subjects (except noted), F048-F054 p values and outcomes, scorer output (33/14/Brier 0.153/0.142/0.250, high bin), L065-L071 existence and dates (but see E5), every critics-table total (41/37, 33, 3, 25, 5, 83%).

## ERRORs

- **E1 (cycles, line 12; "What went wrong", line 74).** "**no lab commit for four days**" / "Four days without a commit". False as written. `git log --since="2026-11-26 08:31" --until="2026-11-30 14:33"` gives 144 commits touching `experiments/` or `docs/reviews/`, all automated ticks. They are forward-run journal writes, e.g. `87717f58` (R498 gatefill_fwd): `experiments/gatefill_fwd/journal/settled.csv | 296 +++`; `c5b49201` (carry lanes): `experiments/xfund_bfx_fwd/journal/decisions.csv | 1 +`. Only the human-authored commits are absent. The table misses these as lab work. Fix: "no human-authored lab commit for four days; 144 automated tick commits wrote forward journals in the same window (e.g. 87717f58, 7f48a367)". Drop "Four days without a commit" as a failure story, or state the tick commits.

- **E2 (euro, lines 80-82).** "the excess is about +2.5% a year: about €50 a year". The base is wrong. `docs/reviews/reflection_20261125_decay.md:119`: "about +2.5%/yr on capital at 1x". The stake runs at leverage: `docs/reviews/december_decision_20261125.md:18`: "at the stake's leverage (Kraken 1.5x, Hyperliquid 1.5x), about 9%". That file's own chain gives "+3.3% a year over cash" and "€65" (lines 21-22), then corrects to "€40-50 a year" for real costs 2-3x (line 24). The page's €50 is 2.5% x €2,000 on the 1x base with no venue-failure cost and no cost correction. It lands near the corrected range by accident. Fix: cite december_decision lines 21-24 (€40-50 after the cost correction) and say the 1x figure is not the stake's base. Arithmetic 2.5% x €2,000 = €50 is correct.

- **E3 (lines 84-87, "Ask what the 11-25 finding implies").** The claims "That makes the book convex to crashes, unlike most carry" (line 86) and "a book's future return is set by a quantity that can be measured directly from funding prints, without a backtest" (line 87) are not supported and partly contradicted:
  - The cited page retracted "pays most in sell-offs": `reflection_20261125_decay.md:123` "(Corrected in cycle 8: over 5.7 years the family pays after rallies". `reflection_20261125_trend.md:71`: "The family pays after rallies, not in sell-offs."
  - The lag figure is not a lag-1 autocorrelation. `reflection_20261125_decay.md:94`: "R508's return correlates with the top-20 |gap| at 0.91 in the same month, but only 0.27 with". It is return against the previous month's dispersion. No n or p is given; about 12 monthly rows make r = 0.27 statistically weak.
  - The 0.27 is the page's own evidence that dispersion does NOT predict the next month, so "set by a quantity measurable from funding prints" is the opposite of what the number says. The decisive test is D1 (not run). Status words here precede it; write "leaning" or cut the sentence.
  - "unannounced" is in the source (`decay.md:98`: "spikes come with sell-offs, unannounced"), so that word is fine.

- **E4 (critics table, line 42, R532 row).** "2 (BITX AUM, the \"32%\" quote; both checked on the page)" is presented as a correct rejection. In the repo the verbatim line says otherwise: `docs/reviews/room_20261126c/letf_papers.md:62`: "a third of the impact of leveraged ETFs is reversed at the next open". The "32%" appears only in the reader's summary, `letf_papers.md:89`: "(82% and 32% of impact reversed at the next open)". The author's "unisg copy" (`experiments/closeclock_v2/FINDINGS.md:60`) is not in the repo, so "checked on the page" is unverifiable here. The audit (`audit_critics_since_1126.md:26`) cites this exact row as a critic-correct misquote. Fix: count the 32% as accepted or as unverifiable, not as a checked rejection. The R532 "Accepted, favourable" total moves if so.

- **E5 (measures, line 32).** "7 (L065-L071), 5 of them in one day". Six are dated 2026-11-30: `docs/LESSONS.md:14` (L071), `:30` (L070), `:46` (L069), `:64` (L068), `:91` (L067), `:106` (L066). Only L065 (`:125`) is 11-26. Fix: "6 of them in one day".

- **E6 (cycle 10, line 21; step 6 of the cards).** "BELOW_TAKER_COST: 0.13-0.47 bp against 5 bp" and "closes a plan" / "HFT at 1 s closed for retail by R534". Two problems:
  - The range comes from the commit message `c68359dc`, not the FINDINGS. The decided Binance rows give top-decile 0.181 and 0.212 (`experiments/hft_ofi_v1/FINDINGS.md:10-11`). The 0.47 is a bottom-decile Hyperliquid value (`:17`). The page's own ledger row F054 quotes "0.18-0.21 bp on Binance against 5 bp" (`registry/forecasts.csv:55`). The two disagree.
  - "closed for retail" rests on 7 days (2026-10-28..11-05), BTC/ETH only, one decided round (FINDINGS lines 4-5). That is a status word before the decisive observation (a second window, other coins, the live fee). Write "leaning, 7 days".

- **E7 (register, line 104-105, D3).** "**D3. Where else is funding premium-only on thin books?**" is presented as unasked work. It is largely answered: `docs/reviews/reflection_20261125_census.md:32`: "**Every new venue copies the floor.**" and `:34`: "**Floorless designs survive only at legacy venues:** Kraken, Deribit, Bitfinex and dYdX v4's cross markets." The census covers seven new venues, dated 11-25. The page does not cite it. Fix: cite the census; narrow D3 to venues it did not list (e.g. Gate, Bitget, new HIP-3 deployers), or drop it.

## weak

- **W1 (line 49).** "About eight accepted errors a page, against fifteen then." Mixed denominators. 33 ERRORs / 4 critic files = 8.3, but the reviewed pages are six (R532 x2, R533 x2, R535, where-passes). 102 (self-review 4) counts all accepted findings over seven pages. Like-for-like: 47 accepted (33 ERROR + 12 weak + 2 partial) / 6 pages = 7.8, against 102/7 = 14.6. Fix: state the basis in the sentence.
- **W2 (table, lines 40-46).** The columns do not account for every ERROR. 41 ERRORs = 33 accepted + 3 rejected + 5 not addressed or not matched (`audit_critics_since_1126.md:15, 17`: where-passes 2 unaddressed + 3 recount). R535's 9 UNCLEAR and R532's 9 weak items are also unaddressed (audit lines 12, 14). The column header "Findings (ERROR / weak)" uses UNCLEAR for R535. Fix: add "not addressed" column.
- **W3 (measures, line 30).** "Brier 0.153 against 0.142 leave-one-out and 0.250 for always 0.5". The scorer also reports "always the hit rate 0.122 (in sample, optimistic)". The ledger is worse than both base-rate references; the page says neither. CLAUDE.md "nothing is established yet" should be said here. Fix: add the 0.122 reference and "worse than base rate".
- **W4 (measures, line 29).** "Their written P(PASS) | 0.07, 0.28, 0.02". F053 is `R534-above ... ABOVE_TAKER_COST` (`registry/forecasts.csv:54`), not PASS. Fix: label "P(verdict as written)".
- **W5 (lines 59-60).** "whose 343-day number I put on the owner's map the same hour". The 343 is not on the owner's map (`docs/guides/carte_du_lab.html` has no "343"). It is in `docs/STATUS.md:228`: "t = 7,4 sur 343 jours". Fix: cite STATUS.md:228 or the correct location.
- **W6 (line 34).** "disabled 2026-11-30 17:39 UTC; none of my calls set it so (transcript search: zero `\"enabled\":false`)". Not verifiable from the repo; the "trigger record" is not cited with a path. A transcript search is not a source the reader can check. Fix: cite the record path or mark "unverified".
- **W7 (line 57).** "the book earned from the reverse side of the gap from January to March 2026". The source says "From November to March" (`reflection_20261125_decay.md:87`). Fix: use November.
- **W8 (line 96, D1).** "Does the decision-time top-20 spread predict the next 14 days' return...?" Partly answered: `reflection_20261125_decay.md:94-98` already measured the one-month-lag link (0.27). D1 is a refinement, not unasked. Fix: cite the decay page and say what the 14-day version adds.
- **W9 (line 99-100, D2).** The monitor is already proposed in `reflection_20261125_decay.md:126`: "**The quarterly reassessment gets a number:** the live top-20 |gap|". Playbook item 14 is "not built" (`docs/QUANT_PLAYBOOK.md:30`). Fix: cite the decay page; the page's "unasked" framing overstates it.
- **W10 (line 24, row 13).** "a FADED would halve stake 1". PREREG `experiments/gap_breadth_ext_v1/PREREG.md:52`: "the stake I propose after a December pass is half of what the". It halves the proposed stake after a December pass, not stake 1 directly. Fix: quote the PREREG.
- **W11 (line 52, the map v8 claim).** "the map is at v8". `docs/guides/carte_du_lab.html` has no version token (a `v[0-9]+` match finds only v1 x3 and v2 x1). The last version commit in the log is "Lab map v6" (`9b71adc1`, 21:07:19). Fix: cite the commit that made v8, or say v6.
- **W12 (line 42, R535 and R533 rows).** The R533 and R535 claims check out: `experiments/mechanism_placebo_v1/PREREG.md` has no reference to `reflection_20261125_decay` (grep: none); `experiments/gap_breadth_ext_v1/DEVIATIONS.md:9-22` lists R508 as missing from the seen section. OK, not an error, listed to show the check.

## OK (checked, matches)
- Cycle times and subjects for rows 1-13 match `git log` (rows 2, 3, 4, 6, 7, 8, 9, 10, 11, 12 exact; row 5 has no commit, read-only, acceptable; row 13 end time 22:4x vs last commit 22:27:58).
- F048 0.07, F049 0; F051 0.28, F052 0; F053 0.02, F054 0; all outcomes 0. Forecast counts 33 / 14 / void 1 / pending 18. High bin n 4, mean 0.70, hit 0.25.
- Critics totals: 41/37, accepted 33, rejected 3, favourable 25 of 30 = 83%, other 5. Per-row values match the audit.
- The R532 owner-map line now reads "pas de trace de la taille prédite" (`docs/guides/carte_du_lab.html:126`), so "fixed" is right.

## Not checked
- Row 4 ("568 root files quarantined"), row 9 (A3 and R475 t > 3), the loop trigger record, the owner's receipt of any page.
- I opened no journal file; `git show --stat` listings were read for file names only.
