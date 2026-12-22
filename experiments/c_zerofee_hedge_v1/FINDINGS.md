# FINDINGS: c_zerofee_hedge_v1 (R702)

**Verdict: NULL.** No cell was eligible in discovery, so nothing was selected, and there is no PASS. BELOW_MAKER_COST
needs a selected MEXC cell, and there is none; the MEXC fee-0 column is negative anyway. The lane is not
INSUFFICIENT: there are 4.048 usable recorded hours (the PREREG needs 4) and every cell has at least 473 discovery
fills (it needs 40). All 12 cells lose before any fee in discovery, and all 12 lose again in the holdout. The holdout
was read once, after the selection was committed. With nothing selected, it describes and does not decide.

A passive touch quote on Lighter (zero fee) or MEXC (6 bp API maker fee) is filled only by a trade strictly through
its limit. By the time that trade arrives, the venue mid is already 1.9 bp (Lighter) or 2.6 bp (MEXC) past the limit
(markout at t_f). The markout is −2.1 to −3.8 bp at 30-120 s. The quoted half-spread is 1.26 bp on Lighter and 0.86 bp
on MEXC (medians at the decision grid). The zero fee does not help: the Lighter unhedged cells pay no fee and still
lose 1.9-3.7 bp per fill. The Binance hedge adds its 5 bp taker fee and a 0.6-0.8 bp half-spread. Hedging sooner does
not help either, because the loss is already there at the fill.

The sample is 4.048 recorded hours of one week: 2026-12-21 20:19-23:33Z and 2026-12-22 04:06-05:04Z, one evening
and one early morning. The power is limited. Any PASS would have gone to forward paper before any claim; there is none.

- **Registry row:** R702 (12 trials), registry/rounds.csv:344. It was appended at registration and reads
  REGISTERED / PENDING. Rows are never edited, so the verdict is recorded here and in one line appended to
  `docs/reviews/room_20261125/label_caveats.md`. Program trials: 9,786,486 including R700-R702
  (`lab.registry.program_trials('registry/rounds.csv')`, 2026-12-22). This is bookkeeping, not a count of
  independent tests.
- **Reproduce:** PREREG sha `a45fdf29dedb9b8d987c9b445e9f6ebb0897e7dba8e0b8ed9b7c141a5b568cd2`.
  - The implementation is `scripts/c_impl_zerofee.py` (sha `f95305e4…`) and `tests/test_c_impl_zerofee.py` (sha
    `a42e2d2c…`). They were locked in `IMPL.sha256` at commit 280d241f0, before any statistic.
  - Discovery ran at 280d241f0 (2026-12-22 12:22Z). `results/selection.json` was committed in c1e763fdf before the
    holdout was read.
  - Phase 2 ran once at c1e763fdf (12:23Z, log `data/c_logs/r702_run.log`).
  - The command was `python scripts/c_run_zerofee.py run`, twice. Each run checked all 92 status-ok files against
    `docs/provenance/c_live.json` (sha256).
- **Outputs in `results/`:**
  - `discovery_cells.csv` and `holdout_cells.csv`: the 12 cells;
  - `*_detail.json`: counts, the breakdown by symbol and by core/thin group, the markout decay, capacity, the book
    quality and the unit check;
  - `selection.json` and `verdict.json`.
- **Not computed:** the PREREG's secondary Binance-to-follower lead-lag curve. It is reported, not gated, and cannot
  change the verdict.

