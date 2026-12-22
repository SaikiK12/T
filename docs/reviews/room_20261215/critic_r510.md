# Critic report, R510 look 1 (experiments/xfund_eea_fast/FINDINGS.md)

Scope: recomputed from the 30 daily lines of docs/reviews/december_reads/R510_look1_table.txt; checked against
PREREG.md, december_decision_20261125.md (all addenda), read_xfund_eea_fast.py, read_xfund_eea_fwd.py, stake_ticket.py,
proofs_20261214 card, LESSONS L112, forecasts.csv, critic_r527.md. Not run: stake_ticket.py (live books), go_real(),
the journal (not opened, per rule). Verdict on the rule itself: the PASS is correct by the frozen PREREG (see table).
The problems are in what the page says the PASS releases and how it describes the level.

## Verdict
The frozen rule is met (fund_book NW t 4.54 >= 2.5; cumulative net +1.19% > 0; kill switch not hit). The mapping
(decision 2026-11-25 §2 row R510) does release stake 1 on a PASS. But four conditions the mapping attaches to stake 1 are
either omitted or unverified on the page, and two status words are stronger than the evidence. NOT READY for money as
written. Fix the BLOCKING items, then the page can go to the owner.

## BLOCKING

**B-1. The 1.5x leverage condition is cut to its first half, and the margin basis has a known gap.**
- FINDINGS.md:52-53: "each account at most 1.5x. Kraken's 1.5x needs the EEA 5% maintenance, which the EEA page gives for
  all 111 contracts".
- Mapping decision_20261125.md:49: "Kraken account 1.5x only at the EEA 5% maintenance, otherwise 1x".
- The proof the page relies on, docs/reviews/proofs_20261214/card_A1_axes.md row 10: "21 carry only the 'dlt' schedules
  (50% IM, 25% MM); 2 carry none... The API is incomplete for 23 contracts; the page, the EEA entity's own, wins, but the
  owner should see the margin in the app before the first trade on one of them."
- LESSONS.md:282-283 (L112): "Kraken's own API has no EEA schedule for 23 of them, only a 50%/25% one."
- scripts/stake_ticket.py:34-35: `MM_ALT = 0.05  # ... assumed on every venue (check each venue's schedule before money)`.
- FINDINGS.md:57-58 quotes the ticket's "at 1.5x, $75 and 40%". That figure assumes 5% MM where no public schedule
  exists. Nothing on the page says which of the 20 held Kraken legs are in the 23.
- Fix: name, for the 20 held pairs, each Kraken contract's schedule. Any dlt-only or missing contract makes that account 1x
  under the mapping. Say that the 40% figure uses the 5% assumption for any coin without a schedule.

**B-2. The venue-failure risk is missing from the stops, and the mapping says the stop does not cover it.**
- FINDINGS.md:55-56 lists the stops: "−25% of the stake; R509's kill switch; realized net under +0.5% a month".
- Mapping decision_20261125.md:216-218 (addendum 12-03b item 3): "A venue failure goes through the 25% stop. The stop in §3
  acts on market losses. A failure of Kraken or Hyperliquid takes that venue's deposit at once, about half of the €2,000."
  And: "For the owner: set aside for stake 1 only money of which losing half at once is acceptable."
- Mapping addendum 2026-11-26 line 113: hold only the margin the legs need on each venue.
- FINDINGS.md:65-66 only says the bar is "before ... the risk that a venue fails". The owner is never told the set-aside rule.
- Fix: state that a Kraken or Hyperliquid failure takes about half the stake and no stop covers it; add the set-aside rule.

**B-3. The PASS is shown without its floor and its downside.**
- FINDINGS.md:50: "R510 is not blocked (floor 7.4% for a pass exactly at the bar)."
- The same mapping gives, in addendum 2026-11-26c (decision lines 152-156): "20-27% at π/2; about 5-12% at the carry family's
  base rate... Evidence at one pass is therefore not decisive; the answer depends on the prior."
- Addendum 11-26c line 161: "If the edge is null, stake 1 loses about €60-100 a year."
- Neither number is on the page. A reader sees PASS and a 7.4% floor. The 7.4% is the most favourable of the three priors.
- Fix: put the three floors and the null loss beside the PASS.

