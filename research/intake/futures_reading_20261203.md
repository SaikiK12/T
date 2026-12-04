# Futures reading round, 2026-12-03: books, primary papers, and Databento mechanics

- **Asked by the owner (2026-12-03):** work, but mostly read books and many sources, learn how to act, and use the
  Databento access and other data to find the best edge. Objective: the best reproducible edge, not more idea volume.
- **Protocol:** `reading_protocol.md`. Seven bounded, non-overlapping readers: four futures/portfolio readers, one
  repo/data mapper, then three book-focused readers (expected returns, ML workflow, causal event design). Legal
  sources only: author-hosted, arXiv, publisher-free, official code and official docs. No piracy, paywall or login
  bypass, no credential file opened, no market download, no market statistic computed, no repository file edited by
  a reader. No whole book or corpus is claimed read; every scope below is a targeted read.
- **Status:** these are research inputs, not demonstrated alpha. The live queue is `registry/methods.csv`; a lane's
  result is in its own FINDINGS. Nothing here authorizes a run, a download or a real order.

## Questions

- **Q-FUT-1:** Which futures risk-premium mechanism is genuinely testable on the held CME settlements and is not
  already covered by R505/R506/R529?
- **Q-FUT-2:** Is there a robust intraday futures mechanism testable on held ES/CL/NG data?
- **Q-FUT-3:** What exact Databento/CME mechanics must a correct futures backtest respect?
- **Q-FUT-4:** Which portfolio-construction and validation choices turn weak signals into a better net book without
  manufacturing selection?
- **Q-FUT-5:** What do the expected-returns books say about the size, persistence and diversification of futures
  premia, and what does that imply for a $10k account?
- **Q-FUT-6:** Which ML research-workflow upgrades are missing from the lab?
- **Q-FUT-7:** Which causal event-study designs should replace or discipline the next event lane?

## Bottom line

1. **No clean, unused CME edge survived the reading.** Simple carry, carry12, 12-month momentum, additive combos,
   roll front-running, EIA lead-lag, ES last-hour momentum, BTC basis and cross-venue residuals are already tested
   and null/weak. The two non-duplicate candidates are low-prior: ES midday-only momentum (M568) and passive
   within-root calendar-spread term premia (M569).
2. **The best enhancement is portfolio construction, not another signal search.** Fixed forecast-level combination,
   position-level volatility targeting, a capacity gate and a 10% position buffer are implemented in
   `lab/forecast.py` (M570). They do not create alpha and may still return NULL.
3. **The strongest process upgrade is identity and event design.** A content-addressed
   run -> prediction -> backtest registry with frozen candidate sets, plus first-knowable event timestamps,
   untreated-fit counterfactuals and placebo inference. These attack the lab's actual failure modes: selection
   ambiguity, availability leakage and ad-hoc accounting.
4. **Two Databento loader hazards are real but their PnL impact is unmeasured.** `run_cmeterm_v3.py` rejects
   two-digit-year raw symbols with `raw_symbol[:-2] == root`, and its settlement selector ignores the documented
   final/actual/intraday flags. `data/` is absent in this checkout, so R505's 1,761 missing detail-days cannot be
   attributed or re-priced here. Fix in a new loader; never edit the frozen runner.
5. **The honest economic prior is lower than the literature headlines.** Single-sleeve Sharpe ratios are modest;
   the attractive ~1.2 carry Sharpe is a diversified, volatility-weighted, multi-asset-class result. A $10k account
   cannot reproduce that breadth, and contract granularity, costs and post-publication decay bind first.

## Repo/data map (read-only; no `data/` tree in this checkout)

| Path | Content | Scope | Users |
|---|---|---|---|
| `data/databento/cmelead` | GLBX.MDP3 `trades`, CL.v.0/NG.v.0, 385 s windows | 180 files, 6,001,857 bytes; 2026-03-30..10-22; $0.664862 | R370 |
| `data/databento/eia_probe` | GLBX.MDP3 `mbp-1`, CL.c.0 | 1 file, 2026-10-28 14:25-14:45 UTC; $0.0107 | R370 |
| `data/databento/es_1h` | GLBX.MDP3 `ohlcv-1h`, ES.v.0 | 34 data files, 1,923,753 bytes; 2010-06-06..2026-11-21 | R528, R532, R539 |
| `data/databento/cmecarry` | `statistics` + `bbo-1m`, BTC/ETH and MBT/MET | 125 files; BTC 2020-01..2026-10, ETH 2021-02..2026-10; $0.2452 | R501/R502 |
| `data/databento/cmeterm_v2` | `symbology.resolve` + `definition` | 13 roots, n.0/n.1/n.2, 67 quarterly snapshots; no settlements | R504/R505 |
| `data/databento/cmeterm_v3` | `statistics` reduced to settlements + follow-up definitions | 221 root-year pulls, 13 CSVs, 162,379 rows; 2010-06..2026-11; $2.78 | R505/R506 |
| `data/databento/opra_tsla` | OPRA.PILLAR `statistics` OI + definitions | TSLA options, 2026-11-13 only; no SPX | M446 |

**Do not retread:** EIA CME-to-Binance catch-up at >=0.5 s (R370); xyz perp vs US fund (R478); xyz perp vs rolled
NYMEX index (R480, active); Lighter perp vs continuous front (R481); xyz vs Lighter NATGAS (R482, active); CME
BTC/ETH basis vs Binance funding (R501/R502); the 13-root carry rule and its 432-variant grid plus 288 phase runs
(R505/R506); unconditional ES last-hour sign rules (R528); daily GEX conditioning on hourly ES (R539); commodity
index-roll front-running (R529); simple CME-reopen weekend fades (R432/R459/R464); CME-open cross-venue WTI
residuals (R434). M454 (Binance leads CME) remains the only untested direction in R370's data, behind R369 and
with sub-100 ms clock ambiguity. M447 (oracle re-anchoring at CME reopen) is a distinct held-recorder question but
has only a handful of weekends. M550 (carry regime gate) is feasible on held data but must be frozen before any
regime-conditioned book return is read.

## Q-FUT-1: futures risk premia

**Answer in five lines.** Carry is the expected convenience yield net of financing; basis and 12-month momentum
largely proxy the same inventory-scarcity state (return correlation about 0.85 in Gorton et al.). A smaller,
distinct term premium exists in within-commodity maturity spreads, but it is only about 0.5-2%/yr before two-leg
costs. Cross-asset diversification drives much of the published Sharpe and is unavailable in a 13-root book. Raw
carry, carry12, momentum, additive combo, frequencies, bands and cost gates are already covered by R505/R506;
the calendar-spread term premium is the one non-duplicate mechanism, queued as M569 with a low prior.

### Cards

