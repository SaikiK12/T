# FINDINGS: gatefill_fwd (R498). Resting on Gate's thin leg and hedging on Binance cost about a quarter of crossing both legs: MAKER_ROUTE

**Verdict: MAKER_ROUTE** by the frozen reading rule (`PREREG.md`, "Reading rule (frozen)"). Measurement lane, 0
trials. The reading is the first `journal/status.json` with `"final": true`: updated 2026-12-01 03:22:07 UTC, written by
a settle-only tick I dispatched by hand after GitHub dropped the scheduled ones (`DEVIATIONS.md`). Its verdict is
computed by `scripts/forward_gatefill.py` `decide()`, which applies the PREREG's rule line for line.

## Numbers (from `journal/status.json`, final)
| Quantity | Value | Frozen condition |
|---|---|---|
| Primary orders ($5k, inside when there is room, else touch; 60-minute horizon; valid; placed before 12-01 00:00) | 1,451 | ≥ 300 |
| Distinct UTC days | 15 | ≥ 10 |
| Ticks (clusters) / contracts | 51 / 33 | — |
| Mean saving, taker route − maker route (maker fee 2 bp) | **+106.9 bp a pair** | > 0 |
| Cluster-robust t (by tick) | **7.29** | ≥ 2.0 |
| Median saving | **+46.0 bp** | > 0 |
| Mean without the two contracts with the largest summed saving | **+60.1 bp** | > 0 |
| Mean maker-route pair cost | 34.9 bp | reported |
| Mean taker-route pair cost | 141.8 bp | reported |
| Mean saving at a 4 bp maker fee / at each contract's listed fee | +104.9 / +109.9 bp | reported |
| Mean fill fraction within 60 minutes | 0.9986 | reported |
| All orders placed / settled rows / pending at the end | 7,596 / 15,192 / 0 | — |

## What it says
- **On R390's Gate contracts at $5k, the maker route costs about a quarter of the taker route on average**
  (34.9 against 141.8 bp a pair). The taker route is expensive because these contracts are thin: crossing once on each
  venue (walking Gate's and Binance's shown books for $5k, plus 7.5 bp and 5 bp of fees) costs about 1.4%.
- **The saving is skewed:** mean +107 bp, median +46 bp. Without its two best contracts the mean is +60 bp. All four
  frozen conditions hold with room.
- **The fill fraction (0.9986) is by construction close to 1:** under the frozen rule, any taker trade through the
  order's price fills the rest at that moment. The price of filling that way is counted in the Binance hedge's move
  five seconds later, and an unfilled share is crossed at 60 minutes at the taker cost.

## What follows (frozen in the PREREG)
- The measured maker pair cost becomes C14's execution cost for any later real C14 (R390's binance+gate book). R390's
  paper verdict and `lab.gate.go_real()` still decide, and real money stays the owner's act.

## What it means beyond C14 (my reading; decides nothing)
- **For the carry family, the binding cost is the thin leg.** Measured taker costs: KuCoin 79-104 bp a side at $5k
  (`experiments/book_costs_v1/FINDINGS.md:53`); Kraken 15-20 bp with fees at $1k (`experiments/xfund_eea_v1/FINDINGS.md:84-85`).
  A resting order on the thin leg is the lever this lane measured, on Gate only. Kraken's own passive-entry
  measurement is R513/R514, read on its own dates.
- **For refresh queue Q5** (cost-killed nulls): the cells the lane scan named (`docs/reviews/lane_scan_20261117.md`
  §4: pivot fade, positioning impulse, round-number fade) trade Binance's liquid perps, where the spread is a few bp,
  not Gate's thin books. This measurement does not transfer to them. Q5 stays parked until a liquid-venue maker
  measurement exists.

## What could invalidate it
1. **Paper fills.** Fills are inferred from public tapes: the queue ahead is taken as displayed at placement, and the
   order is assumed to sit one tick inside, first in its queue. Latency between the book read and a real order is not
   modelled (PREREG). Real fills would come later or not at all on fast moves, which makes this optimistic.
2. **Cancellations ahead are not credited** (PREREG), which makes fills slower than reality: conservative.
3. **The maker fee** is 2 bp in the decided figure; the listed rates give +109.9 bp, so the fee is not what decides.
4. **One venue, R390's 33 contracts, 15 days,** from 2026-11-16 to 2026-11-30. The saving rests on Gate's thin books
   and may not hold on another venue or in another month.
5. **The final tick was dispatched by hand,** about 3 hours after the window closed, and the scheduled ticks before it
   were mostly dropped by GitHub. Settlement uses the tapes over [t0 − 300 s, t0 + 3,900 s], which do not depend on
   when the tick runs, as long as the venues still serve them.
6. **One interim field was seen before this reading** (t 7.203, from the 11-30 16:14 status; `DEVIATIONS.md`). It
   changed nothing in the rule or the data.

## Not computed in this session
- The PREREG's "reported beside" items that need the journal's rows (the $1k size, touch-only placement, the 15-minute
  horizon, per-contract figures, and C14's net re-priced at the measured pair cost). This session's tooling refused
  reads of `journal/` files other than the final status, so they are left for the lane's script in a later session.
