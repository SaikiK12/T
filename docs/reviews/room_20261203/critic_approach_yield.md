# Critic report on docs/reviews/approach_yield_20261203.md (room, 2026-12-03)

Scope: every number in §0, §1 and §3 recomputed or traced to its cited file; §1 table recomputed from
data/fundingRate/*.parquet with /home/user/T/.venv/bin/python; Kraken count recomputed from
data/kraken_hist/contracts.csv and data/hyperliquid/funding/. Nothing written under the repo except this file.
Disclosure: I opened experiments/xfund_listing_v1/FINDINGS.md for the R516 row (not cited by the page). Files
under experiments/ were otherwise opened only where the page cites them. No journal/ folder was opened.

## A. Recomputed and OK
- §1 table, 18 cells (BTC, ETH, SOL, 2021-2026): annualised as sum(rate)/sum(interval_h) x 8760, which equals
  mean rate per 8 h x 1095 when all intervals are 8 h (BTC, ETH). Largest gap to the page is 0.05 %/yr (SOL 2025:
  0.35 shown 0.4). Floor shares: BTC 43.1 / 30.8 / 38.5 / 42.1 / 17.2 / 6.8 % against the page's 43 / 31 / 39 / 42 /
  17 / 7 %. No row differs by more than 0.3 %/yr.
- §3 bp conversions: LLP 10.80 -> 2.96; HLP 10.65 -> 2.92; LIT 10.04 / 9.78 -> 2.75 / 2.68; JLP 5.6 -> 1.53;
  HYPE 4.15 -> 1.14. All correct.
- Kraken+Aster (R511) monthly 3x from experiments/xfund_kaster_v1/results/daily.csv (net_3x x 1e4): Sep 0.38,
  Oct 0.21, Nov 1-15 4.29 bp/day. Matches the page's 0.4 / 0.2 / 4.3.
- R437 3x 3.79 and R439 3x 4.27 (docs/reviews/room_20261203/yield_lanes_a.md:26, :35): correct.
- A1 trend, R191 (+1.45%, t 2.07, 25%), framework "9 years" (framework.md:14-15, 153), decay 0.91 / 0.27
  (reflection_20261125_decay.md:94): correct. The framework's 0.3%/month is an assumed effect, not a measured one.

## B. Rows that need a fix

| Page line | Claim | Source (path:line) | Exact quote | Verdict | Fix |
|---|---|---|---|---|---|
| 34-35 | "In 2026, the market's carry pays less than cash" | data/fundingRate/BTCUSDT.parquet (recomputed) | Jan-Sep 2026 2.94 %/yr; Jul 6.66, Aug 7.28, Sep 5.51 %/yr | OVERCLAIM | Say "Jan-Sep 2026 averaged 2.9 %/yr; Jul-Sep averaged 6.5 %/yr (1.78 bp a day, above the 1.52 bar). ETH Jul-Sep 4.89 %/yr (1.34 bp)." |
| 37 | "under 1 in 2026" | same | Q3 2026 BTC 1.78 bp a day, ETH 1.34 bp a day | WRONG for Q3 | Limit to Jan-Sep and show Q3 beside it. |
| 36 | "it is the market's leverage demand falling" | fundingRate files hold the rate only; no open-interest or leverage series is read | none | UNSUPPORTED | State the measured fact (funding fell Jan-Apr, recovered Jul-Sep). The cause is not measured. |
| 13-14 | "Every carry set shrinks from 2025 to 2026, Lighter's zero-fee sets included" | experiments/xfund_lt_v1/FINDINGS.md:60 "Every set shrinks from 2025 to 2026" (Lighter sets only); contradicted by docs/reviews/yields_20261203.md:28 "2025 +8.5, 2026 +18.0" (R541, 2x) | "Every set shrinks" | OVERCLAIM | "Every Lighter set shrinks (xfund_lt table). R541's re-chosen rule rose from 8.5 to 18.0 %/yr at 2x, with hindsight." |
| 14 | "1.0-1.9 bp a day at 1x over 2025-26" | experiments/xfund_lt_v1/FINDINGS.md:27-34 (1x full window 6.20 ... 2.65 %/yr); :51-58 (by year) | 6.20 %/yr to 2.65 %/yr | WRONG | Full window 0.73-1.70 bp a day (derived). 2026 alone 0.38-1.45 (derived from 1.4-5.3 %/yr). |
| 15-16 | "The listing phase paid about 16%/yr on the capital in use in 2023-25" | experiments/xfund_listing_v1/FINDINGS.md:25 "about +15.9%/yr at 1x"; header window 2023-06-01..2026-09-30 (:16) | "+15.9%/yr at 1x" | WRONG window | "2023-06 to 2026-09". The figure is right. |
| 16-18 | "Kraken listings with Hyperliquid 30 or more days ahead were 25 in 2024, 6 in 2025 and 0 in 2026" | data/kraken_hist/contracts.csv (listed_ms) matched to data/hyperliquid/funding/<BASE>.parquet (min t). Match by base name. | Recomputed 25 / 6 / 0, but 2026: 1 of 40 listings had an HL file (PONS, lead 25.3 days). 39 of 40 unmatched (HIP-3 stock tokens, ZIG, CFG, OPN, WTIOIL and others). 100 of 209 contracts have no HL file overall. | UNSUPPORTED for "0" | "2026: 0 of 1 matchable (PONS 25 days). 39 of 40 untestable with this data." Drop "closed by supply". |
| 17-18 | "Closed by supply, the cheapest kill." | same | see above | OVERCLAIM | Not closed for 2026. Open until the HL names are matched. |
| 55 | "BTC LTV 0.5, HYPE 0.65" | experiments/hlspot_pm_v1/FINDINGS.md (no "LTV" match) | none | UNSUPPORTED | Cite the source or drop. |
| 54-56 | "roughly doubles the yield on capital against 1x on two accounts" | experiments/hlspot_pm_v1/FINDINGS.md:16 "\| N × 1.1 (decides) \| 1x \| +10.06"; :19 "\| N × 1.5 (reported) \| 1x \| +7.38" | +10.06 vs +7.38 %/yr | WRONG | "x1.36 (10.06 vs 7.38 %/yr, full window)". The page's "doubles" is not in the file. |
| 68 | LLP row "NW t 3.27" next to "+10.80%/yr" | experiments/dexvault_v1/FINDINGS.md:34 "an excess of +6.80 points (NW t 3.27 at lag 10)" | excess t | mislabel | "excess t 3.27". |
| 68-69 | HLP row "NW t 0.89" | experiments/dexvault_v1/FINDINGS.md:37 "an excess of +6.65 points (NW t 0.89)" | excess t 0.89 | mislabel, and hides that 2026 HLP excess is not significant | "excess t 0.89 (not significant)". |
| 69 | HLP "last 180 days 1.32" (unitless) | experiments/dexvault_v1/FINDINGS.md:39 "last 180: +4.81" | +4.81 %/yr = 1.32 bp a day, below the 1.52 bar | OMISSION | "last 180 days +4.81 %/yr = 1.32 bp, below the bar; last 90 +8.69 = 2.38 bp (derived)." |
| 70 | LIT row status "forward (R447)" for a window labelled 2026-01-15..11-10 | experiments/llpstake_v1/FINDINGS.md:13 "Gate 0: 2026-01-15..2026-11-10, 300 days" | in sample | mislabel | "gate 0 in sample; forward from 11-11." |
| 74 | Settlement hop "0.27 ... gate 0 PASS (PARTIAL)" at 3x | experiments/settlehop_exit_v1/FINDINGS.md:11 "Daily book: +1.41 / +0.84 / +0.27 bp a day (NW t 4.08 / 3.33 / 1.44)"; :17 bar "≥ 2.0" | t 1.44 at 3x | OVERCLAIM | "3x: 0.27 bp a day, t 1.44, under its own bar of 2.0. The PASS is at 1x (t 4.08)." |
| 76-77 | "The 2026 rows above the bar are the vaults. Their payer is the traders who take liquidity and the ones who get liquidated, not leverage demand." | contradicted by page line 89-90: "Its edge is the takers' impatience and leverage" | self-contradiction | WRONG | Pick one. Nothing in the cited files measures the payer. |
| 76 | "The 2026 rows above the bar are the vaults" | JLP 1.53 vs bar 1.52 (margin 0.01 bp); GM 2026 +7.2 %/yr (1.97 bp, registry R449 via yield_lanes_b.md:21) is not in the table | — | OVERCLAIM | Show all five vaults; say JLP sits on the bar. |
| 78-79 | "a forward read accumulates t quickly. R446 expects t about 2.2 at 90 days" | experiments/dexvault_v1/FINDINGS.md:61-63 "the expected t is about 2.2 at 90 days ... if no crash day falls in the window"; "EARNED at 90 days then has roughly an even chance" | condition dropped | OVERCLAIM | Add "if no crash day falls in the window; with the whole-window sd of 1.02 %/day, t at 90 days is about 0.17 (derived: 0.0186 %/day x sqrt(90) / 1.02)." |
| 80 | "Their tail is a crash day. LLP lost 5.35% on 2025-10-11" | experiments/dexvault_v1/FINDINGS.md:44 "Worst day −6.73% (2025-03-03). Maximum drawdown −9.11%"; :46 "its stamp ... covers the crash of 2025-10-10" | larger tails omitted | OVERCLAIM (tail understated) | List worst day -6.73%, DD -9.11%, and the 10-10 crash booked on the 10-11 stamp. |
| 82 | "In 2026's autumn, every carry row is near or below the bar." | page line 70 (R511 Nov 1-15 4.3 bp a day); data/fundingRate has no rows after 2026-09-30 (recomputed); yields_20261203.md:28 (R541 2026 +18.0, 2x) | Nov 1-15 4.29 bp/day > 1.52 bar | WRONG | "Sep-Oct carry rows are below the bar; Kraken+Aster Nov 1-15 (15 days) is 4.3 bp a day." Do not claim market-carry autumn: no funding data after 09-30. |
| 86-90 | "Retail traders ... on net, lose their bets" | none cited | — | UNSUPPORTED | Cite or hedge. |
| 89-90 | "Its edge is the takers' impatience and leverage, which persists in bear markets" | none cited; contradicts line 77 | — | UNSUPPORTED | See line 76-77. |
| 93-95 | "diversifying across houses whose bad nights differ" | no file measures correlation of vault returns | — | UNSUPPORTED | Hypothesis, with the test named. |
| 100-102 | P = 0.5 for "widen the vaults" | page's own "0 of 2 decided"; experiments/dexvault_v1/FINDINGS.md:3-4 "Gate 0 can only stop a book... It decides nothing in favour: both vaults' public APRs were known in general before the freeze" | evidence does not lift P | UNSUPPORTED | Rule of succession (0+1)/(2+2) = 0.25 (labelled assumed). Name the evidence that would move it. |
| 102 | "about 400-700 €/yr over cash" for 2-3 bp on 10k€ | recomputed: cash 1.13 bp = 412 €/yr on 10k€; 2 bp = 730 €/yr gross, 3 bp = 1,095 €/yr gross | 2 bp over cash = 318 €/yr; 3 bp = 683 €/yr | WRONG (low end) | "320-680 €/yr over cash, before any crash." |
| 103 | Staking "about 6%/yr gross ... 0-300 €/yr per 10k€" | none cited (page line 47 says "not in the registry") | — | UNSUPPORTED | 6% on 10k€ = 600 € gross; over cash (4.13%) 187 €; over the 5.55% break-even 45 €. Show the arithmetic. |
| 101-104 | "highest / lower / lowest" | P x value / cost not computed | — | OVERCLAIM | With the page's own inputs: vault 0.25 x 320 / 6 h = 13 €/h; staking 0.4 x 150 / 4 h = 15 €/h. The ranking flips. With P = 0.5 and 550 €: 46 €/h. The rule needs the numbers in the table. |
| 109 | "A forward basket of several low-correlation vaults gives a faster read than R446's two books" | no correlation measured; HLP daily sd 0.21% vs LLP 0.080% (dexvault FINDINGS:18, :58) | — | UNSUPPORTED; a basket with HLP is noisier per book | Remove "low-correlation" until measured. |
| (missing) | HLP forward read | experiments/dexvault_v1/FINDINGS.md:20-21 "Gate 1 will most likely read CONTINUE at 90 days and NULL at 180" | omitted | OMISSION | Add beside the HLP row. |
| (missing) | Vault and carry share a bad night | data/fundingRate/BTCUSDT.parquet, recomputed: rate 0.0100 (1.00% per 8 h) at 2025-10-08 08:00 and 2025-10-11 00:00 and 08:00 UTC; ETHUSDT 2025-10-11 08:00 -0.0131 | the crash night was also a funding spike | OMISSION | §4 must say the vault's tail and the carry's best hours coincide, unless measured otherwise. |

## C. Logic checks (question 4)
(a) 2026 window: Jan-Sep only, labelled on the page ("to Sep.") but not in the text at line 34. Q3 reverses the conclusion (A.1 above).
(b) Vault in-sample: the page says "2026-01..11-10" in §3 (line 66, 68, 69) and "gate 0, in sample; forward from 11-11" only for LLP. HLP row says "same (R446)". Acceptable, but say it once for all rows.
(c) P = 0.5: not supported (row above).
(d) LLP crash: -5.35% on the 10-11 stamp is correct per dexvault FINDINGS:46, but the tail is not weighed in the value column, and the worst day (-6.73%) and max DD (-9.11%) are omitted. The gate-1 drawdown condition (-5%, FINDINGS:53-54) would fail on one such day, which the page does not mention.
(e) Favourable statements without data: "the 2026 rows above the bar are the vaults" (self-contradicted), "t quickly", "diversifying", "every carry row near or below the bar in autumn".

## D. Missing (question 5): what a better researcher would check before "widen the vaults"
1. Common-mode with leverage demand, the test the page's own §4 invites: regress daily LLP and HLP returns on the
   market's funding level and on liquidation or volume proxies over 2025-26 (data/fundingRate exists; the vault daily
   series sits in the cited experiment's inputs, not opened here). If the vault yield moves with funding, §1's
   "payer is not leverage" fails.
2. Common crash: the 2025-10-10/11 and 2025-03-26 (JELLY, docs/reviews/reflection_20261126_maps.md:75) days. Does HLP
   fall with LLP? Their bad nights are the test of "diversifying across houses".
3. The 2025 to 2026 fall of the vaults themselves: HLP 17.45 to 10.65 %/yr (dexvault FINDINGS:36-37), LLP 2025
   start-up excluded. Vaults decayed too; the page reads only the 2026 level.
4. Power at the whole-window sd (see the t 0.17 row above), not the 2026 sd.
5. The vault's own tail as a value term: a drawdown-adjusted expected value, with the 10-10 event as the stress case.

## E. The 5 most important fixes, in order
1. §1 line 34-37: replace "2026 pays less than cash" and "under 1 in 2026" with Jan-Sep and Q3 separately. Q3 2026 BTC is 6.49 %/yr = 1.78 bp a day (data/fundingRate/BTCUSDT.parquet), above the 1.52 bar. The "leverage demand falling" story and the "no leverage-payer" conclusion (line 38-41) rest on the wrong window and must be rewritten.
2. §3 line 76-77 vs §4 line 89-90: the page says the vaults' payer is "not leverage demand" and then that it is "the takers' impatience and leverage". Also, the 2025-10-11 funding print of 1.00% per 8 h (BTCUSDT) shows the vault's crash night was a carry night. Decide what the payer is, and test common-mode before any P.
3. §3 vault rows: add the conditions the source gives: "if no crash day falls in the window" (dexvault FINDINGS:12-14), "HLP most likely NULL at 180" (:20-21), the excess t labels (0.89, 3.27), HLP last 180 days 1.32 bp (below the bar), and worst day -6.73% / DD -9.11% (:44-45).
4. §0 line 16-18: "0 in 2026" is 1 of 40 matchable listings (the rest have no HL file). Restate as "not testable for 2026 with the HL funding files" and drop "closed by supply". Recomputed 2024 = 25 and 2025 = 6 are correct.
5. Numbers that are wrong or overstated: "roughly doubles" -> x1.36 (hlspot FINDINGS:16, :19); "1.0-1.9 bp" -> 0.73-1.70 full window (xfund_lt FINDINGS:27-34); "every carry row near or below the bar in autumn" contradicted by R511 Nov 4.3 bp (page line 70) and R541 2026 +18.0 (yields:28); settlement hop 3x t 1.44 (settlehop FINDINGS:11); value "400-700 €/yr" -> 320-680; and P = 0.5 -> base rate with named evidence (rule of succession 0.25, assumed).