## Book quality before any statistic (PREREG pre-mortem 2)
`book_quality.json` holds counts only and was computed before the lock (the run detail repeats them per half).
- **Lighter order_book:** 154 snapshots and 939,692 updates in 14 sessions.
  - There are **0 nonce-chain breaks** (every update's begin_nonce equals the previous nonce).
  - There are **0 crossed or locked states** and 0 empty sides.
  - The PREREG rule (a crossed book is undefined, no decision) is applied, but it never fires. A chain break would
    also make the book undefined until the next snapshot (READING in the implementation); there were none.
  - 30 of 15,125 decision-grid times have a book older than 10 s (1000PEPE 26, AVAX 3, LINK 1). Those times get no
    decision.
- **Cross-check against Lighter's own ticker channel:** the rebuilt best bid and ask equal the ticker's at the same or
  an earlier nonce for 2-56% of ticker messages, depending on the market. They match within the next 3 book messages
  for 49-91%. That count and the gap below come from 2 of the 14 chunks' files (20-4 and 04-58). The order_book
channel arrives every 50-200 ms (median gap), while the ticker updates on every change.
  So the mismatch is lag, not desync: no state is crossed and no chain breaks. The lag makes our book view up to
  about 0.1-0.2 s staler than the ticker. That is pessimistic for the maker (pre-mortem 1) and is not corrected.
- **MEXC depth.full:** every push is a full top-20 snapshot. There are 0 crossed and 0 stale states at the 19,152
  grid times.
- **Units:** the median venue mid over the Binance mid is 0.9987-1.0005 on all 25 pairs. MEXC PEPE_USDT is scaled
  by 1/1000 against 1000PEPEUSDT (READING 7).

## Gross, costs and net at 1x/2x/3x, bp per fill
- The cost at multiple k is k x fee + (k − 1) x 0.5 bp.
- The fee is the maker fee (Lighter 0, MEXC 6.0) plus 5.0 for the Binance taker hedge.
- t is the mean over its standard error, clustered by the UTC hour of t_f (CR1). Discovery has 3 hours (20, 21, 22)
  and the holdout 4 (22, 23, 04, 05).

| Cell | Disc fills | Gross | Fee 1x | t 1x | Net 1x / 2x / 3x | Hold fills | Gross | t 1x | Net 1x / 2x / 3x |
|---|---|---|---|---|---|---|---|---|---|
| lighter unhedged H 5 s | 1,350 | −2.27 | 0 | −4.06 | −2.27 / −2.77 / −3.27 | 1,164 | −1.94 | −58.8 | −1.94 / −2.44 / −2.94 |
| lighter unhedged H 30 s | 922 | −2.61 | 0 | −4.08 | −2.61 / −3.11 / −3.61 | 810 | −2.34 | −58.6 | −2.34 / −2.84 / −3.34 |
| lighter unhedged H 120 s | 473 | −3.67 | 0 | −3.72 | −3.67 / −4.17 / −4.67 | 430 | −3.02 | −9.26 | −3.02 / −3.52 / −4.02 |
| lighter hedged L 1 s | 1,426 | −2.75 | 5 | −20.1 | −7.75 / −13.25 / −18.75 | 1,231 | −2.41 | −86.5 | −7.41 / −12.91 / −18.41 |
| lighter hedged L 2 s | 1,409 | −2.76 | 5 | −20.9 | −7.76 / −13.26 / −18.76 | 1,215 | −2.40 | −89.4 | −7.40 / −12.90 / −18.40 |
| lighter hedged L 5 s | 1,350 | −2.91 | 5 | −13.8 | −7.91 / −13.41 / −18.91 | 1,164 | −2.50 | −494 | −7.50 / −13.00 / −18.50 |
| mexc unhedged H 5 s | 3,848 | −2.90 | 6 | −35.7 | −8.90 / −15.40 / −21.90 | 3,726 | −3.24 | −55.0 | −9.24 / −15.74 / −22.24 |
| mexc unhedged H 30 s | 2,431 | −2.96 | 6 | −52.8 | −8.96 / −15.46 / −21.96 | 2,359 | −3.49 | −41.5 | −9.49 / −15.99 / −22.49 |
| mexc unhedged H 120 s | 1,025 | −3.36 | 6 | −25.0 | −9.36 / −15.86 / −22.36 | 1,006 | −4.11 | −23.9 | −10.11 / −16.61 / −23.11 |
| mexc hedged L 1 s | 4,272 | −3.61 | 11 | −63.7 | −14.61 / −26.11 / −37.61 | 4,080 | −3.94 | −80.1 | −14.94 / −26.44 / −37.94 |
| mexc hedged L 2 s | 4,170 | −3.63 | 11 | −71.2 | −14.63 / −26.13 / −37.63 | 4,009 | −3.92 | −84.8 | −14.92 / −26.42 / −37.92 |
| mexc hedged L 5 s | 3,847 | −3.65 | 11 | −65.6 | −14.65 / −26.15 / −37.65 | 3,726 | −3.98 | −75.0 | −14.98 / −26.48 / −37.98 |

- **Hour clusters:** with 3-4 clusters, CR1 t is fragile. When the hour means are nearly equal it blows up (−494).
  The sign does not depend on it: every hour's mean is negative in each of the 4 cells checked by hour (Lighter
  unhedged H 30 s and hedged L 1 s, MEXC unhedged H 30 s and hedged L 1 s), in both halves. For example, the Lighter
  hedged L 1 s gross is −3.57 / −2.40 / −2.35 in discovery hours 20 / 21 / 22, and −2.33 / −2.30 / −2.58 / −2.19 in
  holdout hours 22 / 23 / 04 / 05.
