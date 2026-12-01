# FINDINGS: gatefill_fwd (R498). On its valid rows, resting on Gate's thin leg and hedging on Binance cost about a quarter of crossing both legs: MAKER_ROUTE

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
- **On R390's Gate contracts at $5k, on the valid rows, the maker route costs about a quarter of the taker route on
  average**
  (34.9 against 141.8 bp a pair). The taker route is expensive because these contracts are thin: crossing once on each
  venue (walking Gate's and Binance's shown books for $5k, plus 7.5 bp and 5 bp of fees) costs about 1.4%.
- **The saving is skewed:** mean +107 bp, median +46 bp. Without the two contracts with the largest summed saving the
  mean is +60 bp. All four
  frozen conditions hold with room.
- **The fill fraction (0.9986) is high partly by construction** (any taker trade through the order's price fills the
  rest at that moment) **and partly by selection** (below, item 1). Against the taker route, a Gate move after the
  fill touches both routes alike and cancels; the cost of being filled when the price moves against the order shows
  in the Binance hedge's move (the common part) and in the chase of any unfilled share at 60 minutes.

## What follows (frozen in the PREREG)
- The measured maker pair cost becomes C14's execution cost for any later real C14 (R390's binance+gate book). R390's
  paper verdict and `lab.gate.go_real()` still decide, and real money stays the owner's act.

## What it means beyond C14 (my reading; decides nothing)
- **For the carry family, the thin leg's cost is leaning binding** (shown-book snapshots, not fills:
  `book_costs_v1/FINDINGS.md:57-58`; one Kraken snapshot: `xfund_eea_v1/FINDINGS.md:74`). Measured taker costs: KuCoin 79-104 bp a side at $5k
  (`experiments/book_costs_v1/FINDINGS.md:53`); Kraken 15-20 bp with fees at $1k (`experiments/xfund_eea_v1/FINDINGS.md:84-85`).
  A resting order on the thin leg is the lever this lane measured, on Gate only. Kraken's own passive-entry
  measurement is R513/R514, read on its own dates.
- **For refresh queue Q5** (cost-killed nulls): the cells the lane scan named (`docs/reviews/lane_scan_20261117.md`
  §4: pivot fade, positioning impulse, round-number fade) trade Binance's top-50 USD-M perps (their PREREGs' "top-50
  perps"; the research panel loads `data/klines_1h`, `lab/panel.py:75-81`), not Gate's thin books. Whether a maker
  route helps there is untested; this measurement does not answer it. Q5 stays parked until a liquid-venue maker
  measurement exists.

## What could invalidate it
1. **Paper fills.** Fills are inferred from public tapes: the queue ahead is taken as displayed at placement, and the
   order is assumed to sit one tick inside, first in its queue. Latency between the book read and a real order is not
   modelled (PREREG). Real fills would come later or not at all on fast moves, which makes this optimistic.
2. **Cancellations ahead are not credited** (PREREG), so fills are slower than reality. Slower fills move shares
   into the chase term, priced at the t0 walk and a later Gate mid; the sign of the net effect is not measured.
3. **The maker fee** is 2 bp in the decided figure. The listed-rate figure (+109.9 bp) assumes Gate's listed maker
   rate, a rebate in practice, which an ordinary account may not receive (`gatemaker_v1/FINDINGS.md:66-67`).
   At 4 bp the saving is +104.9 bp.
4. **One venue, R390's 33 contracts, 15 days,** from 2026-11-16 to 2026-11-30. The saving rests on Gate's thin books
   and may not hold on another venue or in another month.
5. **The final tick was dispatched by hand,** about 3 hours after the window closed, and the scheduled ticks before it
   were mostly dropped by GitHub. Settlement uses the tapes over [t0 − 300 s, t0 + 3,900 s], which do not depend on
   when the tick runs, as long as the venues still serve them.
6. **Validity selects filled orders (the largest optimistic bias).** About 1,900 to 3,800 primary $5k orders were
   placed (two per contract and tick; 7,596 orders in all at four to eight a contract-tick), and 1,451 rows are valid.
   An unfilled order needs a Gate mid at t0 + 60 minutes for its chase; on a quiet contract that mid is often
   missing, and the row turns invalid. The unfilled orders are the costly ones, so excluding them raises the mean
   saving, which also explains the fill fraction near 1. Its size needs the invalid rows by reason (journal; below).
7. **One interim field was seen before this reading** (t 7.203, from the 11-30 16:14 status; `DEVIATIONS.md`). It
   changed nothing in the rule or the data.

## Corrections after the room's critic (`docs/reviews/room_20261201/critic_r498.md`; checked by me in the code)
- **The critic's E1 is not adopted, but its sentence was right to object to.** Mark both routes at any later time T:
  the Gate and Binance prices at T enter both with the same sign and cancel, so the routes differ only by their entry
  prices: `gate_part + hedge_part + chase_part` (`scripts/forward_gatefill.py:234-245`). A Gate-only move after a fill
  therefore does not belong in the saving. The FINDINGS sentence is rewritten to say this.
- **The critic's U2 points at the largest optimistic bias, now item 7 above:** validity selects filled orders.
- **E2, E4, E5 and U5 accepted** (wording, the rebate, fill times not computed, the sign of the cancellation effect).
  **E3 not adopted:** the cells trade Binance's top-50 perps (`lab/panel.py:75-81`); its point that the transfer is
  untested is kept.
- **U1, U3 and U4 need the journal's rows** (the inside-order share, the per-leg split, a day-level clustering); added
  to the list below.

## Not computed in this session
- The PREREG's "reported beside" items that need the journal's rows: the $1k size, touch-only placement, the
  15-minute horizon, per-contract figures, fill times (`first_fill_s`, `full_fill_s`), and C14's net re-priced at the
  measured pair cost.
- From the room's critic: invalid rows by reason and the placed primary count; the share of inside orders; the
  Gate-leg and Binance-leg split of both route costs; the t clustered by day. This session's tooling refused
  reads of `journal/` files other than the final status, so they are left for the lane's script in a later session.
