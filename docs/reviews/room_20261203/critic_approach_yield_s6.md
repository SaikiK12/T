# Critic report: approach_yield_20261203.md §6-§7 (lines 96-149)

Scratch used: /tmp/claude-0/-home-user-T/a4c99094-0eba-54d5-9f6a-3abc85cabed2/scratchpad/dydx_megavault.json (raw indexer
response, fetched 2026-12-07), and the scripts in .../scratchpad/chk/. Script run: `.venv/bin/python
docs/reviews/room_20261203/house_mix.py` from /home/user/T.

## HLP dating convention (checked)
- PREREG.md:51-58: "HLP return, gate 0: ... booked on the later point's UTC day." Each period is booked to ONE day, the
  later point's day, with no spreading.
- hlp_periods.csv: the `day` column is the period END. Last row `2026-11-10,2.07,0.01395` is the window 11-08..11-10.
  The script's assumption (end-dated) is right.
- BUT house_mix.py:10-11 spreads each period geometrically over `[end-n, end-1]` (`range(n)`, offset `n-k`). That
  excludes the end day and books returns on days BEFORE the point that realised them, which PREREG does not allow. The
  §6 daily numbers (mean, worst day, crash-fortnight sums, monthly correlations) use this spread.

## Check table

| Page line | Claim | What I computed or quoted | Verdict | Fix |
|---|---|---|---|---|
| 103 | LLP 2.99 bp/day to 11-09, 70% of days positive, 10 of 11 months positive, March -0.06 | script "LLP 2026 bp/day 2.99"; my LLP daily 2026: mean 2.986, 69.6% positive; monthly sums Jan-Nov, 10 of 11 positive, March -2.0 bp total (= -0.06/day) | OK | none |
| 103 | LLP crash fortnight -378 bp; worst day -535 bp (2025-10-11) | my sum 2025-10-01..14 = -377.9 bp; CSV `2025-10-11,1.0,-0.05348` | OK | none |
| 104 | HLP 2.94 bp/day | script prints 2.94, but it uses the geometric spread above. My arithmetic spread over the same days gives 2.79 | OK per script, convention-dependent | recompute with PREREG booking (one day per period) |
| 104 | "two fortnights make 839 of 944 bp; without them about 0.33" | Only one 2026 fortnight is large: `2026-02-04,13.99,0.06997` = 699.7 bp, all inside 2026. `2025-10-15,14.00,0.09703` lies entirely in 2025. No second 2026 fortnight exceeds 40 bp (`2026-09-02`, +0.40%). A 839 bp share cannot come from one 700 bp fortnight. Excluding 02-04 gives 0.585 bp/day on my spread, not 0.33 | WRONG (839 of 944 not reproducible; 0.33 not reproduced) | state which periods; give the ex-fortnight number from the PREREG convention |
| 104 | HLP crash fortnight +929 bp | period return is +9.703% (CSV 2025-10-15). Script's 929 comes from the geometric spread over 10-01..10-14; my arithmetic spread gives 905 bp | UNSUPPORTED (convention-dependent) | quote the period return +970 bp, booked on 10-15 |
| 104 | HLP worst day "not visible at fortnight resolution" | CSV minimum period: `2025-11-12,13.98,-0.00799` (-80 bp). The script's "-6 bp" is a spread artefact | WRONG | HLP worst booked day -80 bp (2025-11-12) under PREREG |
| 105 | HLP+LLP 2.97; crash +276 bp | script 2.97 OK. +276 = (929-378)/2 on the spread. With the period return: (970-378)/2 = +296 bp | OK per script; UNSUPPORTED precision | quote +2.6% to +3.0% range, or the PREREG figure |
| 106-108 | G 1.97, J 1.51, all four 2.35; 12m 1.78, 1.40, 2.47; crash +88, +41 | script output matches all | OK | none |
| 109 | dYdX MegaVault 1.95 bp/day over 2026-09-05..12-03 (88 days), sd 1.37, "no day below +0.2 bp", equity $1.77M | Endpoint today starts 2026-09-09 (no 09-05 point). Window 09-10..12-03: n 83, mean 1.92, sd 1.34. Min 0.162 bp on 2026-09-13, so the "no day below +0.2 bp" claim is false. 12-03 equity 1.81M; no matching 1.77M found | WRONG (min); UNSUPPORTED (window, n, equity) | see dYdX reconciliation below |
| 109 | (dYdX) netTransfers could bias? | 7 nonzero netTransfers days; largest +61,727 on 2026-10-17 (about 3.5% of equity). Excluding transfer days, the PnL-based mean is 1.98 vs 1.97 over all days, so the PnL mean is not biased by transfers | OK for the PnL series | none |
| 109 | (dYdX) the row as a depositor return | Reconciliation fails. Over 2026-09-09..12-07, sum(dEquity - netTransfers) = -68,456; sum(dTotalPnl) = +30,879. Cumulative equity-based return = -361 bp; cumulative PnL-based = +170 bp. Single days also disagree: 09-10 dEquity = +2,681, dTotalPnl = +267 | UNSUPPORTED | do not use the row until the equity/PnL gap is explained; state which series a depositor earns |
| 112 | LLP, GM and JLP rank correlations 0.50-0.57 with funding; "they move with leverage demand" | script: Spearman 0.50/0.56/0.57 (n 18), HLP 0.15. Numbers OK. Funding is a price of leverage, not demand (page §1 admits no OI series was read) | OVERCLAIM (causal wording) | "co-move with funding (n 18, four series, no OI)" |
| 113 | JLP 43.9 -> 5.6; GM 19.4 -> 7.2; LLP 129 -> 10.8; HLP 17.5 -> 10.7 | JLP: jlphedge FINDINGS:7 "+43.9%/yr in 2024 ... +5.6% in 2026". GM: FINDINGS:8 "+19.4% to +9.5% and then +7.2%". LLP: dexvault FINDINGS:34 "2025: +129.3%/yr ... 2026: +10.80%/yr". HLP 17.5 not found in the lab files I read | JLP, GM, LLP OK; HLP 17.5 UNSUPPORTED | cite the HLP 2024-25 figure with path:line |
| 113 | "the premise ... is wrong for them" | from 18 monthly points and four series, a correlation of 0.5-0.57 is not a test of causation | OVERCLAIM | soften to "the premise did not hold in these data" |
| 115 | HLP +9.70% in fortnight to 2025-10-15; +7.00% to 2026-02-04 | CSV 0.097027 and 0.069966 | OK | none |
| 115 | "about 0.33 bp a day otherwise in 2026, below cash" | see line 104; 0.585 on my spread | UNSUPPORTED | recompute |
| 116 | LLP +41 bp on 02-03; LLP -5.35% on 10-11 | CSV `2026-02-03,1.0,0.00407` and `2025-10-11,1.0,-0.05348` | OK | none |
| 118 | half each +2.8% in the crash fortnight; monthly corr -0.25 | corr -0.25 OK (script). +2.8% depends on convention (see 105) | corr OK; +2.8% UNSUPPORTED precision | range 2.6-3.0% |
| 120 | LLP 2.19 (12m) vs 2.99 (2026) | script OK | OK | none |
| 120 | "The 2026 level is a calm year's level" | 2026 contains two drains in the same year: Drift 2026-04-01 and Ostium 2026-07-15 (see 122-127). Neither was a HLP/LLP drain | OVERCLAIM | "2026 contained no drain of HLP or LLP; it contained two drains of other venues" |
| 122-124 | Drift 2026-04-01, about $285-295M drained, DPRK-linked | drift.trade/updates/recovery-plan-for-affected-users: "On April 1, 2026, Drift Protocol was the target of a sophisticated operation" and "The attack resulted in the loss of $295M in user funds." and "orchestrated by a DPRK-affiliated threat actor, as confirmed by forensic firm Mandiant." Page does not say whether funds came from a vault pool or user accounts | OK on date and amount; the lower bound 285 is not in that source | cite $295M from the primary page |
| 122-124 | Drift counted as a house-pool drain | Drift is a perp DEX whose drained funds were user funds (borrow/lend and positions, per the same page). It is not a counterparty or market-making pool like HLP/LLP | WRONG (category) | remove Drift from the house-pool hazard count, or count it as venue failure |
| 125-127 | Ostium 2026-07-15, 23.75M USDC from OLP vault "through a compromised oracle signer key" | Search summary of The Block 2026-07-30 (https://www.theblock.co/news/ecosystems/2026-07-30-ostium-post-mortem-exploit-410122), not the full text: Ostium "attributed the loss to a compromise of its off-chain infrastructure rather than vulnerability in its smart contracts or protocol multisigs." The signer-key explanation is Blockaid's early view, and the summary says it is not confirmed. Other figures: SlowMist 11.86M; some reports about 24M | WRONG (attribution) | "off-chain infrastructure compromise (Ostium post-mortem); signer-key cause was Blockaid's early view" |
| 125-127 | "out of about $63M of TVL (reported)" | not checked | UNSUPPORTED | cite the TVL source |
| 125-127 | Ostium's loss as a 40-100% drain | 23.75 / 63 = 38%, below the page's own 40% floor | WRONG (inconsistent with the hazard range) | use the observed 38% or a range 11.9-24 M |
| 129 | "two severe drains in roughly 30 house-pool-years" | Count is 2 only by mixing a perp DEX user-fund loss (Drift) with an OLP pool drain (Ostium). GMX GLP (2025-07, about $42M, a house pool) is excluded as "not checked". Count of house-pool drains is 1 (Ostium) + GLP if verified | UNSUPPORTED | count house pools only, with the list and its inclusion rule |
| 129 | 30 pool-years labelled "assumed" | labelled "an assumed count of about 15 pools above $10M over 2025-26" | OK label. The 15-pool count itself has no source; scout_house_sol.md:4-5 finds only JLP above $10M on Solana, so the Solana list does not support 15 | UNSUPPORTED (15 pools) | source the pool count or drop it |
| 131-133 | 2 events / 30 pool-years, 40-100% lost: "about 2.5-6%/yr, 0.7-1.6 bp a day" | 2/30 = 6.67%/yr event rate. x 40% = 2.67%/yr; x 100% = 6.67%/yr. bp/day: 2.67%/365 = 0.73; 6.67%/365 = 1.83 | WRONG (upper end: 6.7%/yr and 1.8 bp/day, not 6%/1.6) | 2.7-6.7%/yr; 0.7-1.8 bp/day |
| 131-133 | "The yield is largely the price of that hazard" | hazard 0.7-1.8 bp/day against the excess over cash: LLP 1.86 (page), HLP+LLP 1.84 (2.97 - 1.13). Share of excess: 38-98%. Rests on n=2 events, an assumed denominator, and a 40-100% loss range that one of the two events does not meet | OVERCLAIM | "at the assumed rate the hazard would absorb 40-100% of the excess; the rate is unmeasured" |
| 133 | "For HLP and LLP the venue's own failure is already in the 1.52 bar" | yields_20261203.md:12-14: "The stake's break-even, which counts venue failure, is 5.55%/yr at 1x and real cost: 1.52 bp a day". That bar is the lab's stake's break-even, not an allowance for HLP or LLP's own failure | UNSUPPORTED (transplanted) | state what the bar includes for the vaults, or remove |
| 138 | P = 0.25 "vaults 0 of 2 decided; (0+1)/(2+2)" | Laplace prior on two vault tests. The 0-of-2 count was not found in scripts/base_rates.py (grep "vault": no hits) | UNSUPPORTED (base rate not from the script) | cite the base-rate script output or label as a Laplace prior |
| 138 | Value 2.97-1.13 = 1.84 bp/day -> 670 €/yr; 3.34-1.13 -> 800 | 1.84e-4 x 10,000 x 365 = 671 €; 2.21e-4 x 10,000 x 365 = 807 €. Cash 1.13 bp = 4.13%/365 (yields_20261203.md:12) | OK arithmetic. Value is in sample (2026 gate-0 windows) though labelled "assumed" | label in-sample |
| 138 | P x value / cost: 56-67 €/h | 0.25 x 670 / 3 = 55.8; 0.25 x 800 / 3 = 66.7 | OK | none |
| 139 | dYdX value 0.82 bp/day -> 300 €/yr; 25 €/h | 1.95 - 1.13 = 0.82; 0.82e-4 x 10,000 x 365 = 299 €; 0.25 x 300 / 3 = 25 | arithmetic OK; value UNSUPPORTED (series does not reconcile, see line 109) | remove the value until reconciled |
| 140 | Hedged staking: JitoSOL 5.38%/yr minus 1.1%/yr SOL funding = 4.3%, "below cash 4.13% once the short's margin is counted: about 0" | 5.38 - 1.1 = 4.28; 4.28 is above 4.13 before any margin cost. No margin figure is given, so "below cash" and "about 0" are not derived. 5.38 is DefiLlama apyBase, marked "Secondary" and "not fetched live" (scout_house_sol.md:3, :47, :74). Funding sign (negative = short pays) is consistent with §1's table | UNSUPPORTED (margin claim); 5.38 secondary | give the margin number and its return, or write "about 4.3% before margin" |
| 141 | Kraken stock perps: carry 0.55 | P source not given | UNSUPPORTED | cite base rate |
| 144 | "the only measured payer above the bar over the last 12 months with a crash inside" (HLP+LLP) | §6's own table (line 106): G (GM hedged) 12-month 1.78 bp, above 1.52, with the 10-01..14 crash fortnight inside (+88 bp) and a -107 bp worst day. G passes the same test | WRONG | "one of two (HLP+LLP and GM); GM is the cheaper of the two to verify" |
| 136-141 | §7 header: P "from base rates, never my feel" | P values are Laplace or unsourced (rows 1, 2, 4) | UNSUPPORTED | source each P or label it as a prior |

## dYdX reconciliation (not resolved)
The indexer's `equity` and `totalPnl` do not satisfy equity change = PnL change + netTransfers on normal days.
Example: 2026-09-10 equity +2,681 vs totalPnl +267. On transfer days the identity holds locally (2026-10-02: dEquity - flow
= +404, dTotalPnl-based +403). The cause is not known. Until it is, neither series is a depositor return.

## Five most important fixes (in order)
1. **dYdX row (109, 139):** reconcile equity with totalPnl (sum mismatch -68k vs +31k; cumulative -361 bp vs +170 bp). Fix
   "no day below +0.2 bp" (2026-09-13 at +0.16 bp). Use the endpoint's real window (09-09..12-03, 83 days, mean 1.92 bp).
   Remove the 300 €/yr value from §7 until this is done.
2. **HLP (104, 105, 115, 118):** rebook HLP with PREREG's rule (whole period on its end day, no geometric spread over
   `[end-n, end-1]`). Drop "839 of 944 bp" (only one fortnight, 02-04 at 700 bp, is in 2026) and "0.33" until recomputed.
   Replace "not visible at fortnight resolution" with the real worst booked day, -80 bp on 2025-11-12.
