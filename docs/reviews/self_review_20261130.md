# Self-review 5, 2026-11-30 night: thirteen cycles, three NULLs, and a lab that does not read its own pages

- **Previous:** `self_review_20261126.md` (self-review 4).
- **The numbers come first.** Cycles from `git log` since 2026-11-26 06:32 UTC; forecasts from
  `scripts/score_forecasts.py` (run 2026-11-30 22:2x); critics from the room's audit
  (`room_20261130/audit_critics_since_1126.md`); the loop's state from its trigger record.

## The cycles
| # | When (UTC) | Subject | Lens | Kind | Outcome | Money decision changed? |
|---|---|---|---|---|---|---|
| 1 | 11-26 08:30 | The owner's "maps" question | Borrow a field | reflection + page | The reel's levels were tested five times here; @vince.quant is an index (1 of 6 numbers exact); P1; the lab map | no |
| — | 11-26 08:30 → 11-30 14:33 | **no lab commit for four days** | — | — | cause not recorded in the repo | — |
| 2 | 11-30 14:33 | Q01 read; leveraged-ETF close (R532) | Follow the plumbing | read + registered test | Q01: no frozen index; R532 NULL (BTC slope −0.003, t −0.30) | no |
| 3 | 11-30 16:27 | Sweep 11-30; where passes live | Count the chances | room + reflection | W1 registered; rule payers on thin venues pass 11 of 17, the rest 1 of 23 | no |
| 4 | 11-30 19:07 | Repair of an agent's damage | — | repair + guard | 568 root files quarantined; `precommit_guard.py` | no |
| 5 | 11-30 19:08 | December inputs alive? | Invert | read-only check | no blocker | no |
| 6 | 11-30 19:17 | Is the floor what pays? (R533) | Invert (placebo) | registered test | NULL: the floor cannot be told from Kraken | no (explanation only) |
| 7 | 11-30 19:15 | Board, refresh queue, playbook | — | tools | `lab_board.py`, `refresh_queue.csv`, `QUANT_PLAYBOOK.md` | no |
| 8 | 11-30 20:40 | Re-cost and cards to v2 | Owner's reach | arithmetic | A3 below cash; KuCoin pairs only at about $1k | card status (A3) |
| 9 | 11-30 20:43 | Formulas, haircut | — | tools | `lab/formulas.py`; A3 and R475 fail t > 3 | no |
| 10 | 11-30 20:45 | HFT at one second (R534) | Owner's reach | registered test | BELOW_TAKER_COST: 0.13-0.47 bp against 5 bp | closes a plan |
| 11 | 11-30 20:46 | Family ledger | Change the scale | page | an answer and a next step for every plan | no |
| 12 | 11-30 20:51 | Repo structure | — | cleanup | entry points, statuses, dead cron off, `git gc` | no |
| 13 | 11-30 21:02 → 22:4x | R535 freeze, critic, indexing | Count the chances | freeze + tools | R535 frozen; its seen section was wrong (L071); the 11-25 decomposition linked | a FADED would halve stake 1 |

| Measure | Value | Source |
|---|---|---|
| Registered tests decided | 3 (R532, R533, R534); passes 0 | `registry/rounds.csv` |
| Their written P(PASS) | 0.07, 0.28, 0.02 (mean 0.12); all resolved 0 | `registry/forecasts.csv` F048-F054 |
| Forecast ledger | 33 forecasts, 14 resolved; Brier 0.153 against 0.142 leave-one-out and 0.250 for always 0.5 | `scripts/score_forecasts.py` |
| High bin (p 0.6-1.0) | n 4, mean p 0.70, hit rate 0.25 | same |
| Lessons in the period | 7 (L065-L071), 5 of them in one day | `docs/LESSONS.md` |
| Recurring families among them | facts about the lab's own record from memory (L066, L071); a NULL or table read as a new story (L067, L069); an unchecked premise (L070) | same |
| The research loop | disabled 2026-11-30 17:39 UTC; none of my calls set it so (transcript search: zero `"enabled":false`) | trigger record |

## What the critics found since self-review 4
From the room's audit (`room_20261130/audit_critics_since_1126.md`; four critic files committed after 11-26 noon;
I checked its three unaddressed items on the pages before acting on them):

