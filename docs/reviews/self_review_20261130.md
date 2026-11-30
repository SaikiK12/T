# Self-review 5, 2026-11-30 night: thirteen cycles, three NULLs, and a lab that does not read its own pages

- **Previous:** `self_review_20261126.md` (self-review 4).
- **The numbers come first.** Cycles from `git log` since 2026-11-26 06:32 UTC; forecasts from
  `scripts/score_forecasts.py` (run 2026-11-30 22:2x); critics from the room's audit
  (`room_20261130/audit_critics_since_1126.md`); the loop's state from its trigger record.

## The cycles
| # | When (UTC) | Subject | Lens | Kind | Outcome | Money decision changed? |
|---|---|---|---|---|---|---|
| 1 | 11-26 08:30 | The owner's "maps" question | Borrow a field | reflection + page | The reel's levels were tested five times here; @vince.quant is an index (1 of 6 numbers exact); P1; the lab map | no |
| — | 11-26 08:30 → 11-30 14:33 | **no human-authored lab commit for four days** (144 automated commits wrote forward journals) | — | — | cause not recorded in the repo | — |
| 2 | 11-30 14:33 | Q01 read; leveraged-ETF close (R532) | Follow the plumbing | read + registered test | Q01: no frozen index; R532 NULL (BTC slope −0.003, t −0.30) | no |
| 3 | 11-30 16:27 | Sweep 11-30; where passes live | Count the chances | room + reflection | W1 registered; rule payers on thin venues pass 11 of 17, the rest 1 of 23 | no |
| 4 | 11-30 19:07 | Repair of an agent's damage | — | repair + guard | 568 root files quarantined; `precommit_guard.py` | no |
| 5 | 11-30 19:08 | December inputs alive? | Invert | read-only check | no blocker | no |
| 6 | 11-30 19:17 | Is the floor what pays? (R533) | Invert (placebo) | registered test | NULL: the floor cannot be told from Kraken | no (explanation only) |
| 7 | 11-30 19:15 | Board, refresh queue, playbook | — | tools | `lab_board.py`, `refresh_queue.csv`, `QUANT_PLAYBOOK.md` | no |
| 8 | 11-30 20:40 | Re-cost and cards to v2 | Owner's reach | arithmetic | A3 below cash; KuCoin pairs only at about $1k | card status (A3) |
| 9 | 11-30 20:43 | Formulas, haircut | — | tools | `lab/formulas.py`; A3 and R475 fail t > 3 | no |
| 10 | 11-30 20:45 | HFT at one second (R534) | Owner's reach | registered test | BELOW_TAKER_COST: 0.18-0.21 bp on the decided Binance series against 5 bp | leaning closed for a taker (7 days); maker not measured |
| 11 | 11-30 20:46 | Family ledger | Change the scale | page | an answer and a next step for every plan | no |
| 12 | 11-30 20:51 | Repo structure | — | cleanup | entry points, statuses, dead cron off, `git gc` | no |
| 13 | 11-30 21:02 → 22:4x | R535 freeze, critic, indexing | Count the chances | freeze + tools | R535 frozen; its seen section was wrong (L071); the 11-25 decomposition linked | a FADED would halve "the stake I propose after a December pass" (`gap_breadth_ext_v1/PREREG.md:52`) |