- **MEXC fee-0 diagnostic** (maker 0; a hedged cell keeps the Binance 5 bp): net 1x is −2.9 to −3.4 unhedged and
  −8.6 to −8.7 hedged in discovery, and −3.2 to −4.1 and −8.9 to −9.0 in the holdout. The spread does not pay even
  before the API fee.
- **Taker exit at H (diagnostic):** selling at the touch instead of the mid is about 1 bp worse. Gross is −3.0 to
  −4.9 on Lighter and −3.8 to −5.1 on MEXC.
- **Against cash:** every cell loses before fees, so no fee level or leverage beats the 3-month T-bill (about
  1.13 bp/day) or the stake's bar (1.52 bp/day, `docs/reviews/yields_20261203.md`).

## Markout decay (every filled entry, no busy rule; mean bp, D x (mid(t_f + H) − P) / P)
| Venue, half | Filled entries | at t_f | 1 s | 2 s | 5 s | 10 s | 30 s | 60 s | 120 s | hedged L 1 / 2 / 5 s (gross) |
|---|---|---|---|---|---|---|---|---|---|---|
| Lighter, discovery | 1,891 | −1.95 | −2.38 | −2.41 | −2.46 | −2.50 | −2.70 | −2.91 | −3.24 | −2.98 / −2.96 / −3.09 |
| Lighter, holdout | 1,566 | −1.93 | −2.12 | −2.11 | −2.12 | −2.16 | −2.43 | −2.57 | −2.09 | −2.60 / −2.58 / −2.66 |
| MEXC, discovery | 6,788 | −2.54 | −2.96 | −2.95 | −2.95 | −2.99 | −3.17 | −3.28 | −3.83 | −3.74 / −3.75 / −3.75 |
| MEXC, holdout | 6,685 | −2.65 | −3.00 | −3.01 | −3.07 | −3.14 | −3.14 | −3.19 | −2.92 | −3.85 / −3.84 / −3.87 |

Most of the loss is already there when the fill prints. A strict trade-through fill needs the market to trade
through the limit, so the mid has already passed it. After that the markout drifts a further 0.2-1.3 bp against the
maker by 60-120 s. The holdout claws back 0.3-0.5 bp between 60 and 120 s, but no horizon gets back to the fill-time
level.

## Hedge cost (hedged cells; mean bp per fill; parts sum to the gross)
| Venue, half | Instant edge vs basis-adjusted Binance mid at t_f | Binance move over L | Binance half-spread | Taker fee | Hedged net 1x |
|---|---|---|---|---|---|
| Lighter, discovery (L 1/2/5) | −1.94 / −1.93 / −1.95 | −0.20 / −0.21 / −0.35 | −0.61 / −0.61 / −0.62 | −5.0 | −7.75 / −7.76 / −7.91 |
| Lighter, holdout | −1.73 / −1.72 / −1.78 | −0.10 / −0.09 / −0.12 | −0.59 / −0.59 / −0.59 | −5.0 | −7.41 / −7.40 / −7.50 |
| MEXC, discovery | −2.80 / −2.82 / −2.81 | −0.07 / −0.08 / −0.10 | −0.74 / −0.73 / −0.74 | −5.0 (+6.0 maker) | −14.61 / −14.63 / −14.65 |
| MEXC, holdout | −3.17 / −3.18 / −3.20 | −0.00 / +0.02 / −0.01 | −0.76 / −0.77 / −0.77 | −5.0 (+6.0 maker) | −14.94 / −14.92 / −14.98 |

The hedge costs 5.6-5.8 bp per fill: the 5.0 bp taker fee (assumed) plus the Binance half-spread. Over L = 1-5 s,
Binance moves only −0.35 to +0.02 bp. The leg is lost on the venue at the fill, before any hedge.

## Reading against R700
- **R700** (`experiments/c_maker_lat_v1/FINDINGS.md`): a Binance USD-M touch quote was adversely selected by
  1.35-1.39 bp at 1 s, against a half-spread of 0.2-0.8 bp (half a tick).
