# PREREG: nq_absorb_v1, absorption at key levels on NQ (reel 26), one week of CME top-of-book trades

Freeze with `lab.prereg.freeze()` before running anything. After that this file is never edited.

- **Registry id:** R558
- **Owner (single writer):** Claude (session claude/yo-9a1k5w)
- **Date registered (UTC):** 2026-12-15
- **Source of the question:** reel 26 (`docs/REELS_TRANSCRIPT.md`, "Reel 26: Dg2dT7dAQem"): a trader fades
  "absorption at key levels" on NQ from a footprint chart. The owner approved the data purchase on 2026-12-15 21:50
  ("Bah vasy stv", after my proposal to spend about 8 $ on one week of NQ trades and top of book).
- **Read before the freeze by a room critic** (`docs/reviews/room_20261215/critic_r558.md`): NOT READY on six
  blocking items (band count, costs at 1x/2x/3x, page rows, the refill wording, independence, the runner's hash);
  this version answers them, and the notes 7-18.
- **Label: a blind test on bought data.** Before this file, the data were read for structure, unconditional
  volatility, the spread, and event counts per knob cell (features only). No return conditional on an event has
  been computed. The counts are below in "Design steps taken before the freeze".

## 0. What the lab already knows (pages and rounds)
- **R349** (`minflow_v1`, crypto 1-minute bars, family micro): the absorption/exhaustion sub-family (M306) was NULL
  (sub-family reality check 0.80/1.00) (`registry/rounds.csv:157`). The lab's bar-based definition is
  `lab/orderflow.py:50` (`absorption`: |delta| ≥ k × trailing median and |return| ≤ m × trailing median).
- **R290** (`auction_v1`, family charts): value area, IB/OR, VWAP bands and naked POC against placebo anchors on
  crypto 1-minute bars, NULL (anchor p 0.36). HVN was not among its tested rules.
- **R386** (`atlas_tape_v1`): 303,520 seconds-to-minutes cells, 0 candidates (family-wise p 0.87); the count of
  cells passing was above placebo ("SIGNAL, not decisive") (`registry/rounds.csv:180`).
- **R534** (`hft_ofi_v1`): order-flow imbalance predicts the next second strongly (t 17-61) but the decided rows
  are about +0.2 bp after the top decile, against a 5 bp crypto taker fee (assumed).
- **`docs/AUCTION_AND_FLOW.md:121-124`:** "Absorption and exhaustion are stories told after the chart… The
  mechanical versions… have free knobs… so they must be tested as one family with multiplicity built in. A trader's
  favourite setting is not enough." This round reports a six-cell knob band beside its one primary cell.
- **Never tested in the lab:** an order-flow rule on a CME future; refills measured on a book that has icebergs by
  rule; HVN as a filter.
- **The field:** Frey and Sandås (CFR WP 09-06, 2009 draft; QJF 2017), Xetra DAX-30 stocks, January-March 2004,
  icebergs detected by depth refilling after the displayed depth is exhausted. Read in the scratch copy (not in the
  repo), Table V and its text:
  - "the mid-quote tends to increase over the next 30 trades, if there is an iceberg at the bid side at time t and
    conversely decrease, if there is an iceberg at the ask side". Spec A coefficients on the signed iceberg
    indicator: 0.71 / 0.78 / 1.45 bp (SE 0.06 / 0.10 / 0.15) for large / medium / small stocks.
  - The sign is not robust: specs B-D (adding executed and hidden volume) give 0.42, 0.43, 0.14 for large stocks and
    −0.12, −0.28, −0.57 for medium.
  - The same regression has the trade's own term, "Signed Trade" 1.80 / 2.54 / 3.19 bp, and an iceberg × signed size
    term of −0.16 / −0.16 / −0.29. For a market buy that hits an ask iceberg (spec A, large stocks, size s in average
    market orders) the predicted 30-trade mid move is −0.15 + 1.80 + 0.42 s − 0.71 − 0.16 s ≈ +0.94 + 0.26 s bp: a
    smaller continuation, not a reversal. That move is measured from the trade itself, so it includes the trade's
    own impact, which this round's entry (after a confirming second) excludes.
  - The authors read their evidence as liquidity, not information: "If the primary driver was information we would,
    on average, expect to observe a price movement in the direction of the iceberg orders regardless of how much of
    it was executed. Instead the observed pattern supports the view that it is the initially unknown latent
    liquidity demand".
  - So the field does not predict the reel's fade; at best it predicts a slower continuation after a hit iceberg.

## 1. The economic question
Does heavy aggressive volume that fails to move NQ past a price (a refilled level) predict a move back the other way
over the next 1 to 15 minutes, by more than a retail taker pays on MNQ, with 1 s of latency?

## 2. Mechanism (records)
- **CME display quantity (iceberg) orders.** CME Globex order qualifiers page (Client Systems Wiki, "Order
  Qualifiers", https://cmegroupclientsite.atlassian.net/wiki/spaces/EPICSANDBOX/pages/457218264/Order+Qualifiers,
  read in the browser 2026-12-15): "The display quantity specifies the given quantity of an order shown
  the market, replenishes the specified quantity when filled, and exposes the entire order to the market gradually
  until the entire order quantity is depleted… Each time the quantity of 10 instruments is filled, the next 10 enter
  the market as a new order at the bottom of the book."
- So a large passive order at L shows a small size and trades far more than it shows.
- **This round does not observe icebergs.** tbbo gives one snapshot of the size shown at L before each trade (median
  1 lot before a buy at the ask), not the order book between trades. "Volume traded at L at least REFILL_K = 3 times
  the largest of those snapshots" is a proxy for a refill: it can also be met by many small resting orders that
  arrive one after another. The proxy binds (a feature-only count by the critic: 181 events without it, 73 with it).
- **Who must trade, and why** (assumed): the iceberg's owner wants to sell (or buy) a block without showing it. If
  that owner is informed, or is a large hedger, the price leans away from the aggressors after the level holds.
  The aggressors are not forced; this is an information story, not a forced flow, so the barrier below is speed.
  The field's best study reads the same pattern as liquidity, not information (section 0), which argues against a
  fade.
- **Contract records** (CME contract specs pages, read in the browser 2026-12-15:
  https://www.cmegroup.com/markets/equities/nasdaq/e-mini-nasdaq-100.contractSpecs.html and
  https://www.cmegroup.com/markets/equities/nasdaq/micro-e-mini-nasdaq-100.contractSpecs.html): NQ "CONTRACT UNIT $20 x
  Nasdaq-100 Index", "0.25 index points = $5.00"; MNQ "CONTRACT UNIT $2 x Nasdaq-100 Index", "Outright: 0.25 index".

## 3. The barrier
None for the information itself: footprint charts are sold to retail. The barrier is speed. Market makers see the
same refills in microseconds and can lean their quotes before a 1 s retail order arrives. If the fade survives
1 s of latency at 1-15 minutes, it is either slow information or a risk premium for holding against the flow.

## 4. Fermi size and capacity
- **Cost of one round trip at the touch** (run, `data/databento/nq_tbbo`, before the freeze): the quoted spread
  before each NQ trade has mean 0.745 points, median 0.75, 12% of prints at one tick. At NQ ≈ 27,258 (median trade
  price) that is about 0.27 bp per round trip.
- **Fees** (pages read 2026-12-15 in the browser):
  - IBKR futures commissions, https://www.interactivebrokers.com/en/pricing/commissions-futures.php: "≤ 1,000 USD
    0.85/contract USD 0.85/contract" (tiered, fixed) for US futures; for "E-micro Futures… (MES, MNQ, …) … ≤ 1,000
    USD 0.25/contract USD 0.25/contract".
  - IBKR CME fee page, https://www.interactivebrokers.com/en/accounts/fees/CME.php ("Fees Charged to Offset CME
    (Electronic-Globex) Exchange and Regulatory Fees Paid by IBKR"): "E-mini Equity Futures BQX, ER2, NQ, … USD
    1.386"; "Micro E-Mini Futures Products MES, MNQ, M2K, VOLQ USD 0.353".
  - Neither page says whether clearing and NFA fees are inside these numbers (not checked). The 2x and 3x cost lines
    cover that, and an MNQ spread wider than NQ's.
  - Round trip in points: MNQ 2 × (0.25 + 0.353) / 2 = 0.603 points (0.22 bp); NQ 2 × (0.85 + 1.386) / 20 = 0.2236
    points (0.08 bp).
  - So a MNQ taker round trip costs about 0.27 + 0.22 = 0.49 bp. The decision uses MNQ fees at 1x; 2x and 3x
    (spread paid and fee both multiplied) are reported, and NQ fees at 1x.
- **Size if true** (assumed): 73 events in 4.5 trading days (five calendar days, the first from 12:00 UTC) is about
  16 a day. At 1 bp net per trade on one MNQ
  (notional about 27,258 × 2 = 54,516 $), a trade earns about 5.45 $ and a day about 87 $. One MNQ on 2,000 € is
  about 26x notional leverage; margin is not read (assumed about 2,000-3,500 $; the IBKR margin page needs a product
  search that was not done). The FINDINGS compares any yield with cash: 1.13 bp a day, 0.23 € a day on 2,000 €.
- **Capacity:** one to a few MNQ per trade is far below the displayed size; the binding limit is the owner's
  margin, not the market.

## 5. What we see that others do not
Nothing. The test can only say whether the public, retail version of the idea pays after costs and latency.

## 6. The cheapest decisive observation
One week of NQ trades with the quote before each trade (tbbo, Databento GLBX.MDP3, 5.969 $ quoted and paid). A
one-week test can reject the reel's size (several bp per trade) and can detect about 2 bp at 1 minute; it cannot see
the field's size (about 1 bp) reliably (power below).

## Data (sha256 pinned; the runner refuses on a mismatch)
| file | sha256 |
|---|---|
| data/databento/nq_tbbo/GLBX.MDP3_NQ.v.0_tbbo_2026-11-30T000000Z_2026-12-05T000000Z.csv.zst | 2b0ca19d4ae9af940fd42af14b9a98ae3cad45e26e51794faad33482cf16ea4c |
| scripts/run_nq_absorb.py | 3aa06aaea186f4c92f0b6bd814c8b23081240acbb78566e84348082a317e3bf2 |

- Provenance: `docs/provenance/nq_tbbo.json`; manifest `data/databento/nq_tbbo/manifest.csv` (quoted 5.969070 $,
  fetched 2026-12-15 21:51 UTC).
- Structure (run before the freeze): 2,861,268 trades, one instrument (NQZ6, id 261401), every action T. Side B
  (buy aggressor) prints at or above the ask, side A at or below the bid, in 100% of rows; 6 rows with side N are
  dropped. Times 2026-11-30 00:00:00 to 2026-12-04 21:59:59 UTC; no prints 22:00-23:00 UTC (the daily maintenance).
- Unconditional mid moves sampled each minute after the warm-up (run): SD 4.67 bp at 1 minute (RTH 5.95, overnight
  3.92), 10.49 bp at 5, 17.11 bp at 15 (RTH 20.10, overnight 15.50).

## Rules (code: `scripts/run_nq_absorb.py`)
- **Absorption at price L, window W seconds** (per aggressor side):
  1. Volume traded at L by that side over the trailing W seconds (seconds s−W+1…s) is at least q, the given
     percentile of that per-(price, second) volume over the whole week, both sides pooled. This floor uses the
     week's distribution: a look-ahead in the threshold only, disclosed; it uses no return. It is not a rule one
     could trade live; the live rung is a trailing percentile.
  2. That volume is at least REFILL_K = 3 times the largest size shown at L before any of those trades.
  3. Nothing traded beyond L in the window (for buyers absorbed at the ask: the window's highest print is L).
  4. The quote before the first trade of the next second with trades, at most MAX_GAP_S = 5 s later, has not crossed
     L (ask ≤ L after absorbed buyers; bid ≥ L after absorbed sellers).
- **Trade:** fade the absorbed side (short after absorbed buyers, long after absorbed sellers). Entry at the quote
  before the first trade at or after 1 s past the end of the confirming second (LAT_S = 1), as a taker: a short
  sells the bid, a long buys the ask. Exit at the quote before the first trade at or after entry + h minutes, at
  the other side of the touch. h ∈ {1, 5, 15}. A trade whose exit print is more than 60 s after its target time is
  dropped at that horizon (the daily halt), and so is a trade with a missing quote; n is reported per horizon.
- **Cooldown:** after an event, nothing on the same side for 15 minutes. Triggers before 2026-11-30 12:00 UTC are
  dropped (the profile's warm-up).
- **Key level:** a node of the trailing 12 h volume profile (trades before the trigger second), smoothed over ±2
  ticks, the largest smoothed level within ±8 ticks and at or above the 80th percentile of smoothed nonzero levels;
  an event is "at a key level" when L is within ±2 ticks of a node. A single raw peak makes a plateau of about five
  smoothed nodes, so the effective width is about ±4 ticks (±1 point) of the raw peak.
- **Returns:** gross = fade-signed mid move; net at k times the cost = gross − k × (gross − touch move) − k × fee,
  in bp of the entry mid (k = 1 is the touch move minus the fee).
- **Knob band (FAMILY):** (W, percentile) ∈ {(10, 99), (10, 99.5), (30, 99), (30, 99.5), (60, 99), (60, 99.5)}.

## Decision (fixed now)
- **Primary cell:** W 10 s, 99th percentile, all events, MNQ fees, horizons 1 and 15 minutes.
- **Pass at a horizon:** n ≥ 20, mean net (MNQ, 1x) ≥ 0.5 bp, net t ≥ 2.24 (one-sided 1.25%, Bonferroni over the
  two horizons), and the sign-flip p of the mean gross ≤ 0.0125 (20,000 random sign draws, seed 558). The t assumes
  independent events; the sign-flip test does not need equal variances (events cluster in busy minutes), only a
  symmetric null. The day-clustered SE (five clusters, so only descriptive) and the number of short-long pairs open
  at once are reported beside them.
- **PROMISING:** a horizon passes and at least 3 of the other 5 band cells (the primary excluded) have mean net > 0
  (MNQ, 1x, all events) at that horizon. **FRAGILE:** a horizon passes but fewer than 3 of those 5 agree. **NULL:**
  at both horizons mean net ≤ 0 or t < 1. **WEAK:** otherwise (including n < 20).
- PROMISING earns a forward paper test on new weeks (a new id), never money.
- **Secondary, reported, not decided:** at a key level vs off (gross and net, each with its SE); short vs long; RTH
  (14:30-20:59 UTC) vs overnight; 5 minutes; NQ fees.
- **The reel's size:** at 15 minutes, all events and at a key level, "reel size rejected" when the upper end of the
  two-sided 95% interval of the mean gross (mean + 1.96 SE, a one-sided 97.5% bound) is below 5 bp.
- Every number is read by day as well as in total (a one-week test is five days; the best day's share of the total
  is written in the FINDINGS).

## Design steps taken before the freeze (features only, no returns)
1. First draft: W 60 s, 99.9th percentile, and "the touch still at L" in the next second (ask = L). Count: 1 event in
   the week. Stage counts at W 60 s showed the binding condition was the hold.
2. Reading the rule, "ask = L" excluded the very rejections the fade wants (the quote moving away from L). It became
   "not crossed" (ask ≤ L, bid ≥ L).
3. Counts with that rule (run with `--count-only` on the final runner):

| W (s) | percentile | q (lots) | events | short | long |
|---|---|---|---|---|---|
| 10 | 99 | 19 | 73 | 40 | 33 |
| 10 | 99.5 | 24 | 51 | 27 | 24 |
| 30 | 99 | 28 | 32 | 18 | 14 |
| 30 | 99.5 | 36 | 25 | 14 | 11 |
| 60 | 99 | 37 | 21 | 12 | 9 |
| 60 | 99.5 | 47 | 12 | 6 | 6 |

4. The primary cell is the one with the most events (the most power), which also makes it the most permissive
   cell (the lowest floor, the shortest window); the other five are the band. A 99.9th percentile gives 2-10 events
   and is not in the band.

## Power (simulation calls the runner's own `decide`, n 73, MNQ cost 0.49 bp per round trip)
Random-walk returns with the unconditional SDs above (× 1.0, and × 1.3 because events cluster in busy minutes,
assumed); 1- and 15-minute returns correlated √(1/15); 4,000 draws; the band is set to agree, so this is the power of
the primary pass. Script: run from the session scratchpad, numbers here. After the critic, the pass also needs the
sign-flip p ≤ 0.0125; a re-simulation with that gate (1,500 draws, 4,000 flips each) gave the same table within ±0.03
(α 0.009 at SD × 1.0, 0.012 at × 1.3; 2.0 / 2.0 bp: 0.71 and 0.51).

| gross effect 1 min / 15 min (bp) | P(pass), SD × 1.0 | P(pass), SD × 1.3 |
|---|---|---|
| 0 / 0 | 0.009 | 0.009 |
| 1.0 / 1.0 | 0.117 | 0.094 |
| 1.5 / 1.5 | 0.371 | 0.233 |
| 2.0 / 2.0 | 0.709 | 0.475 |
| 2.0 / 5.0 | 0.805 | 0.597 |
| 3.0 / 8.0 | 0.998 | 0.961 |

- **Break-even:** a net of 0.5 bp needs about 1.0 bp of gross; the pass needs a net of 1.23-1.59 bp (t 2.24 at SE
  0.55-0.71 bp), so about 1.7-2.1 bp of gross at 1 minute, or about 5-6 bp at 15 minutes.
- **The reel-size line:** with SE about 2.0-2.6 bp at 15 minutes, 5 bp is rejected only if the mean gross is below
  about 0-1 bp; under a zero effect it is rejected with probability P(Z < 5/SE − 1.96) ≈ 0.48-0.71 for all events,
  and about 0.3-0.45 for the key-level subset (SE about 1.4 times larger).

## Forecast (Ioannidis; written before the run, into `registry/forecasts.csv` the same hour)
- Family micro: pass share 14% of decided tests (1 of 7, `scripts/base_rates.py`).
- My prior π that a gross fade of at least 2 bp at 1 minute (or 5 bp at 15) exists after 1 s on NQ: 0.05, below the
  base rate, because R349's absorption sub-family was NULL on crypto, the field's study predicts a slower
  continuation rather than a fade (section 0), and NQ is among the most contested books there are.
- P(PASS) = π × power + (1 − π) × α ≈ 0.05 × 0.6 + 0.95 × 0.009 ≈ 0.04. Under the base rate: 0.14 × 0.6 + 0.86 ×
  0.009 ≈ 0.09.
- **Why the cycle is worth it at 4%:** the data are bought; the reel names NQ, which the crypto tests could not
  answer; and it is the lab's first measurement of CME microstructure (spread, fees, refills), reusable for any later
  ES/NQ idea.
- F170: P(PASS, i.e. PROMISING or FRAGILE) = 0.04. F171: P(the reel's 5 bp at 15 minutes is rejected, all events) =
  0.6: the zero-effect range 0.48-0.71, weighted up a little because the field predicts a continuation (a negative
  fade) at least as often as a fade.

## Pre-mortem ("it failed because…")
1. One week is one regime; five days, and the best day can carry the total. The by-day table is read first.
2. tbbo shows the size quoted before each trade, not the peak shown (median 1 lot before a buy at the ask), so the
   refill test is loose. Mitigated only by the floor and the band; a refill measured on full depth (mbp-10, about
   128 $ a month) is the next rung.
3. One second is too slow: the information in a refill is gone in microseconds. That is what the test measures.
4. Events cluster in volatile minutes, so the SD is larger and the power about half (× 1.3 column).
5. "Key level" here is a volume-profile node; the trader's levels may differ (prior day high/low, round numbers).
   It is secondary for that reason.
6. A false pass: in a trending week, a fade can win on one side only. Shorts and longs are reported apart; a pass
   carried by one side is written as such.

## Blind zones (what the guards cannot see)
- **The t ≥ 2.24 gate:** false-pass rate about 0.9% (simulated with independent normal returns). With clustered,
  unequal variances the t alone would pass more often; the sign-flip gate holds its own level under those
  conditions given a symmetric null. It cannot see an effect under about 1 bp at 1 minute (power ≤ 0.12) and cannot
  see any effect that lives under 1 s.
- **The net bar (0.5 bp):** set on the MNQ touch; the MNQ book is not held, so its spread is assumed equal to NQ's.
- **The fill:** the quote before the next print, not the quote our order would meet at a random instant; queue and
  slippage on a 1-lot taker are assumed zero.
- **The band:** five cells correlated with the primary and each other (the smaller windows contain many of the larger
  windows' events); 3 of 5 agreeing is weak evidence of robustness, not independent replication.
- **The key-level split:** about half the events per side, so its SE is about 1.4 times the primary's; it cannot see an
  at-vs-off difference below about 2 bp at 1 minute.
- **Results it can never return:** a verdict on maker execution (resting at L), on other levels, on other weeks.

## Checks before the freeze
- Tests: `tests/test_run_nq_absorb.py`, 29 tests, hand-built tapes (detection, refill, the hold, the gap, the window
  edge, both sides, warm-up, cooldown, fills and fees, the halt, missing quotes, costs at 2x, the sign flip, the
  day-clustered SE, the band without the primary, the node and its floor, the decision, the hash cells).
- Mutation pass (L116): 29 single-line mutations of the runner on a scratch copy; the first pass left 4 alive (a long's
  window low, the node floor, the window edge, the shown size at another price); four tests were added. After the
  critic's fixes, 12 more mutations of the new lines; all 39 that still apply are killed.
- A room critic reads this file and the runner before the freeze.
