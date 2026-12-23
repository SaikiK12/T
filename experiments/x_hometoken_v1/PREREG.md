# PREREG: x_hometoken_v1, does a venue's own token pay a funding premium on its home venue (H-HOME), and can the owner earn it?

Freeze with `lab.prereg.freeze()` before running anything. After that this file is never edited.

- **Registry id:** R866
- **Owner (single writer):** Kiro unit HOMETOKEN, branch `kiro/w12-hometoken`
- **Date registered (UTC):** 2026-12-23

One registry row (R866) for the lane. T1 decides M1261 (MENDELEEV2's K38). T2 (label "R866-T2") decides M1266 (owner
book) and describes M1267 (premium capture). T3 (label "R866-T3") describes M1268 (events). Forecasts F490 (T1) and
F491 (T2) are written before the run; F492 and F493 resolve them. Gate 0 on seen data only: every funding and bar row
is before 2026-10-01 (pyarrow filters at read time). Hyperliquid (reserved from 2026-10-01, R569) and Lighter (from
2026-10-23, R294) are read on seen rows only. R447 (`llpstake_v1`) and R486 (`litbuyback_v1`) are cited, not touched.

## Question
Over 2025-01-01..2026-09-30, is a venue token's daily funding on its home venue above (a) the same token's funding on
the reference venues and (b) the median funding of the home venue's other top-20 coins, pooled over the instances with
a token- and week-clustered t >= 2? And does a short home-perp book hedged with spot beat the after-tax Livret A
hurdle H = 0.679 bp/day of capital after costs, the venue hazard and a wrong-way allowance?

## Why
- STAKEALTS R872 T2 (`experiments/x_stakealts_v1/FINDINGS.md`): HYPE staked and hedged on Hyperliquid makes 1.77
  bp/day of capital at 2x (2026 0.80); 87.5% of the gross is funding paid by HYPE longs.
- H-HOME: home-venue users hold the venue's token long with leverage (loyalty, points and buyback narratives, the most
  leverage offered there). They pay the premium; the friction is that the short sits on the token's own venue.