| Measure | Value | Source |
|---|---|---|
| Registered tests decided | 3 (R532, R533, R534); passes 0 | `registry/rounds.csv` |
| Their written P(verdict as named) | 0.07, 0.28, 0.02 (R534's is ABOVE_TAKER_COST; mean 0.12); all resolved 0 | `registry/forecasts.csv` F048-F054 |
| Forecast ledger | 33 forecasts, 14 resolved; Brier 0.153, worse than both base-rate references (0.142 leave-one-out; 0.122 for the in-sample hit rate), better than 0.250 for always 0.5 | `scripts/score_forecasts.py` |
| High bin (p 0.6-1.0) | n 4, mean p 0.70, hit rate 0.25 | same |
| Lessons in the period | 8 (L065-L072), 7 of them on 2026-11-30 | `docs/LESSONS.md` |
| Recurring families among them | facts about the lab's own record from memory (L066, L071); a NULL or table read as a new story (L067, L069); an unchecked premise (L070) | same |
| The research loop | disabled; last updated 2026-11-30 17:39 UTC. None of my tool calls set it so (search of this session's transcript, outside the repo) | `get_trigger` on the loop, 2026-11-30 22:2x (not a repo file) |

## What the critics found since self-review 4
From the room's audit (`room_20261130/audit_critics_since_1126.md`; four critic files committed after 11-26 noon;
I checked its three unaddressed items on the pages before acting on them):

| Critic | Findings (ERROR / weak) | ERRORs accepted | Rejected | Accepted, favourable | Accepted, other |
|---|---|---|---|---|---|
| R532 (closeclock) | 13 / 12 | 11 | 2 (BITX AUM; the "32%" quote, which I checked on the paper's copy, not in the repo: the repo's reader line says "a third") | 7 | 3 |
| R533 (mechanism placebo) | 5 / 5 | 5 | 0 | 5 | 0 |
| R535 (PREREG) | 9 / 10 | 8 | 1 (the block rule) | 6 | 2 |
| Where passes live | 14 / 10 | 9 | 0 | 7 | 0 |
| **Total** | **41 / 37** | **33** | **3** (and 5 unaddressed or unmatched) | **25** | **5** |

- **Direction: 25 of 30 accepted errors with a direction (83%, range 76-85%) leaned favourable,** against 90% in
  self-review 4. Counting all accepted findings over the pages reviewed: 47 on 6 pages (7.8 a page) against 102 on
  7 (14.6). Fewer, same direction.
- **A new failure the audit found:** acceptance that stops at the prose. Three accepted points in "where passes
  live" never reached its table, and R532's line on the owner's map still said "aucune trace" (no trace) where the
  corrected FINDINGS says "no footprint of the predicted size". Both fixed tonight (the map page's version 8 at
  publication).

## What went wrong
1. **The lab does not read its own pages.** Three times today:
   - R533 was designed without `reflection_20261125_decay.md`, which had shown on R508's Kraken + Hyperliquid that
     the book earned from the reverse side of the gap in January-March 2026 (the book traded from 2025-12-08; the
     page's own "November to March" includes a month before it) and tracks realized dispersion (0.91).
   - R535's seen section missed R508, the money pair's own round, whose +24.28%/yr I put on the owner's map the same
     hour (its 343 days are in `docs/STATUS.md:228`).
   - The refresh queue's Q2 called October-November "unread".

   The cause is structural: knowledge lives in reflection pages that no index linked, and my searches went to rounds.
   Now linked, and `scripts/seen_rounds.py --pages` searches written pages.
2. **First drafts still lean favourable.** Self-review 4 measured 90%. Today's critics found the same direction again
   (R532 overclaims, "where passes live" base rate, R533 "the edge is dispersion", R535's seen section). The
   numbers-first habit was promoted on 11-26, yet four of today's pages still needed it.
3. **"Global" became breadth of tools.** The owner asked me to stay global. In about three hours I produced ten
   increments: a board, a queue, a 30-item playbook, a formula library, a haircut, a ledger, a cleanup and three
   tests. Each one is useful. But only the re-cost and R535's FADED rule touch money, and the size of the prize did
   not move.
4. **Corrections that stop at the prose** (above). A correction is done when every table, card and owner page that
   carried the old number says the new one.
5. **Four days without a human-authored commit,** then a disabled loop. Whatever the cause, continuity is the owner's to restore or
   keep paused; I report it rather than re-enable it.

## What a better researcher would have done
- **Read the lab's last ten reflection pages before writing a playbook.** It takes thirty minutes. It would have
  saved R533 half its question and R535 its seen-section error.
- **Size the prize first (Hamming).** The December stake is €2,000. At the autumn base rate (about 1% a month at 1x,
  `reflection_20261125_decay.md` §5), at the stake's leverage, after Thorp's halving, venue failure, tax and euro cash,
  the December note puts it at "about €40-50 a year" once real costs are counted (`december_decision_20261125.md:21-24`). A sharper December read cannot change that order of magnitude. A rent ten times larger per euro, or a
  book that is not capped by thin Kraken books, can.
- **Ask what the 11-25 finding implies, before testing anything else on carry.** In the same month, the book's return
  follows realized cross-venue dispersion (0.91); the previous month's dispersion predicts it weakly (0.27, about 12
  monthly rows). So the current earning rate can be read from funding prints, but not forecast from last month's.
  (A first draft here called the book "convex to crashes"; the source page had already retracted that: "over 5.7 years
  the family pays after rallies", `reflection_20261125_decay.md:123`.)

## The change in how I think (rule 11)
- **Before a test, read the lab's pages on the mechanism, not only its rounds.** Approach item 0 already names
  `scripts/seen_rounds.py` (L071); it now also searches pages (`--pages`).
- **State the prize in euros a year before choosing the work.** A cycle that cannot move that number by a factor
  should be a short one.

## Unasked work worth more than the plan (searched after writing; L072)
- **What I wrote first, and what the search found.** I named three items. Two were already in the lab:
  - **D3** (which other venues are premium-only) was answered by the 11-25 census
    (`reflection_20261125_census.md` §1): every new venue copies the floor.
  - **D1** (does the entry spread predict a trade's return) was largely answered by R531 (AUC 0.531 with the spread
    among its features), and the 11-25 page measured the one-month lag (0.27). Only a size question is left, with a
    low prior.
  - I repeated, inside this review, the failure it names. That is why L072 changes approach item 0, not only a tool.
- **What survives:**
  - **D2, a cross-venue dispersion monitor:** the decay monitor of playbook item 14 and a venue chooser, built from
    public funding histories. The 11-25 page already proposed it ("the live top-20 |gap|", `reflection_20261125_decay.md:126`); it was never built. **It is not run on any pair with Kraken, Hyperliquid, Deribit, Bitfinex or Binance after
    2026-11-18 before the December read dates,** because it would show the sealed lanes' main driver early.
  - **The prize, said plainly:** the floorless class cannot grow (census), its rent follows dispersion that fell about
    3x in 2026, and the December stake's excess is about €40-50 a year. The lab's next rent has to come from other thin
    rule payers (weekend fade R530 from 12-04, settlement hops R355/R364), which is where the daily sweep already looks.

## Corrections after the room's critic (`room_20261130/critic_self_review5.md`; checked by me on the pages)
- **E3 accepted, the main one.** "Convex to crashes" contradicted the cited page's own correction
  (`reflection_20261125_decay.md:123`), and "0.27" is return against the previous month's dispersion, not a lag-1
  autocorrelation. Rewritten above.
- **E6 accepted, and it reached the owner.** The R534 range "0.13-0.47 bp" mixed all series and a bottom-decile value;
  the decided Binance rows give 0.181 and 0.212 bp. "Closed for retail, taker or maker" overclaimed: a maker design
  was not measured. Fixed in R534's FINDINGS (correction section), the family ledger, the lab map (version 9) and this
  page.
- **E1, E2, E5 accepted:** automated commits did run in the four days; the euro figure now quotes the December note's
  own corrected €40-50; the lessons count is now right.
- **E4 partly accepted:** I keep the rejection of the R532 critic's "32%" point, because I read 32% on the paper's
  copy; but that copy is not in the repo, so the row now says so.
- **E7 accepted** before the critic returned (D3 marked answered, L072).
- **Weak items accepted:** W1, W2, W3, W4, W5, W6, W8, W9, W10, W11. **W7 not adopted:** the book traded from
  2025-12-08, so "January-March" is the months it traded with a reversed gap; the text now says why.
- **Direction:** six of the seven ERRORs leaned favourable (E1, the four-day gap, leaned the other way: it made the
  lab look idler than it was).