| Critic | Findings (ERROR / weak) | ERRORs accepted | Rejected | Accepted, favourable | Accepted, other |
|---|---|---|---|---|---|
| R532 (closeclock) | 13 / 12 | 11 | 2 (BITX AUM, the "32%" quote; both checked on the page) | 7 | 3 |
| R533 (mechanism placebo) | 5 / 5 | 5 | 0 | 5 | 0 |
| R535 (PREREG) | 9 / 10 | 8 | 1 (the block rule) | 6 | 2 |
| Where passes live | 14 / 10 | 9 | 0 | 7 | 0 |
| **Total** | **41 / 37** | **33** | **3** | **25** | **5** |

- **Direction: 25 of 30 accepted errors with a direction (83%, range 76-85%) leaned favourable,** against 90% in
  self-review 4. About eight accepted errors a page, against fifteen then. Fewer, same direction.
- **A new failure the audit found:** acceptance that stops at the prose. Three accepted points in "where passes
  live" never reached its table, and R532's line on the owner's map still said "aucune trace" (no trace) where the
  corrected FINDINGS says "no footprint of the predicted size". Both fixed tonight; the map is at v8.

## What went wrong
1. **The lab does not read its own pages.** Three times today:
   - R533 was designed without `reflection_20261125_decay.md`, which had shown on R508's Kraken + Hyperliquid that
     the book earned from the reverse side of the gap from January to March 2026 and tracks realized dispersion
     (0.91).
   - R535's seen section missed R508, the money pair's own round, whose 343-day number I put on the owner's map the
     same hour.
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
5. **Four days without a commit,** then a disabled loop. Whatever the cause, continuity is the owner's to restore or
   keep paused; I report it rather than re-enable it.

## What a better researcher would have done
- **Read the lab's last ten reflection pages before writing a playbook.** It takes thirty minutes. It would have
  saved R533 half its question and R535 its seen-section error.
- **Size the prize first (Hamming).** The December stake is €2,000. At the autumn base rate (about 1% a month at 1x,
  `reflection_20261125_decay.md` §5), after Thorp's halving, tax and euro cash, the excess is about +2.5% a year: about
  €50 a year. A sharper December read cannot change that order of magnitude. A rent ten times larger per euro, or a
  book that is not capped by thin Kraken books, can.
- **Ask what the 11-25 finding implies, before testing anything else on carry.** The book is long realized
  cross-venue dispersion. Dispersion came with sell-offs (winter 2025-26), and it is unannounced month to month
  (lag-1 correlation 0.27). That makes the book convex to crashes, unlike most carry. It also means a book's future
  return is set by a quantity that can be measured directly from funding prints, without a backtest.

## The change in how I think (rule 11)
- **Before a test, read the lab's pages on the mechanism, not only its rounds.** Approach item 0 already names
  `scripts/seen_rounds.py` (L071); it now also searches pages (`--pages`).
- **State the prize in euros a year before choosing the work.** A cycle that cannot move that number by a factor
  should be a short one.

## Unasked work worth more than the plan (into the register, ranked by value × probability ÷ cost)
- **D1. Does the decision-time top-20 spread predict the next 14 days' return of R275's book?** Daily, on R525's seen
  pairs to 2026-09-30. If dispersion persists over one to two weeks, a sizing rule (more capital when spreads are
  wide) is a framework gain the owner asked for. Cheap: held data, one registered round.
- **D2. A cross-venue dispersion monitor:** trailing 30-day top-20 |gap| for every reachable venue pair, from the
  venues' public funding histories. It is the decay monitor (playbook item 14) and a venue chooser. **Not run on any
  pair with Kraken, Hyperliquid, Deribit, Bitfinex or Binance after 2026-11-18 before the December read dates:** it
  would show the main driver of the sealed lanes R509, R510, R520, R521, R523, R524 and R527 early. Build now, run
  after the reads.
- **D3. Where else is funding premium-only on thin books?** Kraken's design (no interest term, thin alt perps) made it
  the best leg. A scan of venue funding formulas (EEA-reachable first) for premium-only designs widens the class.
  This is the mechanism map's next row, from primary docs.