## Instances (fixed; coverage checked in the panel before this freeze, counts only)
| Token | Home venue (panel) | Reference venues | Token window (first day with home and >= 1 reference) |
|---|---|---|---|
| HYPE | hyperliquid (`HYPE`) | binance `HYPEUSDT` (from 2025-05-30), okx `HYPE-USDT-SWAP` | 2025-02-21..2026-09-30, 587 days |
| LIT | lighter (`LIT`) | binance `LITUSDT` (Lighter's LIT, relisted 2025-12-23), okx `LIT-USDT-SWAP` | 2026-01-03..2026-09-30, 271 days |
| DYDX | dydx (`DYDX-USD`, v4 indexer) | binance `DYDXUSDT`, okx `DYDX-USDT-SWAP` | 2025-01-01..2026-09-30, 638 days |
| BNB | binance (`BNBUSDT`) | okx `BNB-USDT-SWAP` | 2025-01-01..2026-09-30, 638 days |

Excluded, with the reason: ASTER (the panel holds no Aster venue); OKB (OKX perp, but the guard leaves it unmapped
`X:OKB` and no Binance OKB perp exists); BGB (Bitget, `X:BGB`, no reference perp); GT, MX, KCS, LEO (no own-venue perp
in the panel); FTT (no FTX venue). Bybit is not in the panel (HTTP 403 at build). Binance `LITUSDT` rows before the
2025-06-19..2025-12-23 gap are Litentry; LIT's window starts 2026-01-03, so none of them enter.

## Data
- Funding: `data/allvenue_funding/panel_funding_hourly.parquet` (sha256 3bfa6577b73de710b4b016108d2d13f0600d3b025dc97385eab4d1c4e541bfb3),
  venues hyperliquid, lighter, dydx, binance, okx; filters `hour >= 2024-11-22` and `hour < 2026-10-01` in pyarrow;
  symbols containing ":" (Hyperliquid builder dexes) dropped; one symbol per (venue, asset), the one with the most days.
  Daily funding f = mean(rate_per_hour) x 24 x 1e4 bp/day on days with >= 20 hourly rows (UTC days), else missing.
- Bars: `data/allvenue_funding/panel_bars_daily.parquet` (sha256 4c0c76f61c78d6b91bc8f0927af4441f7016ce723e728b87eec85083526c9540),
  `day < 2026-10-01` in pyarrow. Guard: `data/allvenue_funding/panel_identity_guard.csv` (sha256 3319cb2d307cadf2bec761d66a62e0fd5361108d83cf8475811d119db5f1c37c).
- Static facts (`static/static_facts.json`): Lighter `orderBookDetails` and dYdX `perpetualMarkets` read live
  2026-12-23 14:20Z with sha256; HL fees/meta from STAKEALTS' static file; T3 event sources with sha256.

## T1, the home premium (decisive for M1261)
For token i on day d (bp/day of notional): f_home = home-venue funding; f_ref = mean of the available reference
venues' funding (Binance and OKX, the home venue excluded; >= 1 required).
- **y_a = f_home - f_ref.**
- **y_b = f_home - median(f of the home venue's top-20 other coins)**, the top 20 ranked by trailing 30-day mean USD
  perp volume (volume x close, days d-30..d-1, >= 10 days) among coins with funding that day; eligible coins: asset
  ends in USDT, not `X:`, guard verdict `pass` or `ref` for that (venue, symbol), not in the tradfi list in the script
  (XAU, XAG, XPT, XPD, PAXG, XAUT, SPX, QQQ, SPY, stocks); >= 10 coins required.
- **y_did = y_a - median over the same top-20 coins of (their home funding - their reference funding)**, >= 5 coins.
  Descriptive: it removes venue-wide formula offsets (interest floors) that y_a carries.
- **Statistic:** pooled token-day mean with a two-way cluster-robust SE (token; Monday-based calendar week),
  V = V_token + V_week - V_token x week, each with G/(G-1); if V <= 0 the larger one-way variance is used.
  `lab/hometoken.py` `twoway_cluster_t`.
- **Rule:** PASS if mean(y_a) > 0 and t_a >= 2 and mean(y_b) > 0 and t_b >= 2. FAIL if both means are <= 0, or either
  t <= -2. Otherwise NULL.
- Descriptive cells: y_did pooled; 2026-only pooled rows for y_a, y_b, y_did; per-token means with Newey-West t (lag 14).

### Power (`power.json`, computed before this freeze: counts and SEs only, no mean or t written)
| Series | n token-days | SE (two-way) | SE token-only | SE week-only | MDE80 (t >= 2) |
|---|---|---|---|---|---|
| y_a | 2,134 | 0.780 | 0.777 | 0.407 | **2.22 bp/day** |
| y_b | 2,134 | 1.173 | 1.184 | 0.372 | **3.33 bp/day** |
| y_did | 2,134 | 0.971 | 0.974 | 0.395 | 2.76 |
| y_a / y_b 2026 | 1,090 | 1.633 / 1.961 | | | 4.64 / 5.57 |

- The token clusters (G = 4) set the SE: the test is about the class of home tokens, so between-token spread counts.
  K38's counts-only figure (sigma 8, n 1500, deff 10, crit 1.96) is 1.83.
- Reading: T1 detects a pooled premium of 2.2 bp/day on (a) and 3.3 on (b) with 80% power. K38 expected +2 bp/day,
  so a NULL rules out only premia of about 2-3 bp/day or more. The owner book (T2) receives the home funding level,
  not the premium: it needs about 3.4 bp/day of notional at L 1 (H + hazard + wrong-way = 1.72 bp/day of capital at
  n 0.5). T2's MDE80 at L 1 is 0.88 bp/day of capital (SE 0.31).

## T2, money (label R866-T2; decides M1266, describes M1267)
- **Owner book (decides):** short the home perp, hedged by spot: HYPE with Hyperliquid spot (no HL spot bars held: the
  spot leg moves with the perp, basis 0, as STAKEALTS' S-B); LIT and DYDX with OKX spot (OKX EEA spot is open to the
  owner), from the day after OKX spot's first bar (LIT 2026-01-16). BNB is not in the owner book: Binance is not open
  to French residents. Equal weight over the instances active that day.
- **Price rule (set in the power step, before any mean):** every leg is marked on the token's OKX perp daily bars
  (open/high/close), so the basis term is 0 for every instance; band resets and the short's liquidation use the OKX
  high and close. Reason, from the dispersion diagnostic only (SDs and the five largest basis days, no mean of
  funding or net looked at): dYdX's DYDX trade candles carry stale prints (open 0.120 vs OKX 0.337 on 2025-10-11;
  basis SD 540 bp/day), which would put fake 1e4 bp days into the book. Cross-venue basis risk is therefore not
  measured here; it is a stated limit.
- **Replay:** STAKEALTS' frozen `simulate` (`scripts/run_x_stakealts.py`, imported unchanged) with staking 0: one
  spell per instance (entry and exit costs), band reset at 40% of the distance to the short's liquidation, liquidation
  on the daily high. Notional share n = 1/(1 + 1/L) (spot N, margin N/L). Leverage L 1 decides (power: MDE80 0.88 at
  L 1 vs 6.78 at L 2); L 2 is reported.
- **Costs at 1x, bp of notional per leg-side (x1, x2, x3; 2x decides):** Hyperliquid perp 7.6 (R510 measured), HL spot
  4.0 (maker), Lighter perp 3.0 (fee 0 for Standard accounts; spread allowance, assumption), dYdX perp 7.6
  (assumption), OKX spot 10.0, OKX perp 5.0, Binance perp 5.0 (base-tier taker fees, assumptions, not fetched).
  Maintenance: HL HYPE 1/(2 x 10) = 0.05, Lighter LIT 0.12, dYdX DYDX 0.10 (live specs, applied to the whole sample),
  Binance BNB 0.005 (assumption). Cross-venue rows pay REBALANCE transfer costs (`research/allocator/transfer_costs.json`,
  10,000 EUR, `sa.transfer_bp`); the HYPE row pays none.
- **Hazards, bp/day of capital:** C3 venue hazard (rate 5.33%/yr, severity 0.4875) on all the capital = 0.712; plus the
  wrong-way allowance rate x severity x crash x n with crash 0.934 (FTT, Binance perp close 24.075 on 2022-11-05 to
  1.59 on 2022-11-14, `power.json`), 0.334 at L 1.
- **Rule (owner book, L 1, 2x):** PASS (gate 0) if the Newey-West t (lag 14) of net - H >= 1.96, the 3x net > H and the
  2026-01..09 net > H. FAIL if t <= -1.96. Otherwise NULL.
- **Descriptive cells:** owner book at L 1 and 2 x 1x/2x/3x with 2026 means; per-instance owner rows (L 1, 2 at 2x);
  premium capture (M1267): short home perp, long the OKX perp (pays OKX funding), n = L/2 (both margins N/L), same
  costs, hazards on all capital, for all four tokens at L 1 and 2 (2x). Not owner-accessible (OKX global swaps and
  Binance are closed to French residents; OKX EEA X-Perps start 2026-05..08); the long leg's crash liquidation is not
  modelled.

## T3, events (label R866-T3; descriptive, M1268)
Dated announcements, static with sha256 (`static/static_facts.json`):
- DYDX buyback: dYdX governance proposals 225 (2025-03-11), 231 (2025-03-24), 304 (2025-11-07), 313 (2025-11-13),
  voting end dates, PASSED (`data/wind_down_20261223/raw/gov_proposals.json`, sha256 b18936829c6672f51be92d0cc1a67e7cf39de62dccaf6377df0e02f8e60daa42).
- DYDX points (Surge rewards): proposals 331 (2025-12-24), 352 (2026-03-06), 376 (2026-04-06), 383 (2026-05-07),
  385 (2026-06-05), 390 (2026-07-10).
- LIT points-to-token: TGE 2025-12-30 (changelog C41, source sha256 f5d8db74...); window 0..+14 days.
- Window +-7 days around each date. Cell: mean of y_a and y_b inside the windows minus outside, per token and kind,
  t from week-clustered SEs of the two means. HYPE and BNB have no dated in-window event with a hashed source.

## Trials
Every cell written to `results/summary.json` counts (`trials` there). Read against `registry.program_trials()`.

## Inputs (sha256 at freeze)
- scripts/run_x_hometoken.py 52dbbd0dd61174c83e0ea30e35e668454d831b1dc9e399d7d70664eee84d897c
- lab/hometoken.py 656d158f562d32f62ce651455bc37478d184dc780fb078dcda680253ab5f94a2
- tests/test_x_hometoken.py 5932610c11ca066a5e8bd74c555b47bc2ab8d2417d0c15cbabb1cf896fa1a165
- scripts/run_x_stakealts.py ffcd3c8622bb37a6d8aa43c35b88786191561b47149b958ac2ddd3bdef00231c
- lab/yieldtri.py 62d0c36d3c092a605b911573ce85545c41d2a6f659febac32f95d301a617493a
- lab/stats.py bc323ae56d57077dcace41ea9e0af02dfc03c0d954cf7eb736979350a537ca34
- experiments/x_hometoken_v1/power.json 995738660c3dd67002d1d96d0385b41dce7cc0c90acedce8a8f468f59d4633b6
- experiments/x_hometoken_v1/static/static_facts.json b0e6e3df1ac0d3272f28899699d93199e0765dcf65e42152485d40d90f6a21d9
- research/allocator/transfer_costs.json 732190bc65f12530c91bcb3ca72de8bf62cc4b3433bce850012f6f372a0f7cfe
- docs/provenance/allvenue_funding.json 8d9c23fc1c9485f7627dce7f62511581fb597b6c337a673c3910599a1fb773eb

## Run
`OMP_NUM_THREADS=1 python scripts/run_x_hometoken.py run` verifies this file's sha256 first and refuses a second read
(`results/.read_started`). Post hoc work, if any, goes to a separate script and decides nothing.

## Limits stated before the run
- Four instances, one of them (LIT) with nine months; G = 4 token clusters.
- No Aster, no Bybit. Owner access from France to Hyperliquid spot, Lighter and dYdX is not verified.
- Funding formulas differ by venue (interest floors); y_b and y_did control for that, y_a does not.
- Today's contract specs are applied to the whole sample; OKX and Binance fees are assumptions.