- **R702** measures the same mechanism on the two zero or near-zero-fee venues.
  - The 1 s markout is −2.1 to −2.4 bp on Lighter and −3.0 on MEXC.
  - The quoted half-spread is 1.26 bp on Lighter (median; SOL 0.26, OP 3.42) and 0.86 bp on MEXC.
  - So the wider spread is more than eaten by a larger adverse move.
- **Lighter's 300 ms taker delay** was the one barrier in reach that might work against adverse selection. It does
  not protect a Standard maker whose own cancel also waits 0.55 s. The selection happens before the print, and the
  thin names lose more:
  - MEXC hedged L 1 s gross: thin −4.7 / −5.3 bp, core −2.8 / −2.9 (discovery / holdout);
  - by symbol, MEXC hedged L 1 s in the holdout: JELLYJELLY −9.6 and POWER −7.8 bp.
- **All three venues lose before fees.** The strict-trade-through maker loses at Binance, Lighter and MEXC, with
  fees of 0 to 6 bp. This closes the "does a zero-fee venue change it (Lighter)" question in the family ledger
  (`docs/reviews/family_ledger.md:26`) for this fill rule and this machine's latency.

## Counts (discovery / holdout)
| Cell | Acted | Rejected (would cross) | Unfilled | Filled | Excluded: coverage | Excluded: outcome or basis |
|---|---|---|---|---|---|---|
| lighter unhedged H 5 s | 10,234 / 9,893 | 110 / 103 | 8,757 / 8,614 | 1,365 / 1,176 | 15 / 12 | 0 / 0 |
| lighter hedged L 1 s | 10,545 / 10,190 | 112 / 108 | 9,000 / 8,845 | 1,432 / 1,237 | 6 / 6 | 0 / 0 |
| mexc unhedged H 30 s | 7,258 / 7,279 | 145 / 154 | 4,581 / 4,662 | 2,532 / 2,463 | 101 / 104 | 0 / 0 |
| mexc hedged L 1 s | 12,046 / 11,821 | 237 / 231 | 7,505 / 7,482 | 4,304 / 4,108 | 32 / 26 | 0 / 2 |

Every cell is in `results/*_cells.csv`. The Lighter book was undefined (older than 10 s) at 17 market-grid times in
discovery and 13 in the holdout (34 and 26 per-side decisions, so no decision there). It was undefined at 0 MEXC
grid times.

Capacity: the touch held at least the 1,000 USDT order on 43-45% of placed Lighter orders and 74-75% of MEXC orders.
The whole-order fill at the limit is optimistic for size on the rest.

## READINGs, process notes and what was not checked
- **READINGs:** the PREREG leaves 11 details open, and the implementation docstring fixes them before any statistic.
  These are:
  - the cancel trigger (a strictly better same-side touch, as R700);
  - rejection at the live start;
  - the busy rule;
  - coverage per cell, with h = H or L;
  - the split cutting every interval, so that no fill window reads seconds of both halves;
  - outcome staleness;
  - the 1/1000 PEPE unit;
  - live trades only, de-duplicated;
  - hour clusters on t_f;
  - the verdict reading for fee-0;
  - the diagnostics.
- **Bug fixed before the lock:** a counts-only plumbing run showed Lighter and MEXC cells with identical counts.
  `simulate()` was scoring every venue's fills in all 12 cells. It was fixed, and `test_venues_do_not_mix` was added,
  before `lock-impl`; no statistic had been computed.
- **Tests:** `tests/test_c_impl_zerofee.py` has 25 hand-computed cases. They cover:
  - the fill rule;
  - the 0.55 s Lighter cancel exposure;
  - rejection, staleness and the busy rule;
  - the hedge and basis_ref signs, with a control that fails when D or the basis sign is flipped (checked by
    mutation: 2 of 2 tests fail);
  - the 0.5 bp friction term;
  - CR1 t on a 4-point fixture;
  - coverage, the Lighter rebuild, the selection and the verdict words.
- **Not checked:**
  - At-price (queue) fills are not modelled; the PREREG's rule is strict trade-through only.
  - The Binance taker fee of 5.0 bp is assumed.
  - The Lighter book's 50-200 ms batching lag against the ticker is reported, not corrected.
  - No second venue source was compared beyond Lighter's own ticker and the cross-venue unit check.
  - The secondary lead-lag curve was not computed.
- **Forecast:** the PREREG put P(NULL) at 0.75 and P(PASS) at 0.08. The result is NULL.
