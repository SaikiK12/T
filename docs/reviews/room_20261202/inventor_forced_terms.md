# Inventor report: forced-flow terms for the BTC/ETH perp equation (2026-12-02)

Scope: five candidate terms beyond D (dealer hedge) and the gamma feedback. Each is a flow whose sign and timing come from public rules. Read-only on the repo.

**Prior nulls.** dealerflow_v1 (R292): "**Verdict: NULL.**" (`experiments/dealerflow_v1/FINDINGS.md:3`). optflow_v1 (R295): "**No pass, and no significant opposite sign.**" (`experiments/optflow_v1/FINDINGS.md:9`). charm_expiry_v1 (R296): "No pass, and no significant opposite sign. The largest |t| in validation is 1.55." (`experiments/charm_expiry_v1/FINDINGS.md:11`).

## Terms

**1. Liquidation cascade (kappa term).**
- Mechanism: when price falls, long positions near their liquidation price are closed by market sells, so the forced flow has the move's sign and grows with dP. This is a short-gamma-like feedback, so it enters kappa.
- Formula: F_liq(dP) per 1% down move = liquidation notional with liquidation price inside that 1% band (not observed directly). Proxy from held data: the OI drop in hours with a down move of 1% or more.
- Data: `data/metrics_1h/BTCUSDT.parquet` (column `oi_value`; provenance `docs/provenance/metrics_1h.json:3`, "data.binance.vision USD-M metrics (open interest...)"). Liquidation stream: `data/rawtape/liq/` holds Bybit `allLiquidation` for about one week only (`docs/provenance/rawtape.json:5`, "2026-10-28T20:09Z to 2026-11-06T14:38Z"). Free history: not verified; Binance `forceOrder` and Bybit `allLiquidation` are live streams.
- Fermi size (computed on BTC, 2021-01..2026-09 overlap, median hourly quote volume $427.5M): median OI drop in the 1,988 hours with return at or below -1% is $46.5M, or **0.11 of hourly volume** (computed). OI drop includes voluntary closes, so the liquidated share is **assumed 20-50%**, giving 0.02-0.05 of hourly volume per 1% move (assumed).
- Tested: partly. R206 "fade Gate liquidation spikes" is `DONE,NULL` (`registry/rounds.csv:30`). R252 "Fade liquidation-cascade proxies" is `DONE,NULL` (`registry/rounds.csv:75`). R255 cascade-count timing is `DONE,NULL` (`registry/rounds.csv:77`). M176 is `TESTED` (`registry/methods.csv:177`). All tested it as a fade rule. None tested it as an F/kappa input to the price equation.

**2. Quarterly COIN-M expiry unwind (F term, scheduled).**
- Mechanism: cash-and-carry books (long spot or COIN-M, short dated future) close at expiry; the hedge leg on USD-M perps is bought or sold at a known date.
- Formula: sum over expiring contracts of the matched hedge notional, in the expiry hour.
- Data: `data/coinm_1h` (held; `docs/provenance/coinm_1h.json:3`, data.binance.vision). Open interest of dated contracts is not held in `data/metrics_1h` (USD-M only).
- Size: **assumed**, per expiry, 0.1-0.5 of hourly volume. Not computed.
- Tested: R301 quarterly basis is `DONE,NULL` (`registry/rounds.csv:120`, "M170 closed as a perp signal"). M170 is `TESTED` (`registry/methods.csv:171`). The expiry-hour flow itself was not tested.

**3. Stablecoin mint (F term, one-off event).**
- Mechanism: a large USDT mint brings cash that may be deployed into BTC. This is cash arrival, not a forced trade, so the sign is unknown.
- Data: held in `experiments/usdtmint_v1/events.csv` (columns `chain,block,ts_ms,amount_usdt,tx`). The `data/usdt_mints` folder named in `docs/provenance/usdt_mints.json:2` is absent from this checkout.
- Size (computed): 262 events, median $1.0bn, mean $0.91bn. Per event that is **2.7x** the full-history median hourly volume of $368M (computed).
- Tested: R460 "M512 BTC after Tether USDT mints" is `DONE,NULL` (`registry/rounds.csv:247`); "Holm p 0.40" for D1. R488 USDe supply is `DONE,NULL` (`registry/rounds.csv:275`). M192 stablecoin z-score is `BLOCKED` (`registry/methods.csv:193`).

**4. Margin-tier increase at an exchange (F term, scheduled notice).**
- Mechanism: a higher maintenance-margin tier forces accounts to cut positions by a known deadline.
- Formula: sum over affected accounts of the required reduction, at the notice's effective time.
- Data: not held. Free source: venue announcement pages (not an API, assumed).
- Size: **assumed**, unknown; the lab's proxy is M400, a MEXC notice short (`registry/methods.csv:316`, status `BLOCKED`).

**5. ETF creation and redemption (F term, daily).**
- Mechanism: authorized participants buy or sell spot BTC to match creations and redemptions, at a daily NAV fixing.
- Data: not held (`data/cboe` holds volatility indices only). Free source: issuer daily holdings (assumed).
- Size: **assumed**, unknown.
- Tested: the fixing-hour test M304 is `QUEUED` (`registry/methods.csv:276`). M279 headline ETF events is `BLOCKED` (`registry/methods.csv:254`).

**Rejected: funding settlement.** Funding is a transfer between longs and shorts, not a market order, so it forces no trade. Its capture test is M135, `TESTED`, R223 NULL (`registry/methods.csv:136`).

## Ranking by size relative to hourly volume, times data held

| Rank | Term | Type | Size (per hourly volume) | Data held | Note |
|---|---|---|---|---|---|
| 1 | Liquidation cascade | kappa | 0.11 proxy (computed); 0.02-0.05 assumed | yes, proxy | sign known: sells on down moves |
| 2 | Stablecoin mint | F | 2.7 per event (computed) | yes | not forced; sign unknown; NULL |
| 3 | COIN-M expiry unwind | F | 0.1-0.5 assumed | partly | tested only as a perp signal |
| 4 | Margin-tier notice | F | assumed | no | venue-specific |
| 5 | ETF creation | F | assumed | no | spot, not perp |

## First term to add: liquidation cascade (kappa)

It is the only candidate whose sign, timing and scaling with dP are all known, and whose size relative to volume is measured from held data. The lab tested it only as a fade rule (R206, R252, R255), never as a forced-flow input to kappa.

**Cheapest decisive test.** Regress the next-hour return on the held OI-drop proxy times the down-move indicator, against a placebo of OI drops in non-liquidation hours. Validate the proxy on the one-week Bybit `allLiquidation` stream in `data/rawtape/liq/`. Kill rule: the term adds nothing to a base model (a sign-consistent t below 2.5 on validation, as the lab's own bar).

**Weakest links.** OI drops include voluntary closes; the one-week liquidation stream is too short for a full test; the liquidated share (20-50%) is assumed.

**Assumed** is labelled wherever it appears above. All other numbers are computed on the held files named.
