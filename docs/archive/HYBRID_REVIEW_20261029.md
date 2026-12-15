# Leading-strategy combinations: research decision, 2026-10-29

**Implementation update:** [R372](../../experiments/orb_index_v1/FINDINGS.md) has now implemented and run the fixed index OR30/VWAP/volume adaptation below. It is economically NULL within its declared bar-cost model; all four accounts lose, VWAP adds no decisions, and the exact family is parked. The earlier source/design text is retained as history, not an unrun recommendation. No profitable or prospective result is implied.

Six parallel reviews examined mechanisms, primary literature, existing nulls, portfolio accounting and available inputs. These are candidate designs, not frozen PREREGs or measured new returns. No new market outcomes, parameter searches or trial statistics were computed.

**Latest decision:** the [deep batch below](#deep-batch-decision-after-primary-source-reconciliation) qualifies the earlier rankings. Its source/version and cost findings take precedence over a headline interpretation of the earlier tables. This remains a research judgment, not a ranking of expected profit.

The subsequent [owner-reel and TradingView review](#reels-and-tradingview-community-follow-up) supplies three fully read public Pine sources and a bounded combination design. It adds no measured edge and does not displace the deep batch's work order.

## Ranked combinations to take forward

| Priority | Combination | Incremental question | Present blocker |
|---|---|---|---|
| 1 | Seven-day momentum + return/volume-residualized taker flow | Does the joint long/short corner portfolio beat the same momentum-only portfolio after costs? Fixed quintiles, weekly rebalance, no threshold search; retain a flow-only control. | Missing point-in-time features and executable MEXC holdings; R304 already contains related nonlinear interactions. Fresh dates and a distinct frozen lane are required. |
| 2 | Multi-hour BTC momentum + quarter-hour signed-flow confirmation | Does causal flow confirmation improve the momentum parent beyond simply holding less exposure? | A 2026-10-29 room update says Claude's runtime has 1-minute BTC/ETH/SOL bars with taker-buy volume, enough only for a new 15-minute bar-based flow variant. It cannot reconstruct the paper's 10-second trade imbalance. The 2021+ history is spent; 2020 is reserved for batch 2, with no frozen batch-2 prereg yet. This Codex checkout lacks those raw bars, and the broad R371 overlay still lacks top-50 trade coverage. Source association is not net trading evidence. |
| 3 | M090 funding forecast + settlement-hop decision | Does one previously validated predictor improve actual account cash relative to the displayed-rate decision? | First validate M090 against both displayed-rate and no-change forecasts; correct event-bound accounting must be separately frozen. |
| Secondary | R304 + persistent-UP gate or short funding-stress guard | Does one fixed state/guard improve fresh paired account returns and tail exposure? | These add researcher choices and overlap earlier failed regime/cover tests. R305's already-prescribed hedged-long/protected-short variants have priority. |
| Later | Two independent sleeves, fixed 50/50 initial capital | Does the blend improve over parent, cash substitution and risk-matched passive controls? | No two qualifying synchronized prospective account streams here. R285 already owns the live cross-family question. |

Priority is a research judgment, not an estimated probability of profit. The first two candidates require sibling tests rather than changes to R304 or R371. The intraday review's allocation language must be reconciled before preregistration: fixed original slot sizes with rejected slots in cash and renormalizing surviving names are different candidate rules. Choose and count one explicitly; do not switch after observing results.

## Existing combinations that constrain this work

R187's combined cells failed after costs; R228's static flow mixtures, R233's regime mixing, R253's allocation optimizers and R309's fixed carry/spot blend were NULL. These close their tested rules and samples, not every interaction. R285 remains an unchanged frozen prospective carry/flow/events blend. Its archive-volatility scaling and event exit-day booking do not establish daily marked capital feasibility or incremental value over parents.

R304's historical interaction score is on already-read dates. R305's severe short squeeze tail and missing-metrics audit matter before adding features. Combining R355 and R364 would concentrate settlement exposure and inherit unresolved cash/missing-record assumptions; their labels do not create independent alpha.

## Required comparison contract

Freeze each hybrid and its full candidate family before any new statistic. Use parent-only, component-only where meaningful, cash-substitution and risk-matched controls on identical dates. Primary evidence is paired incremental net account return versus a benchmark fixed before evaluation; report absolute net PnL as well. Preserve zero-trade days, explicit missing/late eligibility, open-position marks, quantities and per-venue collateral. Charge incremental turnover once, settled funding once, and all execution at 1x/2x/3x costs. Cluster inference by joint calendar/event blocks; correct across declared candidates and disclose prior family selection. A lower-risk portfolio alone does not prove a new signal.

The checkout has no restored `data/` tree, but it does contain the validated `research/datasets/unlock_market_data_v1` package: Binance daily traded prices, funding and daily mark OHLC for 98 contracts from 2021-01 through 2026-09. That package is scoped to R258/R259 and its protocol requires a separate frozen spec for any new outcome study; it has no intraday trade flow, order-book or fill history. R304's archived aggregates lack instrument holdings and capital paths; R371 has no prospective tickets here; R355/R364 have no scored hops. No new executable hybrid PnL was calculated. No new lane ID is reserved by this document.

## Detailed reviews and source access

- [Factor mechanisms and exact small variants](hybrid_factor_review_20261029.md): full-text and abstract-only scopes, momentum/residual-flow, state gate and funding guard.
- [Intraday momentum and flow](hybrid_intraday_review_20261029.md): causal timing, breadth coverage, activity controls and power.
- [Funding forecast and settlement cash](hybrid_funding_review_20261029.md): two-arm design and per-venue accounting prerequisites.
- [Portfolio feasibility](hybrid_portfolio_review_20261029.md): archive schemas and capital controls.
- [Adversarial validation](hybrid_validation_review_20261029.md): dependence, paired comparisons and multiple selection.
- [Overlap with existing queue and results](hybrid_overlap_review_20261029.md): tested/closed variants and existing identifiers.

Primary mechanisms include [order flow incremental to lagged returns](https://doi.org/10.1016/j.finmar.2026.101047), [quarter-hour crypto flow](https://arxiv.org/abs/2607.09426), and [cost-aware combination of predictors with different persistence](https://www.nber.org/papers/w15205). Market/sample differences and accessible versions are recorded in the detailed reviews; none supplies a proven MEXC hybrid.

## Additional combination search and verification, 2026-10-29

This follow-up used parallel source reviews and checked each lead against the live queue, frozen lane ownership and available inputs. The ordering below is research priority, not estimated profitability.

| Priority | New combination lead | What the source actually supports | Project status and decision |
|---|---|---|---|
| 1 | DXY one-day BTC forecast + one fixed BTC time-series trend rule | Arain and Snudden's full open-access paper uses expanding daily VAR forecasts and an October 2021–February 2024 out-of-sample window. The DXY forecast's directional accuracy is 52.6% (p=.074) and its MSFE ratio is 1.019 (p=.808). Its BTC-spot sign strategy reports 146% gross cumulative return (paper-reported excess-profit p=.053) and 140% net after an assumed 0.2% per active trade; the below-threshold variant reports 218% gross (p=.007) and 200% net. The paper did not test a blend with trend. Its below-threshold formula still includes BTC returns on large-forecast days, so it is not a simple trade-to-cash gate. The paper does not report a correction for its 12 predictors and multiple trading variants. | Best new *signal-combination question*, not a verified blend. ICE's [official DXY catalog](https://developer.ice.com/fixed-income-data-services/catalog/ice-data-indices-currency-indices) lists historical/daily data through ICE channels and requires account access; the free Federal Reserve [H.10 release](https://www.federalreserve.gov/Releases/H10/) reports a broader dollar index for the previous business week on Monday, so it cannot reproduce same-day DXY timing. M095 tests a different equity-correlation signal. The project has no qualified BTC trend parent: R229's six-coin spot trend is NULL and M035's futures version remains PARTIAL. Do not substitute the broad index or start a historical test until a fixed comparator, properly timed licensed DXY series and new frozen spec exist. |
| 2 | Time-series momentum + cross-sectional funding carry, sized as one risk-weighted portfolio | An October 2026 practitioner report uses an 11-major daily Binance-perp panel (2021-05 to 2026-10), modeled 20 bp round-trip costs and settled funding. It reports component Sharpes 0.35 and 0.56, return correlation -0.07, and a 50/50 risk-weighted mix Sharpe 0.73 with 25% drawdown. Component 95% block-bootstrap intervals include zero; the mix has a -1.37 Sharpe in 2022. It omits the exact momentum rule and weight formula. The report also says long-low/short-high funding carry on a broader survivorship-free 676-contract universe lost 41% with a 75% drawdown in 2021–2024. | Strongest *direct blend claim*, but not reproducible and not grounds to search historical weights. R309's different fixed 50/50 MEXC/Lighter carry plus spot-trend mix is already NULL (457 days; 3/5 gates failed). R285 is the active, Claude-owned carry/flow/event portfolio and contains neither TSMOM nor spot trend; it has 6 book days and 0 final decisions as of its 2026-10-29 status. Leave R285 untouched. A future variant needs independently qualified parents, one fully specified risk rule, prospective common account data and no weight grid. |
| 3 | Extreme negative funding + completed prior market direction | An SSRN abstract reports +1.88% over the next 24 hours after extreme negative funding on up days versus -1.74% after down days, with a 3.59 percentage-point gap net of funding. | Hypothesis only: the PDF was inaccessible, indexed versions conflict on whether the sample has 3 or 13 coins, and the abstract does not verify event timing, selection or trading costs. R302's eight tested cross-sectional funding sorts are NULL; this event-direction interaction is distinct but requires a new forward spec and full source reconciliation first. |
| 4 | Short-horizon momentum × tail-risk rank (VaR or idiosyncratic volatility) | Mercik et al. examine 40 characteristics and 9,360 interaction sorts on weekly spot crypto from 2017–2023. The indexed full-sample table reports selected positive VaR×13-day-momentum and idiosyncratic-volatility×22-day-momentum rows. The broader out-of-sample result uses a rolling interaction-selection procedure; those specific table cells are not pair-specific OOS evidence. | Lower priority: extensive search, spot assets, liquidity-sensitive short legs and no perp funding/liquidation accounting. Related project work includes R217 volatility scaling, M017 liquidity-tier momentum and M181 volume-tier reversal; any exact pair would need its own capacity-first frozen rule and correction family. |

The full DXY paper is [here](https://onlinelibrary.wiley.com/doi/full/10.1002/for.70077); the blend report is [here](https://kquant.app/en/research/indicator-study/); the SSRN abstract is [here](https://papers.ssrn.com/sol3/Delivery.cfm/7520320.pdf?abstractid=7520320&mirid=1); and the interaction study is [here](https://doi.org/10.1016/j.irfa.2024.103809). Exact source access and limits are part of the evidence: DXY full text read; kquant report read but without a reproducible blend specification; SSRN PDF inaccessible; Mercik publisher preview/indexed manuscript only, with exact pair rows selected in-sample.

Execution-aware maker hybrids remain parked. Primary live studies show order-flow/cross-venue signals can improve passive-quote decisions in short tests, but the examples depend on unusually generous rebates and precise order lifecycle data; the project's MEXC fee assumptions do not support transferring those reported edges. A seven-cascade study does not provide a stable, tradeable open-interest/liquidation trigger. Options skew already has R307 NULL results; new expiry/gamma papers overlap M300/M308/M440 and existing expiry tests. Weekly CFTC positioning has a blocked home in M100; the options-positioning variant still needs a queue/alias check. No source-review finding changes a project verdict or licenses a return statistic.

## Parallel literature sweep, 2026-10-29

Six distinct searches covered macro/cross-asset signals, perp funding and basis, intraday flow/liquidity, options positioning, portfolio ensembles, and volatility/crash filters. These are source leads only. No project backtest/statistic was calculated, no lane was registered, and no live or frozen work was changed.

| Search track | Best lead found | What it supports and what remains unproven | Existing overlap / next constraint |
|---|---|---|---|
| Macro / cross-asset | Cheah et al., “Predictability of bitcoin returns” (2022), [journal DOI](https://doi.org/10.1080/1351847X.2020.1835685), [accepted manuscript](https://irep.ntu.ac.uk/id/eprint/41292/1/1374791_Cheah.pdf). | Recursive OOS daily BTC forecasts (2014–2019) identify 12-day volatility-scaled momentum and uncertainty predictors. A long-only forecast-to-BTC/cash allocation reports transaction-cost sensitivity using observed BTC spreads. This is a useful old spot benchmark; it does **not** test a momentum-plus-uncertainty blend, and the sample predates modern perps. The *Crypto Carry* appendix finds daily BTC carry correlations with equity, Treasury, oil and gold carry are insignificant, which motivates a diversification check but gives no alpha claim ([INFORMS supplement](https://pubsonline.informs.org/doi/suppl/10.1287/mnsc.2024.05069)). | Do not queue an untested macro blend from these papers alone. Any transfer requires point-in-time inputs and a newly specified, costed comparison; DXY access and the absent qualified BTC trend parent remain the earlier blockers. |
| Perp funding / basis | Kim, “Perpetual Futures as Predictors of Bitcoin Volatility,” [author manuscript](https://iksa.or.kr/file/download/12530), [publisher record](https://www.sciencedirect.com/science/article/abs/pii/S0927539826000939); and Shek, [funding-drag preprint](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7529458). | Kim adds average/absolute funding to HAR realized-volatility forecasts; the reported forecast advantage is strongest when the trailing perp/spot volume ratio is high. Shek reports slower funding-extreme correction in high volatility. Both motivate risk sizing or holding-period tests, not return alpha; neither reports executable strategy PnL or complete cost treatment. Kim's publisher issue is dated November 2026 and Shek's event threshold could not be verified from the accessible abstract. | Near M090 and R217/R242/R302/R305/R309. These are risk/timing questions only; a new trial would need a frozen parent, a fixed state definition, funding cash accounting, and identical dates/fees. |
| Intraday flow / liquidity | Rajendran & Singaravelu's [toxicity-score study](https://doi.org/10.1016/j.iref.2026.105876) and public [Zenodo artifacts](https://zenodo.org/records/21617204); Jeon's [event-window L2 study](https://arxiv.org/abs/2607.09230). | The toxicity score uses prior-second book/trade features and reports an illustrative tail-loss filter, but no executed strategy or fills. Jeon finds pre-event liquidity state helps predict post-event book stress, with a small incremental flow result for ETH; it reports no PnL and uses commercial historical L2 snapshots. The IREF issue date is December 2026, after this review date. | Toxicity is adjacent to R367 and is the more executable candidate if archived data and labels reproduce. Jeon is adjacent to CPT-BOOK-OFI / flow-context work, but historical L2 access is a blocker. Any overlay must be compared with missed-return cost and real fills. |
| Options / positioning | Han, [crypto-market volatility-risk paper](https://www.sciencedirect.com/science/article/pii/S0275531926001017); Atanasova et al., [aggregate illiquidity and crypto option returns](https://www.sciencedirect.com/science/article/pii/S1544612325012619). | Han reports intermediate DVOL-beta portfolios outperforming beta extremes, but the accessible record omits construction detail and neither perp costs nor a true holdout. Atanasova et al. link lower gamma-weighted option-maker inventory to wider option spreads; this is execution-state evidence, not perp directional PnL. | Partial overlap with M099 and M300/M308. Full DVOL portfolio mechanics are not accessible; reproducing aggregate gamma inventory needs historical quotes/Greeks/OI, then a frozen perp execution comparison. |
| Portfolio blends | Deprez & Frömmel, [2024 accepted manuscript](https://backoffice.biblio.ugent.be/download/01HY3C3S169G1N6QNYR55NZMFB/01HY60XZGZYHNQ6188MSVJT0SG), [journal record](https://biblio.ugent.be/publication/01HY3C3S169G1N6QNYR55NZMFB). | Among the reviewed sources, this is the strongest portfolio-selection template: monthly rolling selection among BTC technical rules with bootstrap/FDR controls, OOS 2014–2021, Bitstamp fees and bid–ask costs. Selected-rule portfolios improve Sharpe/drawdown measures, but absolute returns are generally not significantly higher than buy-and-hold; it is spot and does not establish an independent-sleeve perp blend. | Transfer the validation discipline (selection only on prior data, declared ensemble, costs) rather than its reported edge. R309 remains NULL; R285 remains the active owner-controlled prospective blend. |
| Volatility / crash filters | Kiefer & Nowotny, [2026 reversal preprint](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=6703978), with a coauthor's [cost synopsis](https://patrickkiefer.substack.com/p/the-cryptocurrency-reversal-cycle). | The authors report higher Sharpe for 8–10-week loser-minus-winner portfolios in a high-volatility subset. The full PDF was unavailable; cost figures come from the coauthor synopsis; the sample ends March 2026 without a clean future holdout. A separate negative-funding × prior-direction abstract reports a large 24-hour return gap, but its event rule, timing and fee treatment remain unverified and indexed versions conflict on sample composition. | Reversal is distinct from momentum but overlaps risk-managed momentum work; delisting, shortability, funding and impact are material. Funding-direction remains exploratory and overlaps R302/R309; do not promote either as a validated strategy. |

### Decision from this sweep

The best empirical evidence is for **how** to validate a combination (rolling, multiple-testing-aware selection with costs), not for a new profitable perpetual-futures blend. The closest actionable candidates are a score-only toxicity execution filter on one frozen alpha and a funding/volatility exposure or holding-period gate; each still needs a specific, pre-registered parent comparison and execution costs. Do not change R285 or reopen tested nulls from source claims alone. The direct carry-and-macro results are not interchangeable with a new combined rule, and the weaker preprints should stay in the source review until their full methods and sample definitions can be checked.

## Deep batch decision after primary-source reconciliation

Nine source refinements are now in the [canonical intake manifest](../../research/intake/deep_leads_batch_20261029.json),
source cards SRC26-032–040 and the existing queue. Full bodies and indexed excerpts are distinguished there.
No new strategy rows, market statistics, reserved reads or prospective days were added.

| Work order | Existing lead | Decision and next concrete deliverable | What would disconfirm or block it |
|---|---|---|---|
| 1: finish the input question | M090, displayed funding versus last settled | Complete the exact-event, on-time input adapter and paired-loss specification in the [implementation handoff](PROSPECTIVE_LEADS_DRAFT_20261029.md). Keep a fitted DAR challenger outside this first comparison. | No reliable publication/clock evidence, no exact settlement match, or no incremental forecast value. A forecast pass still earns no cash-return claim. |
| 2: fresh return evidence | M042/R304, using the R305 follow-ups already chosen | Prioritize the long-leg/equal-weight hedge and protected-short variants named in [R305](../../experiments/mlaudit_v1/FINDINGS.md). Finish the missing-metrics and MEXC execution audit before registering or scoring them. | Missingness drives the ranking, executable constituents fail coverage, or funding/fees/margin erase the result. Keep the original model and all variants separately identified. |
| 3: complete the newly identified event source | M440, expiry OI and reversal | Reconcile the final Weiss et al. paper's state and cost definitions against the recorded chain schema. Draft one primary post-expiry question with time-of-day controls. | Full mechanics remain unavailable, the pre-event state cannot be authenticated, or the apparent effect reduces to a clock effect/already-tested expiry rule. |
| Later, one explicit proxy family | Weekly momentum × residual local flow | Retain the existing three-book parent/flow/joint comparison from the factor review. It is an adaptation requiring fresh data and a short-risk model. | Too few eligible corner names, no paired improvement over momentum, or losses under actual execution and squeeze costs. No percentile or benchmark switch. |
| Execution only | M082 quarter-hour timing | Consider a bounded timing comparison on fixed parent tickets. Park standalone taker trading; a long-horizon regression is not an OOS trading system. | No improvement in total execution shortfall after delays, skipped trades and opportunity cost; no authenticated parent tickets or books. |
| Unchanged reserve lead | M322 panic basket | Keep the existing breadth/basket constants and finish the funded-account, comparator and publication requirements in the handoff. | Insufficient warm-up/basket coverage, incomplete marks or no incremental return versus the unconditional basket. Do not read reserved 2020 opportunistically. |

### What changed in the evidence

The final [funding-forecast record](../../research/intake/cards/SRC26-032.md) is now identified, but its full economic-cost
implementation remains unread. That improves attribution without qualifying a MEXC model.
The [expiry paper](../../research/intake/cards/SRC26-033.md) resolves the first unnamed M440 reference.
The [Hoang–Phan activity paper](../../research/intake/cards/SRC26-040.md) resolves the second and supplies a clock/activity
control, not a directional-profit result. The quoted expiry counts and a net trading rule remain unverified.

The [quarter-hour review](../../research/intake/cards/SRC26-037.md) separates the short OOS forecast from the full-sample
medium-horizon association. The [world-flow version check](../../research/intake/cards/SRC26-038.md) also prevents mixing the
conference and final samples or calling local taker flow a replication.
The [selection-paper card](../../research/intake/cards/SRC26-036.md) supports a prior-only comparison protocol, without
establishing a new absolute-return edge here.

The [cross-venue accrual review](../../research/intake/cards/SRC26-034.md) and
[guarantee/timing review](../../research/intake/cards/SRC26-035.md) make settlement cash a prerequisite to carry claims.
The [protocol-version card](../../research/intake/cards/SRC26-039.md) records the Drift-to-Velocity documentation redirect;
current help text cannot authenticate the older paper's deployed rules.

### Own experiment contracts to finish before freeze

For M090, publish both forecasts before the same decision. The primary proposed loss difference for event e is
`d_e = (display_e - settled_e)^2 - (previous_e - settled_e)^2`; a negative mean favors the display.
Direction accuracy is secondary. This is rate-error skill, not capital return. The 90-event/30-date gate is
coverage only: inference, power and a single-look guard still need an explicit dependence-aware contract.

For the residual-flow hybrid, compare actual accounts on identical future dates with the momentum-only and
flow-only parents, cash substitution and matched exposure. Keep the initial allocation of rejected names in cash.
The proposed quintiles and residualization are fixed design choices already disclosed; no historical grid earns
fresh confirmation. Funding is charged on actual held quantities, and short losses cannot be silently capped.

For M440, the state must be fixed before its outcome begins. A candidate observable state is expiring OI in a
single preregistered ATM band divided by total BTC-option OI from one pre-07:00 snapshot; the band, units and
snapshot deadline must be frozen. Keep 08:00–10:00 as a proposed primary post-expiry horizon and the existing
other horizons in the disclosed secondary family. Pre-expiry return can only condition a decision made after
08:00. Public OI does not identify dealer gamma. Freeze one sample/selection/inference rule and same-clock
controls before any outcome analysis; no source card automatically authorizes this test.

Any timing overlay must keep the parent's target quantity and common terminal mark fixed. A delayed or skipped
trade carries opportunity cost, and a maker quote is not a fill. A cost reduction could improve an existing
account without creating a new return predictor. These are finite next implementations, not new profitable
strategies or permission to activate an unfrozen lane.

## Reels and TradingView community follow-up

The owner supplied two reels, then requested community strategies and systematic combinations. The
[source manifest](../../research/intake/reels_tradingview_batch_20261029.json) retains six source refinements, exact versions,
access failures and receipt hashes. Public Pine access was confirmed as `open_no_auth` for all three retrieved
scripts. No closed/invite-only source was requested, login bypass attempted, paid access purchased or
third-party code republished. Full source reading is separate from compilation and market validation.

| Lead | Research judgment | Evidence still needed |
|---|---|---|
| [ATrain IV Walls](../../research/intake/cards/SRC26-041.md) | A potentially useful level hypothesis; weakest reproducibility of this group. The cover's win-rate label is insufficient to rank profitability. | Exact generator and publication timestamps, full rules, all losing trades, conversion/cost model. Video/audio remain unavailable. Related vendor descriptions do not authenticate the reel. |
| [Benny / TradeX ORB](../../research/intake/cards/SRC26-042.md) | More concrete than the wall claim, but the current publication is not a frozen reproduction of the reel. | Exact revision, settings, trade export and fill/cost assumptions. Keep simulated reports separate from live-account evidence. |
| [QQQ paper parent](../../research/intake/cards/SRC26-043.md) | A precisely described but different entry; useful as a replication reference. | Validated ETF/minute inputs and realistic execution. Its first-candle-direction entry is not a close-confirmed range break. |
| [Community ORB/VWAP/ATR strategy](../../research/intake/cards/SRC26-044.md) | Inspectable components with material implementation choices. | Correct and name any adaptation; chart defaults do not prove fills or returns. |
| [Community ORB/VWAP/volume signal](../../research/intake/cards/SRC26-045.md) | Best specified component candidate in this small intake, as a research judgment. | It lacks an account/exit model; close-time signal and VWAP anchoring need a causal contract. |
| [Manual-IV rails](../../research/intake/cards/SRC26-046.md) | Transparent volatility-band proxy, not ATrain's model or verified gamma. | Historical IV known then, causal anchor, physical calibration, comparator and economics. |

### A finite combination family, not an open-ended profitable-curve search

This is an **own proposed adaptation**, not a frozen PREREG or source replication. Its purpose is to find out
whether two observable filters improve the same ORB parent. The community signal is long-only, so the first
comparison stays long-only. Do not quietly add shorts, retests, more sessions or a grid of exits.

1. Form one 09:30–10:00 **America/New_York** range from complete one-minute observations. After 10:00 and
   before 11:30, create one parent ticket at the first completed one-minute close above its high. Use the
   official trading calendar, including DST, holidays and early closes; an incomplete opening range is missing.
2. Make four accounts: parent; parent with VWAP filter; parent with volume filter; parent with both filters.
   Evaluate all filters on that same first parent ticket. A rejection stays in cash for the session; it does
   not wait for a later better-looking entry. This intentionally differs from the source indicator's first
   qualifying entry. Define VWAP explicitly from session-open typical prices and actual venue volume; freeze
   its units. The volume comparison is the ticket bar versus 1.5 times mean per-minute opening-range volume.
   The source's upper-half-close condition is excluded from this initial family rather than another tuned knob.
3. Give all arms the same proposed $1,000 notional cap, cash reserve and entry opportunity at the **next**
   executable minute, with current spread/fees and latency. Fix the stop at the opening-range low and otherwise
   close at the session end; no target/ATR/trailing optimization. If executable entry is at/below the stop,
   skip the shared parent ticket. A gap cannot be filled at an unavailable stop price. Missing marks/exits,
   intrabar ordering, capital/margin and liquidation handling must be specified before implementation.
4. Pair **calendar-day** returns, including cash/no-trade days, and compare each filter with the parent and
   the joint account with both single-filter accounts. Match capital and cost rules at 1x/2x/3x. Report
   turnover, coverage and break-even cost; a higher win rate or conditional mean alone does not select a winner.
5. Freeze the instrument/venue/data manifest, one training/selection schedule and untouched final dates before
   any market evaluation. Count all four arms and any implementation alternatives that are actually searched;
   a family correction must cover the complete search and disclose the much larger prior program. Use
   dependence-aware inference fixed in advance. Repeated community browsing is also idea selection, not an
   untouched strategy universe. These are design choices, not a completed power/inference specification.

The blocking choice is an authenticated **index** instrument and executable data, not another indicator.
M206's old hourly-data note is not proof that minute data is available in this workspace. M213's ETF/CME route
and M320's reported LSE/index-perp inputs require provenance and contract validation. R290 already tested
crypto OR15 with real versus placebo session anchors and returned NULL; do not relabel that parent as a new
independent discovery. A different index/filter rule is untested and needs its own lane, not a reinterpretation
of that result. No reserved 2020 data was read.

An eventual IV overlay should be a separate question after numerical walls exist. First compare a
timestamped IV band with a realized-volatility band at matched coverage, then test any improvement in the
fixed parent's net account. Combining unverified walls with a fitted breakout now would hide which component
helped. Broad parameter searches can be useful in the training stage, subject to a declared budget and full
trial accounting; the best curve in such a search is not confirmation. The deep batch's M090/R305/M440 work
order remains in place while these new source/data gaps are resolved.
