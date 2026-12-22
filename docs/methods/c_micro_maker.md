# Dossier: passive (maker) execution at latency, and cross-venue leads, for Track C (M1000-M1002)

Written 2026-12-21 before the freezes of R700, R701 and R702 (FEAT-002). No statistic of the Track C market data had
been computed when this was written. Status labels: **read** = copied from the primary record named; **from the
literature, not re-read today** = a standard definition I state from the cited work without having its full text open
in this session (the abstracts were re-read: arXiv 1512.03492 and 1011.6402, 2026-12-21).

## 1. Definitions from the primary literature
- **Adverse selection and the spread (Glosten and Milgrom 1985, J. Financial Economics 14(1)).** A dealer who quotes
  to anyone trades with informed traders at a loss and with uninformed ones at a gain, so the bid-ask spread is set to
  cover the expected loss to the informed. For a resting order, the spread captured is paid back by the move that
  follows informed fills. From the literature, not re-read today.
- **Effective and realized spread (the market-quality convention, e.g. Bessembinder 2003, J. Financial and
  Quantitative Analysis 38(4); SEC Rule 605 uses the same split).** For a trade at price P with aggressor sign D
  (+1 buy, -1 sell) and the prevailing mid M_t:
  - effective half-spread = D (P - M_t) / M_t;
  - realized half-spread at horizon Δ = D (P - M_{t+Δ}) / M_t, which is what the resting side keeps;
  - price impact = effective - realized = D (M_{t+Δ} - M_t) / M_t, the adverse selection.
  A maker's per-fill markout in these lanes is the realized half-spread from the maker's side, net of the maker fee.
  From the literature, not re-read today.
- **Order-flow imbalance (Cont, Kukanov and Stoikov 2014, J. Financial Econometrics 12(1): 47-88, arXiv 1011.6402,
  abstract read).** "Over short time intervals, price changes are mainly driven by the order flow imbalance, defined
  as the imbalance between supply and demand at the best bid and ask prices ... a linear relation between order flow
  imbalance and price changes, with a slope inversely proportional to the market depth." Per book event n:
  e_n = 1{Pb_n >= Pb_{n-1}} qb_n - 1{Pb_n <= Pb_{n-1}} qb_{n-1} - 1{Pa_n <= Pa_{n-1}} qa_n + 1{Pa_n >= Pa_{n-1}} qa_{n-1};
  the lab's implementation is `lab/tape.py:26` (used by R534).
