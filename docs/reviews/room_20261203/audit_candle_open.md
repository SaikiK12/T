# Audit: candle open = previous close, and the fill rules that read candle high/low

Auditor: Haiku room, 2026-12-03. Scope: scripts/ and lab/ (no journal/ folder opened, no recursive grep over experiments/, no writes except this file; scratch in the session scratchpad `audit_candle/`).

## 1. Fill, touch and stop rules that read candle high/low

| # | script:line | rule (quoted) | venue / candle source | resolution | includes pre-decision trades? | registry | venue open==prev close share (held) |
|---|---|---|---|---|---|---|---|
| 1 | scripts/run_passive_kraken.py:186 | `cons, opt = bool((lo[k] < limit).any()), bool((lo[k] <= limit).any())` (sell at :188 `hi[k] > limit`) | Kraken Futures perps; data/kraken_passive/trade5m (charts API, trade) | 5 min | YES: :184 `k = (tt >= t0) & (tt + M5_MS <= end)` keeps the candle starting at t0 | R513 passive_kraken_v1 (RUNNING) | 1.0000 (167,547/167,547) |
| 2 | scripts/run_maker_latency.py:66 | `through = (lo < limit) if sgn == 1 else (hi > limit)`; :69 `sel = inside & (tt >= t0 + lat * 60_000)`; :67 `first_fill = bool(through[i0])` | Kraken; same held trade5m as row 1 | 5 min | YES at lat 0 (the t0 candle is kept, and :67 reads it alone) | R543 maker_latency_v1 (REGISTERED, dated 2026-12-03) | 1.0000 (same data) |
| 3 | scripts/forward_passive_kraken.py:160 | `filled = bool((tr.low < limit).any()) if sgn == 1 else bool((tr.high > limit).any())`, with :159 `tr = trades[(trades.volume > 0) & (trades.t >= t0) & (trades.t + M5_MS <= end)]` | Kraken; live charts API, fetched at :180 `fetch("trade", s["symbol"], "5m", ...)` (no held copy here) | 5 min | YES: the t0 candle passes :159 | R514 passive_kraken_fwd (RUNNING) | 1.0000 (held copy, row 1) |
| 4 | scripts/run_msnr.py:161 and :165 | stop `if (side == 1 and lo <= stop) or (side == -1 and hi >= stop):` ; target `if (side == 1 and hi >= target) or (side == -1 and lo <= target):` (bracket_exit :148-170; "Stop first within a bar") | Binance klines_1h (crypto, XAU/XAG/PAXG) and mexc_hist/klines_1h (EUR, GBP, JPY, SILVER, XAU); mexc_tradfi absent from data/ (:272-274 skip) | 1 h klines (hourly_grid :244); R306's title says 4 h candles, not traced | Fade entries: YES, the entry bar is scanned (:157 `range(entry_row if fade else entry_row + 1, ...)`) | R306 msnr_v1 (DONE, NULL) | Binance 0.38 pooled; XAU/XAG/PAXG 0.41-0.53; MEXC 0.9997-1.0000 |
| 5 | scripts/run_msnr.py:101 (fade touch) | `hit = h[start:stop] >= price * (1 + pen)` (lo at :103 `l[start:stop] <= price * (1 - pen)`) | as row 4 | 1 h | the touching bar can be the one starting at the prior close | R306 | as row 4 |
| 6 | lab/orb_family.py:177 | `if b.low <= ticket["stop"]:` inside path_exit (def at :157), scanning from the entry bar (ticket entry_ms = decision + 2 min, :150) | MEXC contract API (scripts/fetch_orb_pilot.py:16 `BASE = "https://contract.mexc.com/api/v1/contract/"`); held as data/orb_index_pilot/*_last.json | 1 min | YES: the entry bar's low can be a pre-entry print | R372 orb_index_v1 (REGISTERED, PENDING) | 1.0000 (3,910/3,910, 10 days) |
| 7 | scripts/run_rollcarry.py:127-128 | `breach = (usdc - u * (highs - prev["x"])) < maint * u * highs` on candle highs since the last mark (highs_between :86-94) | xyz / Hyperliquid-type candles; no held copy found by name in data/ | 1 h where covered, else 4 h | YES: candles ending in (prev mark, t] include candles opened before the mark | R478 rollcarry_v1 (DONE, PARTIAL) | not measured |
| 8 | scripts/run_xvroll.py:11 (rule text) and :152-158 | "liquidation, checked each hour before the close: the xyz short at the bar's high and the Lighter long at the bar's low" | Lighter 1 h candles fetched live (lighter_1h :96-101); xyz from the R480 recorder (not in data/) | 1 h | likely: the bar's open is the prior close | R482 xvroll_fwd (RUNNING) | not measured (no held copy) |

Excluded after reading: scripts/run_slow_trend.py:162 (close, not high/low); scripts/hftlead_rule.py:127-128 (ls_w/hb_w are bucketed series from function inputs ls and hb, not candles; not traced further); scripts/run_pivotfade.py, run_chartist.py, run_ictlevels.py and lab/features.py:232 (level signals, not fills); scripts/run_minflow.py `take()` (exit prices only, no high/low fill); lab/markbars.py and lab/panel.py (data validation). The grep for `.low`/`.high` over scripts/ and lab/ returned about 60 files; the list above is those that decide a fill, touch, stop or liquidation.

## 2. Measurement on held data

Script: scratchpad `audit_candle/measure.py`, `measure_orb.py`, `measure_secondary.py` (outputs in the same folder). Rule: over candles with volume > 0, sorted by t, the share where open[i] == close[i-1] exactly, pairs taken from consecutive non-empty candles.

Command: `/home/user/T/.venv/bin/python measure.py` (first 10 files per folder, sorted by name)

```
== kraken_passive trade5m (5m) files: PF_AAVEUSD ... PF_ASTERUSD (first 10 of 132)
  PF_AAVEUSD.parquet: non-empty candles=24943, pairs=24942, open==prev close: 24942 = 1.0000
  ...
  POOLED kraken_passive trade5m (5m): candles=167557, open==prev close 167547/167547 = 1.0000
== klines_1h (1h) files: 0GUSDT ... 1000PEPEUSDT (first 10 of 901)
  POOLED klines_1h (1h): candles=192628, open==prev close 72830/192618 = 0.3781
== mexc_hist klines_1h (1h) files: 0G_USDT ... ACE_USDT (first 10 of 566)
  POOLED mexc_hist klines_1h (1h): candles=123264, open==prev close 123254/123254 = 1.0000
```

Command: `/home/user/T/.venv/bin/python measure_orb.py` (first 10 of 20 orb_index_pilot *_last.json, 1 min, fields vol as volume)

```
POOLED orb_index_pilot last (1m, MEXC contract): candles=3920, open==prev close 3910/3910 = 1.0000
```

Command: `/home/user/T/.venv/bin/python measure_secondary.py` (MSNR secondary set)

```
mexc_hist/klines_1h/EUR_USDT.parquet: candles=13466 open==prev close 13465/13465 = 1.0000
mexc_hist/klines_1h/GBP_USDT.parquet: candles=13028 open==prev close 13026/13027 = 0.9999
mexc_hist/klines_1h/JPY_USDT.parquet: candles=13028 open==prev close 13026/13027 = 0.9999
mexc_hist/klines_1h/SILVER_USDT.parquet: candles=6964 open==prev close 6961/6963 = 0.9997
mexc_hist/klines_1h/XAU_USDT.parquet: candles=3510 open==prev close 3509/3509 = 1.0000
klines_1h/XAUUSDT.parquet: candles=7048 open==prev close 2888/7047 = 0.4098
klines_1h/XAGUSDT.parquet: candles=6398 open==prev close 3414/6397 = 0.5337
klines_1h/PAXGUSDT.parquet: candles=13262 open==prev close 6002/13261 = 0.4526
```

Reading:
- Kraken trade5m (rows 1-3): 1.000 on all 10 coins sampled. Matches the lead's 477,848/477,848 on 68 coins; I did not re-measure the 68.
- MEXC 1 h and 1 min (rows 4-6): 0.9997-1.0000. The artifact applies.
- Binance klines_1h: about 0.38 (crypto) and 0.41-0.53 (metals). The first trade of the bar is the open, so the artifact does not apply to Binance. The pre-decision issue is therefore absent from the Binance legs of row 4.
- Not measured: the xyz, Lighter and Hyperliquid-type candles (rows 7-8), which are not held under data/ by name.
- Caveat: GBP, JPY and SILVER show one or two mismatches each (e.g. 13026/13027); I did not inspect them, so the 0.9997-0.9999 values are read as "the convention holds with rare exceptions".

## 3. Ranking by how much the artifact can matter

Forward lanes still running (paper, not decided):
1. **R513 passive_kraken_v1 (RUNNING) and R514 passive_kraken_fwd (RUNNING)**, rows 1 and 3. Same rule, same venue, the t0 candle included, a 1.000 share. R513's first-candle fills are the lead's 136 of 259 with no execution through the limit after 00:00 (lead's figure, not re-derived here). R514 reads the live charts API, so the artifact acts on its fills the day it is run.
2. **R482 xvroll_fwd (RUNNING)**, row 8. A liquidation touch on the bar's high or low. The artifact acts in the conservative direction (it can trigger a liquidation early). Not measured: no held candles.

Registered, not yet decided (must be fixed before a verdict):
3. **R543 maker_latency_v1 (REGISTERED)**, row 2. Its primary cell and first-candle diagnostic read R513's data. It is the lane that measures the artifact's own share.
4. **R372 orb_index_v1 (REGISTERED, PENDING)**, row 6. Stop touched on the entry bar's low. Share 1.000 on MEXC 1 min.

Decided lanes whose verdict rests on fills or touches:
5. **R478 rollcarry_v1 (DONE, PARTIAL)**, row 7. Liquidation on candle highs since the last mark; not measured. The verdict is partial and reads liquidation, not fills.
6. **R306 msnr_v1 (DONE, NULL)**, rows 4-5. The MEXC legs (EUR, GBP, JPY, SILVER, XAU) carry the artifact; the Binance legs do not. A NULL verdict means extra touches could only have added fills, so a false fill here would hide an edge rather than create one. Lowest risk of a false pass; the question is whether an edge was missed.

Suggested next step (for the lead, not done here): rerun R513 and R543 with the first candle dropped from fills (the candle starting at t0 is the only one whose open is pre-decision), and measure xyz and Lighter candles before R482 reads again.

Path written: /home/user/T/docs/reviews/room_20261203/audit_candle_open.md