**B-4. "A small expected gain" is stronger than the level supports.**
- FINDINGS.md:66-67: "So stake 1 is a small expected gain and mostly a calibration."
- The 6.6% (FINDINGS.md:63-64) is a posterior that uses an assumed prior of 5 ± 5 (FINDINGS.md:61, "assumed"). The mapping's
  own bar is 2.9-7.9% across inputs (FINDINGS.md:68 says so; decision 12-03b lines 207-214).
- The mapping says: "December reads cannot settle the level" (decision 12-03b lines 199-206), and, if the net is below the
  bar, the stake is "not as an expected gain over cash" (decision 12-03 addendum lines 181-182).
- The page does not mention the decay the mapping uses: "decay of about 30% a year" (decision lines 6-7 and 30-31), nor the
  monthly series it quotes at 12-03b line 194 (Aug 18.7, Sep 18.7, Oct 8.4, Nov 2.5 %/yr, R525).
- The window's own trend: last 10 days net 2.60 bp vs 6.55 for days 11-20 (recomputed); the last four funding days average
  1.06 bp (FINDINGS.md:39 says so, and gives 4.7 as the average).
- The page's own level (6.6% pre-tax) minus cash (4.13%) is 2.5 points pre-tax, about 1.7 after the 31.4% tax.
- Fix: replace the status word with "the sign of the expected gain is not established: the bar's range (2.9-7.9%) contains
  the posterior." Put the decay and the last-ten-day line beside the level.

## SHOULD-FIX

**S-1. The euro figures use the wrong base.** FINDINGS.md:23-24, 63-64 use "2,000 €". The stake is "at most $2,000" in the
PREREG (line 47) and in the ticket ("Capital $2,000"), and the mapping releases "the smaller of $2,000 and 2,000 € at the
day's rate" (12-15 addendum point 3, decision lines 266-269). At any EUR/USD above 1, the euro base is too high by that ratio
(for example about 15% at 1.17). The rate is not on the page. FX is also not mentioned: collateral in USDC is a dollar
position (docs/archive/answers_20261124.md:54). Fix: state the dollar base, the rate used, and the FX exposure.

**S-2. The Kiro PR 107 null is listed but not checked.** FINDINGS.md:79-80: "the summary of Kiro's pull request 107 reports
a different walk-forward cross-venue funding book as NULL on 2026-09..11... not checked by me." Rule 5 and rule 14 of CLAUDE.md
require opposing evidence to be checked before money. The owner has also said Kiro runs on the T repo. Check the PR's page
or say that the stake waits for it.

**S-3. Delisting and suspension filter not shown.** The 11-26 addendum (decision lines 116-117) bars new positions on coins
on Kraken's suspensions/delistings page or delisted on Hyperliquid. FINDINGS.md:57-58 says only "all 20 pairs pass the two
entry filters." Proof row 13 (card_A1_axes.md) lists 5 absent EEA contracts (ACE, PEOPLE, PIXEL, PNUT, USUAL). Say whether
any held coin is on those lists.