- **Queue imbalance (Gould and Bonart 2016, "Queue imbalance as a one-tick-ahead price predictor in a limit order
  book", Market Microstructure and Liquidity 2(2), arXiv 1512.03492, abstract read).** I = (Vb - Va) / (Vb + Va), from
  the best-bid and best-ask queue sizes; a logistic regression of the direction of the next mid move on I gives "a
  considerable improvement in binary and probabilistic classification for large-tick stocks, and ... a moderate
  improvement ... for small-tick stocks." In this track the gate uses the same quantity rescaled to [0, 1]:
  QI = Vb / (Vb + Va) (QI = (1 + I) / 2), so QI >= 0.6 is I >= 0.2 and QI >= 0.75 is I >= 0.5.
- **Market making with inventory and adverse selection (Cartea, Jaimungal and Penalva 2015, Algorithmic and
  High-Frequency Trading, Cambridge UP, ch. 10 "Market Making"; Avellaneda and Stoikov 2008, Quantitative Finance
  8(3)).** The maker chooses depths δ± around the mid; fills arrive at a rate that falls with depth; the value
  function trades the spread earned against inventory risk and, in the adverse-selection extension, against the
  drift that follows order flow. The practical reading: a maker earns when it quotes the side the short-term signal
  favours and steps back from the side it does not. From the literature, not re-read today.
- **Fills of a resting order.** A limit order at the touch joins the back of its price level. It is filled only if
  the queue ahead of it is consumed. Two observable bounds:
  - **strict trade-through** (lower bound on fills, upper on fill quality): a public trade at a price strictly worse
    than the limit (below a buy limit, above a sell limit) while the order is live proves the level was consumed.
    This is the rule the lab adopted after R545 (`experiments/maker_exec_v1/FINDINGS.md:67`: "the failure is the
    candle open, not the touch rule. R513 used strict-through fills").
  - **queue depletion** (closer to a real order): the queue ahead is the displayed size at the limit when the order
    becomes live; the order fills when the volume traded at the limit price after that exceeds the queue ahead plus
    its own size. Cancels from the queue ahead would move the order up; assuming every cancel comes from behind is
    the conservative case.
  - **any print at the touch** (upper bound on fills): R497's rule (`experiments/gatemaker_v1/FINDINGS.md:6`),
    which ignores the queue; not used for any decision here.

## 2. What the lab already measured (each checked on its page)
- R534 `experiments/hft_ofi_v1/FINDINGS.md:10-11`: the next-second move after the top OFI decile is +0.181 / +0.212 bp
  on Binance BTCUSDT / ETHUSDT (7 days, 2026-10-28..11-05), against a 5 bp taker fee; the correction at line 48:
  "A maker design stays open; it needs fills, queue position and adverse selection measured".
- R431 `experiments/rawlead_v1/FINDINGS.md:52`: Binance USDT-to-USDC catch-ups are "almost instant. Median 7 ms";
  line 60: "Takers on USDC are informed on average. The aggressor's markout against the mid is +0.55 bp at 1 s".
- R348 `experiments/tapelag_lighter_v2/FINDINGS.md:9`: "Lighter's makers close the gap with Binance within a
  second. The 300 ms taker delay on its zero-fee accounts protects them as designed"; not tested (line 74):
  "Making instead of taking. A Standard account's cancels also wait 300 ms".
- R497 `experiments/gatemaker_v1/FINDINGS.md:30-33`: Gate 5 s markout of a touch fill +0.17 bp (> $5M band) to
  +8.23 bp (< $50k band), with every print at the touch counted as a fill (the optimistic rule).
- R545 `experiments/maker_exec_v1/FINDINGS.md:51`: 94-98% of R513's candle fills had no execution through the
  limit after the order.
- Family ledger `docs/reviews/family_ledger.md:26`: micro open questions "Does a zero-fee venue change it (Lighter), or
  a cross-venue lead (Binance OFI into Hyperliquid)?".

## 3. Fees and latency used (copied from `docs/provenance/c_fee_records.json`, read 2026-12-21)
| Venue | Maker bp | Taker bp | Status |
|---|---|---|---|
| Binance USD-M VIP0 | 2.0 | 5.0 | assumed (fee page not readable from this host) |
| Bybit VIP0 perps | 2.0 | 5.5 | read |
| OKX swap | 2.0 | 5.0 | assumed |
| Hyperliquid tier 0 | 1.5 | 4.5 | read |
| Lighter Standard | 0 | 0 | read; taker and cancel/modify delayed 300 ms, maker 0 ms |
| MEXC USDT-M, API | 6 | 8 | `docs/VENUE_STRUCTURE.md:44` (API schedule since 2026-06-01); the contract field reads 0 maker |

Receive age on this machine (FEAT-001 smoke, `docs/provenance/c_live_smoke.json`), p50: Binance bookTicker 74 ms,
Lighter 73 ms, MEXC 81 ms, Hyperliquid 328 ms; these include the host clock offset, which is not measured.

## 4. The ladder, and the rung each lane climbs
| Rung | What is measured | Lab status before Track C | Track C lane |
|---|---|---|---|
| 0 | taker on a short-horizon signal | closed (R534, R431, R348) | R701 form (a) re-tests it cross-venue with latency |
| 1 | maker, any print at the touch fills | R497 (optimistic) | none (not used) |
| 2 | maker, strict trade-through fills, at latency L, adverse selection by markout | not measured on a liquid perp | **R700** (Binance, history), **R702** (Lighter/MEXC, live) |
| 3 | maker with displayed queue ahead (queue depletion), calibrated against an L2 FIFO book | not measured | **R700** secondary fill rule + Bybit ob500 calibration |
| 4 | cross-venue information as a quote gate, or as a hedge | not measured | **R701** form (b), **R702** form (b) |
| 5 | forward paper on unseen live data | n/a | any PASS above |
| 6 | a real resting order with its queue | the owner's act | none |

## 5. What these lanes cannot show
- A real order's queue position, its rejection (post-only orders that would cross), rate limits and the order
  gateway's own latency. Strict trade-through is a lower bound on fills and an upper bound on fill quality; the
  queue-depletion rule sits between it and the optimistic touch rule.
- Inventory: per-fill markouts treat each fill as if its inventory were offset at its markout; a running book's
  inventory risk, funding and margin are not modelled.
- Historical availability uses venue event time + L, which understates a real actor's latency (it ignores the receive
  path, about 75 ms p50 here, and the order path).