- **Carry is observable convenience yield net of financing — published result.** Formula:
  \(C_t=(S_t-F_t)/F_t=(\delta_t-r_f)/(1+r_f-\delta_t)\), using synthetic spot and one-month futures; carry1-12 is the
  mean of 12 month-end carries; rank weights, monthly rebalance. Conditions: 24 commodities, Jan 1980-Sep 2012,
  GSCI rolls, fully collateralized excess returns; commodity carry 11.22%/yr (SR 0.60), carry1-12 12.69% (0.65),
  global inverse-vol carry 7.18% (1.20). Source: Koijen, Moskowitz, Pedersen & Vrugt, *Carry*,
  [CBS accepted manuscript](https://research-api.cbs.dk/ws/files/57294842/lasse_heje_pedersen_et_al_carry_acceptedmanuscript.pdf),
  pp.7-8, 12-13, 17, 22-25, 33; [NYU 2012 version](https://pages.stern.nyu.edu/~lpederse/papers/Carry.pdf),
  pp.1, 8, 11-12, 17-19, 21, 23. Use: R505/R506 already test the commodity version; cross-asset breadth is not held.
- **Inventory scarcity drives the premium; basis and momentum are proxies — published result.** Basis
  \(=\ln(F_1/F_2)\times365/(D_2-D_1)\); inventory signal \(I/I^*\) lagged one month, \(I^*\) = 12-month moving
  average; monthly high/low halves. Conditions: 31 commodities, 1971-2010. High-minus-low basis 10.64%/yr
  (t 3.92), full-sample-de-meaned basis 8.06% (t 2.73), 12-month futures momentum 11.94% (t 4.40), spot momentum
  11.88% (t 4.17); basis/momentum correlation 0.85; lagged hedging pressure has no predictive power. Source:
  Gorton, Hayashi & Rouwenhorst, *The Fundamentals of Commodity Futures Returns*,
  [Yale faculty PDF](https://spinup-000d1a-wp-offload-media.s3.amazonaws.com/faculty/wp-content/uploads/sites/20/2019/06/fundamentals_Jan2012_FINAL.pdf),
  pp.1-3, 12-14, 18-24, 26. Use: inventories/COT are not held; the de-meaned basis motivates a causal variant but
  not a new premium.
- **Spot and term premia are distinct; calendar spreads isolate term premia — published result.**
  \(E_t[r^{(1)}_{t+1}]=\pi_{s,t}\); \(E_t[r^{(k)}_{t+1}-r^{(1)}_{t+1}]=\pi^{(k)}_{y,t}\);
  \(y_t^{(n)}=(1/n)\ln(F_t^{(n)}/S_t)\). Conditions: 21 commodities, Mar 1986-Dec 2010, bimonthly, up to four
  maturities, four equal-weighted portfolios; nearest future proxies spot. Basis-sort spot premia -8% to -14%/yr;
  term premia +0.5% to +2%/yr, opposite sign; about 70% cross-sectional mean basis, 30% time-series deviations.
  Source: Szymanowska, de Roon, Nijman & van den Goorbergh, *An Anatomy of Commodity Futures Risk Premia*,
  [public manuscript](https://a.storyblok.com/f/331657/x/52c4b117cd/szymanowska_de_roon_nijman_van_den_goorbergh.pdf),
  pp.1, 3-17, 22, 27; orchestrator re-read pp.3-5 and 15-17. Use: **M569**, passive within-root calendar spreads;
  small gross premia and two-leg costs are the binding constraints.
- **Momentum and term structure are complementary but not independent — published result.** Roll
  \(=\ln(P_{near}/P_{distant})\times365/(N_{distant}-N_{near})\); TS1 buys top 20%, shorts bottom 20%; double sort
  takes roll-return terciles then momentum halves within extremes; monthly. Conditions: 37 commodities,
  Jan 1979-Jan 2007, daily closes, end-of-month and 15th rolls. Alphas: momentum 10.14%, term structure 12.66%,
  double sort 21.02%; net double-sort alpha 20.41% after 0.033% round-trip cost, turnover 9.05/yr; return
  correlation averages 31%. Source: Fuertes, Miffre & Rallis, *Tactical Allocation in Commodity Futures Markets*,
  [City Research Online](https://openaccess.city.ac.uk/id/eprint/6416/1/Fuertes_Miffre_Rallis_JBF2010(CRO).pdf),
  pp.1-5, 7-8, 11-15, 17-22, 43. Use: R506's additive combo uses the same ingredients; the sequential
  interaction is a variant, not a new premium.
- **Roll return is not automatically the ex-ante premium — legally free monograph.** Total return is approximately
  collateral + spot-price change + roll return; roll equals expected excess return only if spot and the
  constant-maturity curve are expected to remain unchanged. Conditions: S&P GSCI 1970-2009, 10%/yr total,
  3.8%/yr excess; in the 2000s spot gains of 10.4%/yr coincided with roll losses around 8%/yr; 2005-09 roll losses
  reached -8% to -25% annually. Source: Ilmanen, *Expected Returns on Major Asset Classes*,
  [CFA Institute Research Foundation](https://rpc.cfainstitute.org/sites/default/files/-/media/documents/book/rf-publication/2012/rf-v2012-n1-1-pdf.PDF),
  pp.124-132. Use: caution against equating carry with realized return; no new signal.
- **Broad-universe evidence survived 2005-2014 — post-publication working paper.** Equal-weighted risk premium
  3.67%/yr vs 5.23% in 1959-2004, difference insignificant (t -0.35); high-minus-low basis spread 10.41%/yr
  (t 3.28; SR 1.04) vs 9.2% in-sample; timing regression R2 2.4%. Conditions: 2005-2014, broad commodity universe;
  not a 13-root 2015-2026 result. Source: Bhardwaj, Gorton & Rouwenhorst, *Facts and Fantasies about Commodity
  Futures Ten Years Later*, [NBER w21243](https://www.nber.org/system/files/working_papers/w21243/w21243.pdf),
  pp.1-4, 9-12. Use: supports persistence in a broad universe through 2014, not a current 13-root edge.

## Q-FUT-2: intraday futures

**Answer in five lines.** No robust published intraday futures rule is testable as-is on the held data. The
futures-native mechanism is Baltussen et al.'s rest-of-day -> last-half-hour momentum, but its 15:30-16:00 New York
target is not present in ES.v.0 hourly bars. R528 already ran the nearest hourly proxies and failed. Gao et al. is
not purely equity-only (FTSE 100/Euro Stoxx 50 futures are added; S&P futures are similar in a footnote), but
crude/gold futures show no momentum. One distinct low-prior candidate is testable without new data: ES
10:00-15:00 midday-only momentum into the last hour (M568). Exact half-hour rules need minute bars.

### Cards

- **Hedging demand and market intraday momentum — published result.** rROD = Pc-30,t/Pc,t-1 - 1; rLH =
  Pc,t/Pc-30,t - 1; long LH if rROD > 0, short otherwise. ES cash hours 09:30-16:00 New York: signal previous
  16:00 -> 15:30, trade 15:30 -> 16:00. Conditions: 17 equity, 16 bond, 21 commodity and 8 currency futures,
  Dec 1974-May 2020, tick data; roll when next-contract daily tick volume exceeds current; no costs in tables,
  only a one-tick SPX net-Sharpe remark. Source: Baltussen, Da, Lammers & Martens,
  [Hedging demand and market intraday momentum](https://academicweb.nd.edu/~zda/intramom.pdf), pp.1-2, 4-6, 9-11, 16;
  orchestrator re-read pp.5-6 and 9-10. Use: exact rule untestable on hourly ES; motivates M568.
- **rM is the middle-of-day component — published result.** rM = Pc-60,t/Po+30,t - 1, i.e. 10:00-15:00 New York
  for ES; rSLH = Pc-30/Pc-60. Table 4 rM coefficients: equity 2.97 (t 4.54), commodity 0.85 (t 2.74). Table 5
  commodity rM: 2.08 (t 4.06) in 1974-1999, 0.34 (t 1.08) in 2000-2020; rROD remains 1.04 (t 2.86) in the later
  commodity sample. Conditions: pooled regressions, time/market-clustered SE; no costs. Same source, pp.6, 9-11;
  orchestrator verified the coefficients on p.10. Use: **M568**, one trial, low prior.
- **Market intraday momentum across ETFs and futures — published result.** First half-hour predicts last
  half-hour on SPY/10 ETFs and FTSE 100/Euro Stoxx 50 futures; S&P futures similar in a footnote; crude/gold
  futures and currencies show no robust effect. Conditions: SPY 1993-2013; FT/XX Jul 2003-Oct 2015; OOS R2
  1.69% SPY, 1.87% FT, 0.67% XX; SPY cost <3.78%/yr vs 6.85% gross. Source: Gao, Han, Li & Zhou,
  [2014 manuscript](https://web.archive.org/web/20170809032044id_/http://www.smallake.kr/wp-content/uploads/2015/01/SSRN-id2440866.pdf),
  pp.1-3, 6, 9, 16-17, 21-23; [Dec 2015 manuscript](https://c.mql5.com/forextsd/forum/173/intraday_momentum_-_the_first_half-hour_return_predicts_the_last_half-hour_return.pdf),
  pp.20-22, 43. Use: equity-index futures mechanism, half-hour target unavailable; argues against CL/NG transfer.
- **Intraday cross-sectional seasonality is not a standalone profit — published result.** Same-half-hour decile
  winners minus losers at lag 13: 3.01 bp next day, >11 bp at the open and >8 bp near the close; buying at the
  offer and selling at the bid is negative for every size group. Conditions: NYSE TAQ Jan 2001-Dec 2005, 13
  half-hours. Source: Heston, Korajczyk & Sadka,
  [Intraday Patterns in the Cross-section of Stock Returns](https://arxiv.org/pdf/1005.3535), pp.1-2, 9, 12-13, 15-16, 24.
  Use: reject for a single futures time series; Baltussen shows it does not aggregate to index futures.
- **Overnight and intraday anomalies are different — published result.** Monthly decile sorts on lagged one-month
  overnight or intraday returns; overnight winner-minus-loser three-factor alpha +3.47%/month overnight, -3.02%
  intraday. Conditions: US common stocks 1993-2013, monthly sorts, microcaps excluded; no futures test. Source:
  Lou, Polk & Skouras, [A Tug of War](https://personal.lse.ac.uk/polk/research/TugOfWar.pdf), pp.1-2, 5-6, 8-9, 21.
  Use: reject for ES intraday time series; R435 already NULL on stock perps.
- **Commodity 'trading-time seasonality' is calendar-month seasonality — published result.** Buy-Feb/sell-Jun NG
  and short-Jul/long-Dec CL earn positive in-sample CAPM alpha; months selected on the full sample, no OOS test,
  no transaction costs. Conditions: daily/monthly NG 1997-2020, CL 1995-2020. Source: Ewald, Haugom, Lien,
  Stordal & Wu, [Trading Time Seasonality in Commodity Futures](https://eprints.gla.ac.uk/281581/1/281581.pdf),
  pp.1-3, 6-7, 12-13, 16. Use: none for Q-FUT-2; a daily-settlement lane would need a fresh OOS design and costs.
- **Post-publication decay — published result.** Overnight, first-half-hour and prior-last-half-hour links to the
  last 30 minutes diminished over 2007-2018; the overnight effect is insignificant in 2022-24, while r12 becomes
  significant. Conditions: SPY/QQQ 1-minute, Aug 2007-Jul 2018 (2,743/2,741 days); recent check Jan 2022-Sep 2024;
  ETF only; backtests gross of costs. Source: Zhang & Hua,
  [Market Predictability Before the Closing Bell Rings](https://www.mdpi.com/2227-9091/12/11/180), pp.1-3, 8, 10-15.
  Use: lowers the prior for M568.

## Q-FUT-3: Databento/CME mechanics

**Answer in five lines.** Continuous symbols map to real contracts by UTC date and are unadjusted, so P&L and
volatility must be per `instrument_id`, never across a roll. `ts_event`, `ts_recv` and the MDP2 era are not
interchangeable; OHLCV is trade-`ts_recv`/UTC based and its close is not official settlement. Settlement selection
must use `stat_type=3`, `update_action=1`, `ts_ref` session date and final/actual/non-intraday flags, not merely the
last `ts_recv` row. Expiry, tick and contract size come from point-in-time definitions; expiry is not first-notice or
delivery. Two concrete loader hazards are recorded above; their impact on R505 is unknown without the data.

### Cards

- **Continuous symbology — vendor rule.** `[ROOT].[c|n|v].[RANK]` maps per date: `c` = offset from closest
  expiration, `n` = rank by prior-day closing open interest, `v` = rank by prior-day volume; rank 0 is front/highest.
  Prices are original, not back-adjusted. Source: Databento,
  [Symbology: Continuous](https://databento.com/docs/conventions/symbology) and
  [continuous example](https://databento.com/docs/examples/symbology/continuous). Use: compute P&L per
  `instrument_id`; state the roll rule; n.0/n.1 is an OI-rank rule, not 'the CME roll'.
- **Resolve intervals and instrument identity — vendor rule.** `symbology.resolve` returns `[d0,d1)` intervals;
  `start_date` inclusive, `end_date` exclusive. `instrument_id` is guaranteed unique only within a day and may be
  remapped/reused; symbols can be reused across dates. Source: Databento,
  [symbology.resolve](https://databento.com/docs/api-historical/symbology/symbology-resolve) and
  [common fields](https://databento.com/docs/conventions/common-fields-enums-types). Use: key contract identity by
  date + id + raw symbol/expiry, not bare id.
- **Timestamps — vendor rule.** GLBX.MDP3: `ts_event` = CME tag 60 matching-engine receipt; `ts_in_delta` = tag 52
  sending time relative to `ts_recv`; `ts_recv` = Databento capture. Before MDP3 (2017-05-21), `ts_recv = ts_event
  = tag 52` and `F_BAD_TS_RECV` is set; pre-2015-11-20 timestamps are millisecond-resolution. Historical requests
  filter on the index timestamp: `ts_recv` where present, else `ts_event`. Source: Databento,
  [GLBX.MDP3](https://databento.com/docs/datasets/glbx-mdp3), [common fields](https://databento.com/docs/conventions/common-fields-enums-types),
  [timestamping guide](https://databento.com/docs/architecture/timestamping-guide). Use: `ts_recv` for
  replay/publication order, `ts_event` for exchange-time studies; do not infer pre-2017 capture latency.
- **OHLCV and execution schemas — vendor rule.** OHLCV `ts_event` is interval start based on trade `ts_recv`; no
  trade -> no bar; `ohlcv-1d` uses UTC dates, not exchange sessions, and excludes block/OTC effects present in
  official statistics. `trades` = every trade; MBP-1 = every top-of-book update including trades; MBP-10 = top ten
  levels. Prices are 1e-9 fixed-point unless `pretty_px`. Source: Databento,
  [OHLCV](https://databento.com/docs/schemas/ohlcv), [Trades](https://databento.com/docs/schemas/trades),
  [MBP-1](https://databento.com/docs/schemas/mbp-1), [MBP-10](https://databento.com/docs/schemas/mbp-10). Use: never
  substitute an OHLCV close for settlement; build session bars explicitly.
- **Definitions are point-in-time — vendor rule.** `expiration` = last eligible trade time; `min_price_increment`
  = tick; `unit_of_measure_qty` = contract size in combination with `unit_of_measure`. For publishers lacking daily
  full definitions, UTC-midnight Mon-Fri snapshots guarantee active instruments. Source: Databento,
  [instrument definitions](https://databento.com/docs/schemas/instrument-definitions). Use: take expiry/tick/size
  from definitions, not calendar rules; log any fallback to a later snapshot as a provenance exception.
- **Settlement selection — vendor rule.** Settlement is `stat_type 3`; `ts_ref` is the trading-session date with
  date precision; `update_action` 1 = new, 2 = deleted. CME sends multiple messages per session; 'the final message
  is always the most accurate and the one you should use.' `stat_flags`: 1 final, 2 actual, 4 trading-tick, 8
  intraday. CME does not publish settlements for instruments without OI or volume. Source: Databento,
  [Statistics](https://databento.com/docs/schemas/statistics) and
  [GLBX.MDP3 statistics normalization](https://databento.com/docs/datasets/glbx-mdp3). Use: prefer final + actual +
  non-intraday, then latest `ts_recv`; pre-2015-11-20 flag semantics differ. **Mismatch:** `run_cmeterm_v3.py`
  filters only type/action and takes max `ts_recv`.
- **Two-digit-year symbols — vendor rule.** `raw_symbol` contains product code + month code + year; previously
  one-digit year (ESZ3), recently two-digit (NGN25 = July 2025). Source: Databento,
  [GLBX.MDP3 symbology](https://databento.com/docs/datasets/glbx-mdp3), re-fetched and verified. Use: parse root
  with a year-aware regex or the definition's `asset`/root map. **Mismatch:** `run_cmeterm_v3.py::info_index` tests
  `raw_symbol[:-2] == root`, so `NGN25 -> NGN != NG` and `GCZ25 -> GCZ != GC`; valid definitions can be silently
  dropped. R505 reports 1,761 mapped contract-days without details; the cause is unconfirmed without the data.
- **Contract units — exchange rule (CME snippets) + repo arithmetic.** CL = 1,000 bbl; GC = 100 troy oz with $10
  minimum tick; ZC = 5,000 bu with 1/4 cent/bu = $12.50/contract. The repo's `UNITS` table matches; its 0.01
  divisor for ZC/ZS/ZW/LE/HE reproduces ZC's tick from `min_price_increment`. Source: CME
  [NYMEX ch.200](https://www.cmegroup.com/rulebook/NYMEX/2/200.pdf),
  [COMEX ch.113](https://www.cmegroup.com/rulebook/COMEX/1a/113.pdf),
  [CBOT ch.10](https://www.cmegroup.com/content/dam/cmegroup/rulebook/CBOT/I/10.pdf). CME pages returned 403;
  only search-indexed official text was seen, not full pages. Use: correct for these roots; derive quote conversion
  from definitions in new lanes rather than hardcoding by root.
- **Settlement is a valuation price, not a guaranteed fill — exchange rule (CME snippets).** NYMEX energy settles
  on Globex VWAP during 14:28-14:30 ET with tiered fallbacks; grains use VWAP then last-trade/bid-ask/prior-settle
  tiers. CME's settlement 'lead month' need not be nearest expiry. Source: CME
  [NYMEX settlement procedure](https://www.cmegroup.com/trading/energy/files/NYMEX_Energy_Futures_Daily_Settlement_Procedure.pdf),
  [daily settlement procedures](https://cmegroup.com/market-data/files/cme-group-settlement-procedures.pdf),
  [grains procedure](https://www.cmegroup.com/trading/agricultural/files/daily-grains-settlement-procedure.pdf).
  Use: 'next settlement +/- 1 tick' is an assumption; TAS/MOC availability and slippage need per-product checks.

## Q-FUT-4: portfolio construction and validation

**Answer in five lines.** Assuming a real edge, the main free gain is diversification: fixed equal-risk
carry/momentum/trend sleeves with a correlation FDM, not fitted weights (DeMiguel's 50-1,000-year condition;
R253 NULL). Volatility scaling is a risk budget, not alpha: position-level targeting (R229), never fixed
portfolio-level targeting that levers weak forecasts back up. Use a 10% forecast buffer/trade-to-edge and a cost
budget, but R506's 0.43%/yr cost (break-even 6.6x) shows cost tuning cannot rescue a weak gross signal. At $10k,
capacity binds first: >=3-4 contracts at max forecast or threshold/drop; R506's ~$1M CME book is unreachable.
Register the combination once; add a signal only on incremental SPA/MCS vs the incumbent and DSR > 0.95 with an
effective-trial argument. R506's 0.34/0.42/0.133 earns no allocation or new search.

### Cards

- **Forecast combination: fixed hierarchical weights + FDM — practitioner material + official code.** Scale each
  rule to E|f|=10, cap +/-20; F = FDM * sum_g w_g sum_k w_k f_k; FDM = min(1/sqrt(w'Hw), 2.5), H = forecast
  correlation matrix; floor H_ij at 0, estimate weekly/expanding, smooth FDM with 125-day EWMA. Weights sum to 1
  within style groups. Source: Carver,
  [The method](https://qoppac.blogspot.com/2018/12/portfolio-construction-through_7.html),
  [Correlations, Weights, Multipliers](https://qoppac.blogspot.com/2016/01/correlations-weights-multipliers.html),
  [diversification_multipliers.py](https://github.com/pst-group/pysystemtrade/blob/develop/sysquant/estimators/diversification_multipliers.py)
  (orchestrator verified `dm = min(1/risk, dm_max)`). Use: exact combiner specification in `lab/forecast.py`.
- **Forecast scaling — official code, with a lookahead warning.** `forecast_scalar` removes zeros/NaNs, takes the
  cross-sectional median absolute forecast, then a rolling mean and `target_abs_forecast / avg_abs_value`; default
  `window=250000`, `min_periods=500`, `backfill=True`. Source:
  [forecast_scalar.py](https://github.com/pst-group/pysystemtrade/blob/develop/sysquant/estimators/forecast_scalar.py).
  **The backfill default is lookahead in a backtest.** `lab/forecast.py` uses strictly prior observations and no
  backfill; warmup forecasts are zero (flat), not backfilled.
- **Volatility scaling: position-level risk budget, not alpha — practitioner material + official code.** Subsystem
  position = (F/10) * (daily cash vol target / instrument value vol); daily cash vol target = capital * annual vol
  target / sqrt(BDAYS); instrument value vol = price * point value * 0.01 * daily %vol * FX; portfolio position =
  subsystem * instrument weight * IDM. His 37-futures trend test: position-level targeting SR 0.92 vs 0.569 fixed
  after costs; fixed portfolio-level targeting cut SR 0.93 -> 0.64. Source: Carver,
  [Vol Targeting and Trend Following](https://qoppac.blogspot.com/2018/07/vol-targeting-and-trend-following.html),
  [positionsizing.py](https://github.com/pst-group/pysystemtrade/blob/develop/systems/positionsizing.py)
  (orchestrator verified `subsystem_position_raw = vol_scalar * forecast / avg_abs_forecast` and
  `vol_scalar = cash_vol_target / instr_value_vol`). Use: R229 confirms risk-tool-only (DD 9.74% vs 25.65%, still
  NULL vs passive).
- **Buffering and cost-aware turnover — practitioner material + working paper.** Buffer width = 0.10 * position at
  F=10; if current position is outside [target +/- buffer], trade to nearest edge, else hold. Speed limit: annual
  cost SR = (forecast turnover + rolls/yr) * cost/trade <= 0.13 (about one-third of expected pre-cost SR 0.4).
  Carver's static buffer cut fast-rule turnover about 17%; dynamic optimization + cost penalty + buffer cut costs
  about one-third. Source: Carver,
  [Fast but not furious](https://qoppac.blogspot.com/2023/02/fast-but-not-furious-do-fast-trading.html),
  [backtesting.md](https://github.com/pst-group/pysystemtrade/blob/develop/docs/backtesting.md),
  [buffering.py](https://github.com/pst-group/pysystemtrade/blob/develop/systems/buffering.py) (orchestrator verified
  `average_position = abs(vol_scalar * instr_weight * idm)`, `buffer = average_position * buffer_size`);
  Garleanu & Pedersen, [Dynamic Trading](https://archive.nyu.edu/bitstream/2451/28346/2/DynamicTrading.pdf),
  pp.10-11, 14, 18 (quadratic cost, not a proportional-fee theorem). Use: implement the exact buffer; do not claim
  GP optimality for fees.
- **Capacity/min-capital — practitioner material.** Recommended maximum position >=3-4 contracts at F=20. If only
  1-2 are possible, set F=0 when |F|<10, rescaling above the threshold to reach 20. Estimated SR penalty about 20%
  at one contract, about 5% at two, about 0 at 3-4. At $10k and 20% vol, his illustration is 3 instruments. Source:
  Carver, [Diversification and small account size](https://qoppac.blogspot.com/2016/03/diversification-and-small-account-size.html).
  Use: capacity gate before any combination; R506's ~$1M CME book is unreachable at $10k.
- **Carry + cross-asset combination — published result.** Futures carry C_t=(S_t-F_t)/X_t. Global carry: scale each
  asset-class carry portfolio to 10% vol, then equal-weight average; SR 1.20 vs 0.78 average, only +60% not 3x,
  implying commonality. Carry1-12 SR 1.12 vs 1.20 carry1m, turnover -50%. Commodity carry loads +cross-sectional
  momentum/-value; GCF alpha vs market/value/momentum/TSMOM remains significant. Source: Koijen et al.,
  [Carry](https://research-api.cbs.dk/ws/files/57294842/lasse_heje_pedersen_et_al_carry_acceptedmanuscript.pdf),
  pp.7, 26-27, 38-40. Use: separate sleeves; test incremental alpha, do not assume independence.
- **1/N beats fitted weights on realistic samples — published result.** Mean-variance beats 1/N only with about 50
  years (4 assets, 20% idiosyncratic vol), about 500 years (4 assets, 10%), or >1,000 years (100 assets, 20%).
  Across nine empirical datasets, 1/N often has higher OOS Sharpe/CEQ and always lower turnover. Source: DeMiguel,
  Garlappi & Uppal, [Optimal Versus Naive Diversification](https://warwick.ac.uk/fac/soc/wbs/subjects/finance/events/recentevents/pastevents/behaviouralfinance1day/uppal_paper_06.pdf),
  abstract p.2, simulations pp.31, 34-35. Use: fixed equal-risk weights; consistent with R253's min-var/ERC/HRP
  NULL.
- **DSR and PBO — published result.** DSR = Phi[((SR - SR0)sqrt(T-1))/sqrt(1 - gamma3 SR + ((gamma4-1)/4)SR^2)];
  SR0 = sqrt(Var({SR_n}))[(1-gamma)Phi^-1(1-1/N) + gamma Phi^-1(1-1/(Ne))], gamma = 0.5772, N independent trials,
  gamma3 skew, gamma4 non-excess kurtosis. PBO = share of CSCV splits where the IS-best ranks below the OOS median
  (S=16). Conditions: example DSR > 0.95; all trials disclosed; PBO is not an objective; high PBO can coexist with
  skillful near-twins. Source: Bailey & Lopez de Prado,
  [Deflated Sharpe](https://www.davidhbailey.com/dhbpapers/deflated-sharpe.pdf), pp.7-11, 14-15; Bailey, Borwein,
  Lopez de Prado & Zhu, [PBO](https://www.davidhbailey.com/dhbpapers/backtest-prob.pdf), pp.9-13, 21-22, 24-25.
  Use: R506 DSR 0.34 -> no allocation; PBO 0.42 -> fragile selection, not proof of zero edge. **Not implemented:**
  the effective-trial interpolation in appendix A.3 could not be recovered from the PDF text layer; do not guess it.
- **SPA/MCS — published result.** SPA T = max{max_k sqrt(n) dbar_k/omega_k, 0}; consistent p recenters 'poor'
  models (sqrt(n)dbar/omega <= -sqrt(2 ln ln n)) at dbar, others at 0; upper (White RC) = no recentering; lower =
  recenter at min(dbar,0). Rejection says only >=1 alternative beats benchmark, not which; MCS returns the superior
  set without a benchmark. Source: Hansen, Lunde & Nason,
  [MCS](https://reinhardhansen.github.io/papers/2011HansenLundeNason-MCS-Econometrica.pdf), pp.6, 14, 20, 22-23;
  [arch SPA notes](https://bashtage.github.io/arch/multiple-comparison/generated/arch.bootstrap.SPA.html). Use: R506
  p=0.133 -> no variant beats cash at 5%; adding a signal requires incremental SPA/MCS vs the incumbent.

## Q-FUT-5: expected returns across asset classes

**Answer in five lines.** Single-sleeve premia are modest: commodity carry SR around 0.60 and developed-currency
carry around 0.34-0.68 in the cited samples; the headline ~1.2 SR is a diversified, volatility-weighted portfolio
result, not a one-market forecast. Carry is observable ex ante, but spot shocks dominate risk, tails/crowding are
common, and publication/capacity evidence favors a lower forward Sharpe. Cross-asset risk weighting raised carry
Sharpe about 60%, less than independence would imply; value/momentum explain part of commodity, equity and bond
carry. For the $10k account, weak CME commodity and crypto carry are consistent with these sources; limited breadth,
contract granularity and costs make carry a candidate diversifier hypothesis, not a standalone return engine.
Test gross mechanisms on held data, but require new bond/FX/dividend/quote/contract data before claiming a net,
executable or decay-adjusted edge.

### Cards

- **Bond premia: more dollars at long maturities, better Sharpe at the short end — published result.** Rolldown
  return is approximately duration x rolldown yield decline; Ilmanen's example: five-year vs four-year duration,
  0.1% yield gap, roughly 0.4% capital gain if the curve is unchanged. Conditions: US Treasuries, monthly,
  1952-2009, excess over one-month bills. Mean excess return rises from 0.28% (0-3 months) to 1.81% (10+ years),
  but volatility rises from 0.18% to 9.13%; Sharpe falls from 1.55 to 0.20. Source: Ilmanen,
  [Expected Returns on Major Asset Classes](https://rpc.cfainstitute.org/sites/default/files/-/media/documents/book/rf-publication/2012/rf-v2012-n1-1-pdf.PDF),
  PDF pp.62-63 (printed 52-53). Use: short/intermediate bond carry/rolldown before long duration; requires
  bond/yield data not held.
- **Crowding lowers future Sharpe — published result/interpretation.** Realized hedge-fund alpha fell with inflows;
  less-liquid strategies are especially capacity-constrained. Ilmanen's illustrative alpha-supply calculation,
  50 bp x $100tn = $500bn/yr, is an example, not a forecast. Conditions: hedge-fund and alternative-beta
  discussion through 2009, not futures-specific. Same source, PDF pp.16, 149-150 (printed 6, 139-140). Use:
  haircut published Sharpe; weak commodity/crypto results may be decay/crowding, not proof of zero premium.
- **Carry definitions across asset classes — published definitions.** C_t=(S_t-F_t)/X_t;
  E_t[R^ex_{t+1}] = C_t + E_t[Delta S_{t+1}]/X_t. Fully collateralized X_t=F_t: C_t=S_t/F_t-1. FX: C_t ~= r* - r.
  Equity: C_t = y_t + g_t - r_t. Bond: C_t = [R_t(T)-r_t] + partial[Tbar R_t(Tbar)]/partial Tbar, i.e. term premium
  plus roll-down. Conditions: definitions under unchanged spot prices/yield curves; no performance sample. Source:
  Hamdan, Pavlowsky, Roncalli & Zheng,
  [A Primer on Alternative Risk Premia](http://www.thierry-roncalli.com/download/Alternative_Risk_Premia.pdf),
  pp.22-24. Use: exact signal construction; requires term structure, FX rates, dividends or yields as applicable.
- **Generic-index Sharpe is dispersed; some commodity outliers look optimization-flattered — working-paper
  result.** Selected SR (standard error): rates carry FRB US 1.04 (0.01), Europe 0.99 (0.00), TSS DM 0.58 (0.13);
  FX carry FRB global 0.89 (0.06), DM 0.34 (0.07), EM 0.96 (0.28); commodity carry FRB 0.90 (0.24), TSS 2.65
  (0.27); commodity cross-sectional momentum 0.39 (0.06), time-series 0.52 (0.30); equity HDY carry 0.20-0.58.
  Conditions: Jan 2000-Dec 2015; commercial ARP indices, R2_min=70%, n_min=5; long/short series are excess-return
  indices, equities mostly long-only; not a retail net-cost backtest. Same source, pp.37, 42-43. Use: benchmark/prior
  only; the authors question whether commodity TSS/liquidity indices were optimized.
- **Alternative premia add dimensions, but left tails cluster — working-paper result.** First PCA dimension ~40%
  of variance; two dimensions explain 75% for traditional premia vs 50% for alternative premia; 80% needs three vs
  eleven dimensions. Worst 1% daily returns tend to occur in the same periods; long/short premia reduce volatility
  but can worsen skewness/drawdown aggregation. Same source, pp.45, 47, 54. Use: inverse volatility is a baseline
  risk budget only; add drawdown/tail constraints.
- **Publication decay and implementation frictions are first-order haircuts — published result summarized in a
  working-paper monograph.** Across 97 cross-sectional stock predictors, returns were 26% lower out-of-sample and
  58% lower post-publication; declines were larger for higher in-sample returns. Separately, one European HML uses
  >4,700 stocks; monthly momentum rebalancing creates friction/capacity problems; only about two-thirds of >2,000
  commercial indices survived the authors' relevance screen. Same source, pp.16, 83. Use: apply explicit decay and
  cost haircuts; do not import the 58% figure mechanically into futures.
- **Carry exists across asset classes, but the high Sharpe comes from diversified implementation — published
  result.** Each asset-class carry portfolio scaled to 10% vol, then equally weighted. Average single-asset-class
  carry SR 0.78 -> global carry factor 1.20; diversified passive long 0.40; 12-month-smoothed carry SR 1.12. The
  increase is about 60%, vs roughly threefold if independent. Of 36 pairwise carry correlations, 24 positive and
  10 significantly positive. Conditions: monthly; commodities from 1980, FX/bonds from 1983, equity indices from
  1988, generally through Sep 2012; headline Sharpes gross of costs. Source: Koijen et al.,
  [Carry](https://research-api.cbs.dk/ws/files/57294842/lasse_heje_pedersen_et_al_carry_acceptedmanuscript.pdf),
  pp.17, 22, 26-27, 36. Use: a narrow $10k sleeve cannot reproduce this breadth.
- **Value/momentum span part of commodity carry; liquid-futures carry survives the paper's spread grid —
  published result.** Commodity carry alpha falls from 0.93 to 0.64%/month after value (-0.21) and momentum (+0.29)
  exposures; R2=0.20. After-cost SR at 0 -> 5 half-spreads: commodities 0.60 -> 0.53, currencies 0.68 -> 0.63,
  global equity 0.91 -> 0.82, bond slope 1.03 -> 0.55, US Treasury maturity 0.68 -> 0.39; options carry turns
  negative. Conditions: half-spread estimates from Bollerslev et al. (2016), not observed retail fills. Monthly
  turnover: commodities 3.6, currencies 1.1, equities 6.2; 12-month smoothing sharply reduces turnover. Same
  source, pp.37-39. Use: cost stress and slower signals; does not establish executable $10k costs.

## Q-FUT-6: ML research workflow

**Answer in five lines.** Version every feature/label and every run by canonical content hash; freeze candidate-set
membership before selection. Make point-in-time contracts executable: entity key + event time + TTL,
offline/online parity, holdout-refusing joins, measured skew. Choose allocators/risk/cost on paired same-prediction,
same-fold deltas; publish a cost curve and interpolated breakeven, not only 1x/2x/3x. Hyperparameter search should
be judged by selection stability (outer-fold retuning, plateau width, fold-to-fold CV, cross-config 3-sigma gap),
not its best score. Highest-value missing piece: a three-level run -> prediction -> backtest identity registry with
frozen candidate sets and sibling audits.

### Cards

- **Content-addressed experiment identity — official codebase.** h = SHA256(canonical_json(spec)); children carry
  parent hashes; horizon-dependent protocol fields are {cv, feature_artifacts, label_artifact}. Conditions: Jansen
  case-study registry; canonical/preview tiers; immutable release roots. Source: Stefan Jansen,
  [machine-learning-for-trading](https://github.com/stefan-jansen/machine-learning-for-trading/tree/4a52be4eca383fc51dd8b375deb54eaeb9c5ede3),
  `26_mlops_governance/06_mlflow_experiments.py` sections 1-2, 5; `case_studies/research/identity.py`
  (`ResolvedSpec`); `case_studies/research/results.py` (`HORIZON_DEPENDENT_PROTOCOL_FIELDS`, `Result.open`). Use:
  give all 432 variants exact identities and a deduplicated trial set for DSR/PBO/SPA.
- **Point-in-time feature/label contracts — official codebase.** A feature table becomes a PIT contract only with
  entity key, event timestamp, TTL, and per-view lineage; training uses exact-date joins, serving uses
  latest-at-or-before, and the two must agree. Online value = row with max(timestamp <= cutoff); skew = mean
  |x_leaked - x_correct|; rows > unique(entity,timestamp) means duplicate-key ambiguity. Conditions: Jansen ETF
  features; one-session skew measured on eight names/one date; TTL declared but not enforced. Same commit,
  `26_mlops_governance/05_feast_feature_store.py` sections 1-5; `utils/data_quality.py`. Use: add a feature-view
  manifest, rows/unique-key lineage, a one-session skew test, and a training-join guard that refuses post-holdout rows.
- **Versioned purge geometry — official codebase.** train_end <= val_start - h; session buffers pass integer h to the
  exchange calendar; holdout-touching validation rows kept only when index < holdout_pos - h. Conditions: Jansen
  `WalkForwardCV` wrapper; pure walk-forward needs no feature embargo, CPCV does. Same commit,
  `utils/cv_splits.py` (`normalize_label_buffer`, `_horizon_for_config`, `_purge_holdout_touching_validation`,
  `generate_cv_splits`); `case_studies/research/cv.py`; `06_strategy_definition/02_cv_foundations.py` sections 5-10.
  Use: extend the lab's existing purge with holdout-boundary sealing and fold-scoped feature coverage; use CPCV only
  as a path-robustness diagnostic.
- **Nested selection and stability diagnostics — official codebase.** gap_sigma = (best - median)/std across configs,
  >3 warns; CV = std_fold(IC)/|mean_fold(IC)|. Conditions: Jansen ETF ridge alpha grid; both inner and outer loops
  require purging. Same commit, `11_ml_pipeline/04_nested_cv_hpo.py` sections 7, 11-13;
  `06_strategy_definition/02_cv_foundations.py` section 8. Use: re-read the failed 432-grid as a stability landscape;
  require outer-fold retuning and stable selections before opening another variant lane.
- **Paired allocator experiments — official codebase.** Delta Sharpe_a = Sharpe(a | pred, entry) - Sharpe(equal-weight
  | pred, entry); admit pairs only with identical traded_folds; report median Delta and fraction >0. Conditions:
  Jansen crypto-perps case; six allocators; selection on validation backtest Sharpe, never IC; shortlist counts
  distinct (family, config), not checkpoints. Same commit, `case_studies/crypto_perps_funding/14_portfolio_management.py`
  sections 1-2, 4-5; `17_portfolio_construction/09_allocator_comparison.py` sections 4-7. Use: add one allocator stage
  for the lab's ranking books; reject leader-to-leader 'sizing helped' claims.
- **Cost curves, breakeven, and sibling audits — official codebase.** Rerun the selected strategy over a wide grid,
  interpolate zero-Sharpe breakeven, separate funding from execution, and assert non-cost spec fields are unchanged.
  Conditions: Jansen crypto case, 0-50 bps grid; production 5 bps is one cell, not truth; funding is flat across the
  execution-cost grid. Same commit, `case_studies/crypto_perps_funding/16_costs.py` sections 2-5;
  `funding_backtest.py`; `funding_data.py`; `18_transaction_costs/11_cost_cliff.py` sections 6-8;
  `03_market_impact_calibration.py` section 2. Use: replace point 1x/2x/3x checks with curve + breakeven; apply
  `_non_cost_projection` to the lab's ad-hoc kernels; keep funding and execution P&L separate.
- **One event-order reference for accounting kernels — official codebase.** Close-derived signals fill next open;
  sells first, fees deducted, buys scaled to cash, close marking, and criteria fixed ex ante. R_p,t = w_{t-1}'r_t only
  when w is executable before t; otherwise shift weights; assert cash >= 0 each bar. Conditions: Jansen ETF daily
  simulator, proportional fees, long-only; not an execution model. Same commit,
  `16_strategy_simulation/01_backtest_first_principles.py` sections 1, 7-8, 10. Use: reconcile the lab's kernels
  against this event order; require a term-sheet row (Sharpe floor, drawdown cap, benchmark) in PREREG.
- **Robust construction and path-robust evaluation — author-hosted book.** Turnover-constrained rebalancing,
  bagged/resampled portfolios, risk budgeting, and many randomized asset/period walk-forwards. Formula:
  ||w-w0||_1 <= u; w_bag = B^-1 sum w*(b); RRC_i = w_i(Sigma w)_i/(w'Sigma w) = b_i; randomized backtests resample
  contiguous periods and asset subsets while preserving train->test order. Conditions: book examples are
  equities/ETFs; author warns against financial k-fold leakage. Source: Palomar,
  [Portfolio Optimization](https://portfoliooptimizationbook.com/book/6.1-fundamentals.html#transaction-cost),
  sections 6.1.4-6.1.5, 6.2.5, 8.3.7, 8.4.4, 11.4, 14.3.2 (HTML only; code/exercises unread). Use: report allocator
  outcomes over resampled paths and test bagged weights; impose a turnover budget during construction.

## Q-FUT-7: causal event-study design

**Answer in five lines.** An event effect is a test of the event and its counterfactual model: freeze the
first-knowable event time, a pre-anticipation baseline, and one primary post-event window before reading returns.
Repeated/staggered coin events should not be pooled with ordinary TWFE; estimate from untreated/not-yet-treated
observations, then impute event effects, under explicit unit-level parallel-trends and no-anticipation assumptions.
Pre-event leads are falsifications, not proof: test them on untreated observations only, use the same baseline for
leads and lags, and add placebo dates/outcomes and interference checks. Event-week clustering leaves within-coin
serial correlation and possibly common event-date shocks; use broader/two-way clustering when supportable, with
randomization or wild-bootstrap inference when clusters are few. Matched-date nulls, one-shot holdouts, and family
reality checks remain useful, but none repairs a revised calendar, post-entry availability filter, or
outcome-selected event window.

### Cards

- **Counterfactual failure is indistinguishable from an event effect — published result.** tau_hat_t = Y_t -
  Y_hat_t(0); rerun the identical estimator at fake event times/series, where E[tau_hat]=0 under a valid
  counterfactual model. Conditions: pre-event patterns must persist; simultaneous changes must be absent or modeled.
  Source: Huntington-Klein, [The Effect](https://theeffectbook.net/ch-EventStudies.html), sections 17.1.2, 17.3.3.
  Use: keep matched-date nulls, but add full-pipeline placebos on non-event assets and pre-event-only fake dates.
- **Parallel trends and no anticipation are separate restrictions — published result.** BJS require
  E[Y_it(0)] = alpha_i + beta_t and Y_it = Y_it(0) for t < E_i. With an already-treated baseline, Mixtape shows
  delta_DiD = ATT(Post) + PT - ATT(Pre). Conditions: unit-level trends; E_i must be the first economically relevant
  treatment time, not merely the settlement/effective date. Source: Borusyak, Jaravel & Spiess,
  [Revisiting Event-Study Designs](https://arxiv.org/pdf/2108.12419), pp.8-10; Cunningham,
  [The Remix](https://mixtape.scunning.com/09-difference_in_differences), section 9.3. Use: for unlocks/listings,
  date treatment from first public knowability; put the reference period before plausible anticipation.
- **Repeated events create forbidden comparisons in TWFE — published result.** With staggered/repeated events and
  heterogeneous or dynamic effects, TWFE uses already-treated units as controls; trimming to a fixed window does not
  repair this. Fit Y_it = alpha_i + beta_t + epsilon_it on untreated observations; impute Y_hat_it(0) = alpha_hat_i +
  beta_hat_t; average tau_hat_it = Y_it - Y_hat_it(0) using pre-specified weights. Conditions: repeated
  unlocks/funding onsets and overlapping windows; fully dynamic leads/lags are underidentified without never-treated
  units. Source: BJS pp.3, 18; [The Effect](https://theeffectbook.net/ch-DifferenceinDifference.html), sections
  18.2.6, 18.3.1. Use: cohort-time effects or BJS-style imputation for repeated coin events.
- **Pre-trends need an untreated-only test and a frozen event-time path — working-paper result.** On untreated rows
  estimate Y = A'lambda + X'delta + W'gamma + epsilon, then Wald-test gamma=0. FHPS define G anticipation periods,
  M effect periods, extra leads/lags L_G, L_M, and normalize delta_{-G-1}=0. Conditions: pre-trend tests can have low
  power; pointwise lead-by-lead inspection invites multiple testing. Source: BJS pp.23-24; Freyaldenhoven et al.,
  [NBER w29170](https://www.nber.org/system/files/working_papers/w29170/w29170.pdf), pp.5-10; The Effect section
  18.2.3. Use: freeze G, M, L_G, L_M, baseline, one decision horizon, and a small reporting-only sensitivity grid;
  report the joint lead Wald test and a uniform sup-t band, not the best-looking window.
- **Control assets may themselves be treated through interference — published result.** Interference means
  Y_i(D_i,D_-i) != Y_i(D_i); no regression-only fix is supplied. Conditions: market-wide EIA releases, related
  spot/perp pairs, cross-venue listings/delistings, and sector-wide unlocks are plausible exposure channels. Source:
  [The Effect](https://theeffectbook.net/ch-UndertheRug.html), section 23.5. Use: do not call same-day coins untreated
  without an exposure argument; define market/venue-level treatment where appropriate.
- **Synthetic controls provide a design for a few treated units — published result.** Y^0_it = alpha_t + theta_t Z_i
  + lambda_t u_i + epsilon_it; weights nonnegative and sum to one; inference compares treated post/pre RMSPE ratio
  with donor-placebo ratios. Conditions: donor units must be untreated and inside a plausible convex hull; poor
  pre-fit argues against the method. Source: Cunningham, [The Remix](https://mixtape.scunning.com/11-synthetic_control),
  sections 11.1-11.2. Use: for a single major listing/delisting, use non-exposed donors and donor-placebo RMSPE
  inference; not for a market-wide release whose donors are also exposed.
- **RD thresholds need manipulation diagnostics — published result.** RD requires continuity/no precise manipulation
  of the running variable; placebo outcomes and density discontinuities are diagnostics; wider bandwidths trade bias
  against variance and data-selected bandwidths require bias-corrected inference. Conditions: a threshold such as
  unlock size is not automatically an RD: units must not sort around it, and predetermined covariates must not jump.
  Source: [The Effect](https://theeffectbook.net/ch-RegressionDiscontinuity.html), sections 20.2.3, 20.2.4, 20.3.4.
  Use: before any threshold-event RD lane, run density/heaping and covariate-placebo checks; report a defensible
  bandwidth ladder.
- **Cluster at the dependence that remains — published result.** Moulton inflation factor: 1 + rho_x rho_u (N_g-1),
  where rho_x, rho_u are within-cluster regressor/error correlations and N_g average cluster size. Conditions: serial
  correlation makes event-week clustering potentially too narrow for repeated coin events; two-way clustering with a
  sparse dimension has no universally ideal fix. Source: Cameron & Miller,
  [A Practitioner's Guide to Cluster-Robust Inference](https://cameron.econ.ucdavis.edu/research/Cameron_Miller_JHR_2015.pdf),
  pp.5-9, 17-18, 24-25, 28-29, 32-34; The Remix section 9.6. Use: pre-register coin x event-date/week clustering
  where supported; otherwise use the broadest defensible cluster, wild cluster bootstrap, or event-date
  randomization, and inspect the resampling distribution.

## Independent checks by the orchestrator

- **Verified directly:** Databento two-digit-year symbology (NGN25), final-settlement-message guidance, `stat_flags`
  bits 1/2/4/8, `ts_ref` date precision, and MDP2 timestamp caveats (official docs re-fetched). Carver/pysystemtrade
  FDM formula `min(1/risk, dm_max)`, buffer `average_position * buffer_size`, position
  `vol_scalar * forecast / avg_abs_forecast`, and the forecast-scalar `backfill=True` default (official code
  re-fetched). Baltussen rM definition (Pc-60/Po+30) and commodity coefficients on PDF p.10. Szymanowska spot
  premia -8% to -14%, term premia +0.5% to +2%, and the 70/30 decomposition on PDF pp.3-5 and 15-17.
- **Not verified / not used:** the DSR appendix A.3 effective-trial interpolation could not be recovered from the
  PDF text layer; no effective-trial formula is implemented. CME pages returned 403; only official search snippets
  were seen. Carver's paid books were not read; his author-hosted posts and code are the source. The exact
  `N_eff = N/(1+(N-1)*rbar)` equicorrelated formula appears in
  [skfolio issue #463](https://github.com/skfolio/skfolio/issues/463) with a simulation check, but it is a
  variance-matching effective count, not a universal DSR correction; it is recorded as a candidate helper, not
  implemented here.
- **No market statistics, no downloads, no credential access, no frozen-file edits.** The `data/` tree is absent in
  this checkout, so no candidate was run and no loader defect was re-priced.

## Routing

- **M568 (new, UNTESTED):** ES rM-only intraday momentum: sign(10:00 -> 15:00) held 15:00 -> 16:00 New York, one
  trial, low prior, parent M523. Exact rule and falsification in `registry/methods.csv`.
- **M569 (new, UNTESTED):** passive within-root commodity calendar-spread term premium, distinct from M549
  (outright carry) and M562 (roll-event calendar spread), low prior, cost/capacity first.
- **M570 (new, UNTESTED):** fixed forecast-level combination of existing sleeves. `lab/forecast.py` implements
  causal scaling (no backfill), fixed-weight combination, capped FDM, position-level volatility targeting and
  trade-to-edge buffering. It is infrastructure, not an alpha result; any use needs its own frozen PREREG and
  1x/2x/3x cost report.
- **M549 note updated:** Databento two-digit-year parser and settlement-flag selection hazards, impact unmeasured.
- **M551 note updated:** the next step is a single pre-registered combination, not another variant grid.
- **M523/M551 source updated:** this note.

## What remains unknown

- Whether the two candidates survive their own frozen, costed tests. Neither has been run.
- Actual CME outright and calendar-spread bid/ask costs at the owner's size; settlement is a valuation price, not a
  fill. R505 assumes one tick; R529 tests 2/4/6 bp.
- Whether R505's 1,761 missing detail-days are caused by the two-digit-year parser, and whether last-`ts_recv` and
  final-flagged settlements differ in the 2010-2026 data. Both need the absent data tree.
- The exact 15:30-16:00 ES effect after May 2020 and in the 0DTE era: hourly bars cannot see it. R528 prices minute
  data at $9.7-21, an owner decision.
- Post-2015 after-cost Sharpe for the exact small-account implementations; the samples end in 2009, 2012 or 2015.
- The correct anticipation horizon, post window, spillover radius and clustering for each event family; the
  sources supply design restrictions, not those parameters.
- Carver's paid books, the 2011 Wiley *Expected Returns*, full CME rulebook pages, and the unread scopes listed in
  the reader reports. No entire book or corpus is claimed read.
