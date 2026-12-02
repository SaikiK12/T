# Audit A: BLOCKED methods whose blocker is now resolved by held data

Date: 2026-12-02. Batch: 60 methods from registry/methods.csv. Held data: the folders under data/ as listed on 2026-12-02, plus docs/provenance/*.json heads. No journal folders opened. No recursive grep over experiments/ or data/. Parquet was read for column names and date ranges only.

Data hygiene finding (affects several rows): many provenance files name a folder that is NOT present under data/ in this checkout. These were not counted as held: data/klines_1m, data/klines_1m_tape, data/tradfi_perps, data/mexc_tradfi, data/mexc_stock_post, data/edgar_earnings, data/databento/cmelead (and data/cmelead), data/xyz_ns, data/cryptomon, data/ltroll, data/hip3stock, data/settlehop_1m, data/settle_ticks, data/rebalfront, data/tltcarry, data/usdt_mints, data/binance_recent, data/binance_options, data/bookDepth_1h, data/deribit_atm_windows, data/unlocks (only data/recorders/unlocks exists). If these exist elsewhere (for example a local vault), the owner should confirm, because M055, M051, M213 and M073 would move.

## Table

id | method (short) | blocker as the row states it (methods.csv line) | data now held that could resolve it | verdict | cheapest next step

M047 | Basis-premium arb (C09) | "Blocker: spot klines for top-50" (L48) | data/spot_1h: 482 Binance spot pairs, hourly, 2017-08 to 2026-09 (docs/provenance/spot_1h.json, recorded 2026-10-20; 273 files have holes) | RESOLVED (klines). R324-R326 touched accounting only | Rerun the premium > round-trip trigger on spot_1h with premiumIndexKlines_1h; check holes first.

M051 | TradFi perp tracking (H-OBB1) | "reference closes ... exist in the LSE vault (local only)" (L52) | data/macro/sp500.parquet and nasdaq.parquet (FRED daily, 2016-12 to 2026-11); data/databento/es_1h; data/xyz_premium and xyz_wknd (Hyperliquid equity perps). Binance and MEXC TradFi perp folders absent | PARTLY | Compare xyz equity perps with single-stock closes; single-stock closes are not in data/.

M053 | Calibrated up-probability | "N frozen score (R227) and prospective dates" (L54) | none found | STILL BLOCKED | none without the frozen score.

M054 | Kronos candle model | "N model weights ~300 MB" (L55) | none found | STILL BLOCKED | owner's yes on weights.

M055 | 15-min taker-imbalance reversal (C10) | "N 15 m klines (small download; owner's yes)" (L56) | data/klines_5m: BTCUSDT and ETHUSDT, 2023-01 to 2026-09, with taker_buy_volume; three aligned 5-min bars give each 15-min bar. data/klines_1h: 901 symbols with taker_buy_volume | RESOLVED for BTC and ETH only (alt 15-min not held) | Aggregate klines_5m to :00/:15/:30/:45 bars and rerun the reversal at 5 bp round trip, with R185 (1-h analog) as reproduction.

M056 | Binance vs MEXC price dislocation (Makarov and Schoar) | "Blocker: MEXC history download." (L57) | data/mexc_hist: klines_1h for 566 symbols, index_price_1h and funding, 2025-04 to 2026-10 (provenance 2026-10-20); data/klines_1h for Binance | RESOLVED | Build the gap series on shared symbols and test it as a signal; the old blocker is gone.

M058 | Two-sided market making (A-S) | "N quotes and queue data; live L1 recorder (owner's yes)" (L59) | data/hft/book: BTC and ETH L1 (bid, ask, sizes), 7 days 2026-10-28 to 11-05; data/rawtape/bbo: 4 symbols, 4 windows; data/recorders/mexc_ticker: bid1/ask1, 13 days | PARTLY | Simulate quoting on hft/book (7 days); a live recorder is still needed for months.

M061 | Upbit listing notice short (old E04) | "N Upbit notices (268) not held" (L62) | none: data/recorders/notices holds Binance listing, delisting and news only (0 Upbit rows); data/upbit_hist holds candles only | STILL BLOCKED | Scrape the Upbit notice list (small); upbit_hist first candle is only a weak proxy.

M062 | Bithumb/Bybit spot listing to Binance perp (old R166) | "N notices not held" (L63) | none for notices; data/bithumb_hist candles (367 open files) give first-candle dates as a proxy | STILL BLOCKED (proxy only) | Fetch Bithumb and Bybit notices; use bithumb_hist first candle as a stated proxy meanwhile.

M063 | Copy-leader persistence (C02) | "P one 30 d snapshot; 180 d list not collected" (L64) | none found | STILL BLOCKED | Forward collector (HAND).

M064 | Copy-crowd fade (C03) | "N live-only positions" (L65) | none found | STILL BLOCKED | none without visible positions.

M065 | Hyperliquid top-trader persistence (C04) | "persistence needs our own dated snapshots" (L66, note) | data/hyperliquid: candles and funding only; no leaderboard or position snapshots | STILL BLOCKED | Schedule scripts/scrape_hyperliquid.py (owner's yes for 40 MB daily fetch).

M066 | Lead-trader PnL as beta times leverage (C21) | "N position histories (4.5 months, survivors) not held" (L67) | none found | STILL BLOCKED | none.

M067 | Entry timing from old chase arms | "N old signal code (not in repo)" (L68) | klines_1h and metrics_1h held; the rules are absent | STILL BLOCKED (code, not data) | Write the arm rules from the old results, then run on klines_1h.

M068 | Taker long at 4 h bar when >= 8 of 173 fire (old R157) | "N firing rule not written in repo" (L69) | klines_1h, fundingRate, metrics_1h (taker ratios) | STILL BLOCKED (rule absent) | Write the firing rule first.

M069 | Pre-cascade positioning (old F5) | "P Gate liquidations held; old cascade list not in repo" (L70) | Gate liquidation folder not found: data/gate_hist has raw, open and reserved only; no provenance names liquidations. Location unclear | STILL BLOCKED (cascade list absent; liquidation location unclear) | Ask the lab which folder holds the Gate liquidations.

M070 | Daily liquidation z fade on Coinalyze (old R158) | "N Coinalyze (not in repo); Gate version held" (L71) | Gate version held | ALREADY TESTED (R206, Gate hourly, NULL) | Close the Coinalyze variant; not held.

M071 | Coinalyze crowding z (old R160) | "N Coinalyze (not in repo)" (L72) | data/metrics_1h: Binance OI and top-trader ratios (not Coinalyze) | STILL BLOCKED | Test metrics_1h only as a labelled substitute, not as M071.

M072 | Short before 1% cliff unlock (old R159) | "N unlock calendar" (L73) | data/recorders/unlocks: daily snapshots 2026-10-20 to 11-06 (13 files). The DefiLlama emissions copy named in provenance (data/unlocks, 2026-10-20) is absent | PARTLY | Parse the emissions snapshots for 1% cliffs and dates; past cliffs need the absent copy.

M073 | Resting bid ladder in cascades (old U4) | "N order-book depth in cascades" (L74) | provenance names data/bookDepth_1h (Binance depth, ends 2025-12-31) but folder absent; data/rawtape rpibook for a few hours; spot_1h is hourly | STILL BLOCKED | Locate bookDepth_1h; even then it does not reach the cascade window.

M074 | Chart-pattern family (old R171-R173) | "N rules not in repo" (L75) | klines_1h; rules absent | STILL BLOCKED | Family closed in the old session.

M075 | Recent-winner walk-forward (old R174) | "N grandgrid rules not in repo" (L76) | klines_1h and metrics_1h; rules absent. Overlaps R184 (pending) | STILL BLOCKED | Frozen rule set from battery_v1.

M076 | MoksNQ ICT (old R176) | "N rules not written in repo" (L77) | klines_1h; databento es_1h (hourly ES) | STILL BLOCKED (rules absent) | Write the four rules from a primary spec.

M077 | Session flow (old R177) | "N rules not in repo" (L78) | klines_1h (session timing possible) | STILL BLOCKED (rules absent) | Write rules first.

M078 | 138 frozen rules over 173 alts (old X30) | "N rules not in repo" (L79) | klines_1h; rules absent. The 138 rules are trials not in the registry | STILL BLOCKED | Count the trials if re-run.

M079 | Leverage x35 with call sheet (old mandate) | "N margin and liquidation sim not built" (L80) | inputs held: data/markPriceKlines_1h, klines_1h, fundingRate | STILL BLOCKED (the blocker is a build, not data) | Build the margin sim on the held inputs.

M080 | Old E07 SCATTERED gate (R153) | "N old repo rule" (L81) | none | STILL BLOCKED | Owner decides on old repo files.

M081 | Signed aggressor flow (one definition) | "Forward capture, or an owner-approved download." (L82) | data/klines_1h: taker_buy_quote_volume and quote_volume, 901 symbols (bar-level signed flow). data/hft/trades: trade level, 7 days | PARTLY | Run the definition on klines_1h at 1 h now; trade level needs hft or the owner's yes.

M082 | Quarter-hour opening imbalance (C11) | "N aggTrades" (L83) | data/klines_5m BTC and ETH taker_buy_volume (2023-01 to 2026-09) as a bar-level stand-in; data/hft/trades 7 days | PARTLY | Compute :15, :30, :45 bar imbalance from klines_5m; aggTrades for exact opening prints.

M083 | Large-print scalping (C01) | "N aggTrades (large; owner's yes)" (L84) | data/hft/trades: 7 days; rawtape trade windows | PARTLY (7 days) | Pilot on hft/trades; full history needs the owner's yes.

M086 | Cross-venue signed flow, 11 fiat markets (Anastasopoulos) | "N multi-exchange trade data" (L87) | data/tape/binance and tape/mexc trade folders (USDT markets); no fiat markets | STILL BLOCKED | Fiat-market trades not held.

M087 | Queue-position fill model | "N tick L2/L3" (L88) | data/hft/book: L1 quotes, 7 days, BTC and ETH; data/rawtape kbook (partial) | PARTLY (pilot) | Pilot queue model on hft/book; no L3 held.

M088 | Sub-second replay (NautilusTrader) | "N tick data" (L89) | data/hft/book and trades, 7 days; data/rawtape rtt | PARTLY (pilot) | Replay 2026-10-28 to 11-05; hourly scale already measured (R213).

M089 | MEXC OI and L/S recorder | "N forward polling not running" (L90) | data/recorders/mexc_ticker: t_holdVol per snapshot, 13 days 2026-10-20 to 11-05, with gaps | PARTLY | Keep polling; 30 days needs continuity to about 2026-11-19; check gaps.

M090 | MEXC next-funding revision | "no forecast can be validated yet" (L91, note) | data/recorders/mexc_ticker: f_fundingRate and f_nextSettleTime (about 25% of hours); data/mexc_hist/funding: settled rates; data/m090_content_v2 (archive) | ALREADY TESTED in part (R373/R374: adapter and archive, no eligible forecast). PARTLY on data | Join displayed mexc_ticker rate with mexc_hist settled rate; check continuity first.

M091 | Exchange-wallet netflow | "N on-chain wallet labels" (L92) | data/recorders/wallets: 12 dated folders 2026-10-21 to 11-06, columns ts, venue, coin, chain, deposit, withdraw. No provenance file; no label list | PARTLY (venue flows, 2 weeks, no labels) | Audit the recorder source and labels before any test.

M092 | Token supply, addresses, holders, Trends | "N on-chain and search series" (L93) | data/coinmetrics (community API, 903 open files, 2026-10-21); data/macro btc_addresses, usdt_mints (events) and stable_total | PARTLY | Use coinmetrics addresses and supply; holder concentration and Google Trends not held.

M094 | Macro stress lambda_m (MacroHFT) | "N macro series (FRED/BLS) not held" (L95) | data/macro: DGS2, DGS10, T10Y2Y, DFF, VIX, HY spread, breakevens, NFCI, STLFSI, RRP, M2, fed assets; no CPI found | PARTLY | Map the stress series into lambda_m; CPI and vintage timestamps absent.

M095 | Equity-crypto stochastic correlation (Yae and Tian) | "N equity index series" (L96) | data/macro/sp500.parquet (FRED SP500, 2016-12 to 2026-11), nasdaq.parquet (FRED NASDAQCOM); data/cboe VIX and VXN | RESOLVED | Daily-return correlation with crypto from klines_1h, on sp500 and nasdaq.

M096 | News feed leads price (500+ feeds) | "N news archive" (L97) | data/recorders/notices/articles: 442 exchange announcements, not a news feed | STILL BLOCKED | Owner-approved archive.

M097 | Geopolitical indices (World Monitor) | "N index archive" (L98) | none found | STILL BLOCKED | Archive needed.

M098 | Prediction-market prices | "N prediction-market archive" (L99) | none found; the row says acquisition is not legal for the owner | STILL BLOCKED | Read-only public prices only, if allowed.

M100 | CFTC leveraged-money changes (Baur and Smales) | "N CFTC series not held; weekly release lag" (L101) | data/macro/cot_crypto.parquet: CFTC COT for BTC and ETH contracts, lev_money long, short and spread, 1,967 rows 2017-12 to 2026-11, with available_t (release time) | RESOLVED | Test lev_money net change against BTC returns using available_t as the lag.

M101 | Rolling-window selection (StepM) | "Family must be frozen first (750,960 candidates)" (L102) | klines_1h and metrics_1h held; family not frozen | STILL BLOCKED (freeze, not data) | Freeze the family.

M102 | TradingAgents LLM pipeline | "N dated news, social and fundamentals archive" (L103) | none found | STILL BLOCKED | Archive plus LLM calls.

M103 | LLM sentiment screen | "N social and news archive" (L104) | none found (notices/articles are exchange announcements) | STILL BLOCKED | Archive needed.

M104 | Fundamentals analyst | "Not applicable to perpetuals." (L105) | data/defillama protocol TVL and fees held; edgar_earnings absent | STILL BLOCKED (not applicable) | none.

M105 | Trading-R1 RL trader | "Technical report only linked" (L106) | none | STILL BLOCKED | none.

M106 | PPO RL trader (TensorTrade) | "policy grammar not frozen" (L107) | klines_1h held | STILL BLOCKED (grammar) | Freeze grammar.

M107 | DDQN MacroHFT agents | "paper's LOB inputs not held" (L108) | klines_1h; rawtape bbo and rpibook, a few hours | STILL BLOCKED (LOB inputs) | Frozen grammar and compute.

M108 | Battery adaptive selection (R184) | "Draft not frozen." (L109) | klines_1h, metrics_1h; R184 PLANNED, draft disagrees with code on 10 points | STILL BLOCKED (freeze) | Fix the draft to match the code, then freeze.

M109 | Regime fracture landscape | "Formulas are stripped" (L110) | none | STILL BLOCKED | Formulas needed.

M173 | MEXC fair/index deviation (SCOUT A5) | "N MEXC kline/index_price and fair_price history" (L174) | data/mexc_hist: index_price_1h and klines_1h, 2025-04 to 2026-10. No fair_price series found | PARTLY | Test index-vs-kline basis now, labelled as index-only; fair_price needs a fetch.

M177 | Insurance fund and ADL recorder | "N recorder (history about 7 days)" (L178) | none found (no insurance or ADL folder) | STILL BLOCKED | Start a recorder now.

M187 | MEXC-vs-Binance hourly gap reversion (SCOUT D26) | "N MEXC kline history (owner's yes)" (L188) | data/mexc_hist/klines_1h (566 symbols, 2025-04 to 2026-10) and data/klines_1h (Binance) | RESOLVED | Run the hourly gap z and next-hour reversion on shared symbols; reproduce the one-day check first.

M190 | Listing-announcement fade (SCOUT E30) | "N announcement catalog (small public scrape)" (L191) | data/recorders/notices/binance_listing.csv: 2,293 rows, release times 2017-07 to 2026-10; data/events/listings/events.csv: 7,178 events (gate, mexc, bitget, okx, kucoin, hyperliquid, dydx, lighter). No Upbit or Coinbase catalog | PARTLY | Join Binance listing times to mexc_hist klines_1h for coins on MEXC; test days +1 to +3. Upbit and Coinbase still missing.

M192 | Stablecoin supply z-score (Griffin-Shams) | "DefiLlama stablecoins API (small)" (L193) | data/macro/stable_total.parquet (2017-11 to 2026-11), stable_usdt, stable_usdc (DefiLlama per data/macro/manifest.json) | RESOLVED | Weekly z-score from stable_total against klines_1h market returns.

M212 | Intraday momentum, US500 and USATECH (Gao et al.) | "N Dukascopy 1m (phase 2, owner's yes)" (L213) | data/databento/es_1h: ES hourly, GLBX, 35 files, pulled 2026-11-24, from 2010-06. No 1-min index. Binance QQQ and SPY 1-min (tradfi_perps) absent | PARTLY | Approximate the prior-close-to-10:00 sign on ES hourly bars as a pilot; an exact test needs ES 1-min, which the owner's Databento account can pull after a metadata cost check.

M213 | 5-min opening range breakout, NQ/ES | "N Dukascopy 1m (phase 2, owner's yes)" (L214) | same as M212 (ES hourly only) | PARTLY (hourly only) | Pull ES 1-min via Databento (cost check first) to run the 5-min OR rule.

M217 | FX real effective rate change (Asness et al.) | "N BIS real effective exchange rates (small)" (L218) | data/macro/usd_broad.parquet: FRED DTWEXBGS, a nominal broad dollar index, not a REER | STILL BLOCKED (the nominal index is not a substitute) | Fetch BIS REER (small).

## Top candidates

1. M047 (RESOLVED): data/spot_1h holds 482 Binance spot pairs, hourly, which is exactly the named blocker. Also rerun the premium trigger on premiumIndexKlines_1h.
2. M056 (RESOLVED): data/mexc_hist klines_1h (566 symbols) plus data/klines_1h give the Binance vs MEXC gap directly.
3. M187 (RESOLVED): same pair as M056, and the hourly gap reversion is a direct test. The one-day check is the reproduction.
4. M100 (RESOLVED): data/macro/cot_crypto.parquet holds leveraged-money positions with a release-time column (available_t), so the weekly lag is handled.
5. M095 (RESOLVED): sp500 and nasdaq daily series are held with FRED provenance.
6. M192 (RESOLVED): stable_total is held and the stablecoin z-score needs only that.
7. M055 (RESOLVED, BTC and ETH only): klines_5m taker volume aggregates exactly to 15-min bars; alt coverage is not held.
8. M081 (PARTLY): klines_1h taker volumes give a bar-level version of the signed-flow definition now; trade level still needs hft or the owner's yes.
9. M190 (PARTLY): Binance listing times plus mexc_hist fades are testable now; Upbit and Coinbase catalogs are missing.
10. M212 and M213 (PARTLY): ES hourly is held; the 1-minute test needs a Databento pull that the owner can authorize after a cost quote.
11. M173 (PARTLY): index price is held, fair price is not.
12. M094, M092, M091, M089, M051, M072 (PARTLY): each has a usable subset; each row names the missing piece.

Checked and not resolved: M053, M054, M061, M063-M068, M074-M080, M096-M098, M101-M109, M177, M217 (no held data for the named blocker). M070 is already tested (R206). M090 is partly tested (R373/R374) and its data is partly held.