**S-4. Daily monitoring is omitted.** Decision lines 54-57 require daily checks (net long share above 60% of gross, distance to
liquidation on each venue's mark, funding received against the recorded funding). The page mentions none of them.

**S-5. Forecast ID collides with another campaign.** FINDINGS.md:83 says "Resolved yes at look 1 (F230)". In
registry/forecasts.csv, F230 is kiro/campaign-1's (the R510 resolution note at line 228 says "ids from F300 because
kiro/campaign-1 uses F230-F247"). The correct id is F300. Fix the page.

**S-6. The headline releases a stake that is still conditional.** FINDINGS.md:3-6 says the read is "the first December read
whose own row ... releases stake 1". It is conditional on owner access (PREREG line 49; decision 12-09 point 4), on B-1's
margin check, and on B-2's set-aside. The headline should say so.

**S-7. The entry-cost wording needs the lag.** FINDINGS.md:24-26: "The 30 days pay the entry of all 20 pairs (17.5 bp on day 1)
and never pay for closing them." Recomputed from the reader: the cost on day D comes from the tickets of day D-1
(read_xfund_eea_fwd.py:57). The 11-20 charge (17.54 bp, 40 legs) is the 19 inherited pairs plus one entry. Later swaps are
charged: 11-25 (5.33 bp, 12 legs, from 11-24's 3 exits and 3 entries), 11-27 (1.82), 12-05 (1.71), 12-07 (2.07). So exits are
paid. What is never paid is the close of the final book. Say that. The 3.38 bp line is a one-off entry spread over 30 days,
and is not a steady-state cost.

## MINOR

**M-1. The SE used in the shrink does not match the table.** FINDINGS.md:61 "about 9.5 points a year". The table's SEann for
net_book is 8.7 (i.i.d., 30 days). Using 8.7 gives a posterior of 7.35%, not 7.0%. Both are assumed-prior numbers. Say which.

**M-2. The "No trade from 2026-12-07" line.** FINDINGS.md:40. The last decision with a trade is 12-06; its cost is charged on
12-07 (2.07 bp). Write "no trade decision after 12-06."

**M-3. The "resolved yes" and the status claim.** FINDINGS.md:30-31: "the workflow still reported PASS on 2026-12-21 at 32 days
(status.json), which it could not do after a kill." status.json:21-22 confirms 32 and PASS. The claim holds for the reader's
read() path (read_xfund_eea_fast.py:62-66) only, not for the status path, which was not read. Fine to keep with that note.

**M-4. The distance figures use a different formula from the proof.** FINDINGS.md:57-58 quotes 69% (1x) and 40% (1.5x) from the
ticket. The proof's formula gives 58.7% at 1.5x (card row 10). The ticket is the more conservative, but the page should say
which formula it quotes.

**M-5. The mapping itself has "€2,000" in its §2 table** (decision line 38), while the PREREG says "$2,000". The 12-15 addendum
fixed this (decision lines 266-269). Cite that addendum.

**M-6. Not recomputed:** the measured costs by venue (33 and 35 records, 18.0 and 7.6 bp), concentration (7% and 20%), the
lab.gate.go_real() result, and "every decision came on time, at about 01:18 UTC". Each is labelled as measured in the page.

## Sceptic's points not in the page (C)
- A NW t of 4.54 on 30 days of a series with skew -1.27 (fund_book) is fragile. Lag 2 gives 4.89, lag 10 gives 4.61, so the
  decider is robust to lag. A bootstrap was not run. Fine to keep, but say the series is skewed.
- Net t at lag 2 is 2.29 (not the decider; the guard is cumulative). Not a problem, but it is below 2.5.
- Tax: the 6.6% and cash are both pre-tax. The sign holds after tax; the size is about 1.7 points, not 2.5.
- Venue failure and FX are absent (B-2, S-1).
- Opposing evidence from Kiro (S-2).
- The 26 of 30 days were already visible to the room on 12-15 (critic_r527.md:45). The page says so (FINDINGS.md:70-72) and
  is honest about it. Keep it.

## Recomputed numbers (from the 30 daily lines; python -I; rows = table lines)
Columns: this recomputation / page value / match.

| Quantity | Recomputed | Page | Match |
|---|---|---|---|
| Days | 30 (11-20..12-19) | 30 | yes |
| fund (funding) mean bp/day | 4.717 | 4.72 | yes |
| cost_pc mean | 1.060 | 1.06 | yes |
| fund_book = fund - cost mean | 3.657 | 3.66 | yes |
| fund_book NW t, lag 5 | 4.54 | 4.54 | yes |
| fund_book cumulative | 109.7 bp = 1.097% | +1.10% | yes |
| fund_book positive days | 28/30 | 28 of 30 | yes |
| fund_book worst / best | -8.67 / +10.15 | -8.7 / +10.2 | yes |
| fund_book skew | -1.27 | -1.27 | yes |
| price mean | 0.308 | 0.31 | yes |
| net = fund_book + price, mean | 3.965 | 3.97 | yes |
| net NW t, lag 5 | 2.96 | 2.96 | yes |
| net cumulative | 118.9 bp = 1.189% | +1.19% | yes |
| net positive days | 20/30 | 20 of 30 | yes |
| net worst / best | -23.72 / +28.12 | -23.7 / +28.1 | yes |
| net skew | -0.18 | -0.18 | yes |
| net without best day | 3.13 | 3.13 | yes |
| net, costs at 2x (table) | 2.91 | 2.91 | yes (table, not recomputed) |
| net minus 1.13 bp (cash), mean | 2.84 | not stated | n/a |
| net minus cash, NW t | 2.12 | 2.12 | yes |
| fund minus cash, NW t | 3.14 | 3.14 | yes |
| net with 17.54 bp charged once more, mean | 3.38 | 3.38 | yes |
| closing-cost line NW t (17.54/30 charged) | 2.53 | not stated | n/a |
| max drawdown, net (additive) | -24.9 bp = -0.249% | -0.25% | yes |
| minimum cumulative net | -12.8 bp = -0.128% | -0.13% | yes |
| worst 10-day block split: fund 2.42 / 4.57 / 3.97 | yes | yes |
| net block means 2.75 / 6.55 / 2.60 (10-day) | yes | yes |
| funding last four days (12-16..12-19) | 2.06, 2.57, -1.73, 1.33; mean 1.06 | yes (values) |
| last 10 days net mean | 2.60 | not stated | n/a |
| Euros on 2,000 (net 3.97 bp) | 0.794 € | 0.79 € | yes (base issue S-1) |
| Euros on 2,000 (fund 3.66 bp) | 0.732 € | 0.73 € | yes |
| Euros, cash 1.13 bp | 0.226 € | 0.23 € | yes |
| Euros, closing-charged 3.38 bp | 0.676 € | 0.68 € | yes |
| Shrunk level, obs 14.47, prior 5, SE 9.5 | 7.05% | 7.0% | yes |
| Shrunk level, obs 12.34, prior 5, SE 9.5 | 6.59% | 6.6% | yes |
| Shrunk level with the table's SE 8.7 | 7.35% | not stated | M-1 |
| Level at 1x in bp/day (6.6%) | 1.81 bp = 0.36 € | 1.8 bp, 0.36 € | yes |
| At 1.5x (6.6%) | 2.71 bp = 0.54 € | 2.7 bp, 0.54 € | yes |
| After-tax excess of 6.6% over 4.13% cash | ~1.7 points | not stated | C |
| Price legs sd / mean net | 12.93 / 3.97 = 3.3 | "over three times" | yes |
| SE of net mean, iid, annual | 8.7% | 9.5% (mapping, 352-day blocks) | M-1 |
| Bar (mapping, L1.5): 5.55% no recovery, 4.23% with recovery; range 2.9-7.9% | from decision 12-03 and 12-03b | yes |
| Lag 2 / lag 5 / lag 10 NW t, fund_book | 4.89 / 4.54 / 4.61 | lag 5 only | C |
| Lag 2 / lag 5 / lag 10 NW t, net | 2.29 / 2.96 / 3.04 | lag 5 only | C |
| Frozen-file sha256 prefixes (reader, test, fwd, stats) | match PREREG:87-90 (20-char prefixes) | yes |

Checks on the mechanism (reader source): cost on day D = tickets of day D-1 (read_xfund_eea_fwd.py:57); cost per leg-side
= cost_bp_1000 + venue fee (line 26-27 of that file; 21 bp if no record); net_book = net + (flat - measured)/(2*20). The
table's cost column is already divided by 40 (read_xfund_eea_fast.py:48), so fund_book = fund - cost is the right formula.
The page's 1x unit (bp of total two-leg capital) matches stake_ticket.py:173 (n = capital x leverage / 40).

## Wording (D)
- "PASS ... releases stake 1": conditional (S-6). The rule's PASS is correct.
- "a small expected gain": not established (B-4).
- "stake 1 is ... mostly a calibration": fine.
- "The read was not blind": correct and well disclosed.
- "The owner must first confirm": correct (PREREG:48-49).
- "R510 is not blocked (floor 7.4%)": incomplete (B-3).
- "stops" as the risk control: incomplete (B-2).
- "It does not settle the level": correct.