3. **§7 binding constraint (144):** GM also passes the 12-month test with the crash inside (1.78 vs 1.52; +88 bp in the
   crash fortnight). Replace "the only measured payer" with "one of two".
4. **Hazard (122-133):** the arithmetic is 2.7-6.7%/yr and 0.7-1.8 bp/day, not 2.5-6 and 0.7-1.6. Remove Drift from the
   house-pool count (perp-DEX user funds). Fix the Ostium attribution (post-mortem: off-chain infrastructure, not a
   confirmed signer key) and note its loss is 38% of TVL, below the page's 40% floor. Soften "largely the price of that
   hazard" to "would absorb 40-100% of the excess at an assumed, unmeasured rate", and source the 15-pool count.
5. **Overclaims (112, 113, 120, 133, 140):** "move with leverage demand" (funding is a price, not a demand measure); "2026
   level is a calm year's level" (Drift 04-01 and Ostium 07-15 both fell in 2026); the HLP 17.5 start figure has no source;
   the 1.52 bar is the lab's stake's break-even, not an allowance for LLP/HLP's own failure; "below cash once the margin
   is counted" for hedged staking has no margin number (4.28 is above 4.13 on the page's own figures).

## Sources
- https://www.drift.trade/updates/recovery-plan-for-affected-users (fetched): "On April 1, 2026, ..."; "The attack resulted in the loss of $295M in user funds."
- https://www.theblock.co/news/ecosystems/2026-07-30-ostium-post-mortem-exploit-410122 (search summary only, not the full article): Ostium "attributed the loss to a compromise of its off-chain infrastructure rather than vulnerability in its smart contracts or protocol multisigs."
- Other Ostium figures (summary): The Block 2026-07-15 "roughly $18 million" (early); SlowMist 11.86M; Ostium post-mortem 23.75M.
