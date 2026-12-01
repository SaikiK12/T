# Specifier report: offer board (R335 / R536), 2026-12-01 ~17:27 UTC

## WHAT THE FINDINGS ASK
- R335 must: alert hourly when a lock beats the 3-month T-bill by 3%/yr at 1x costs, from public quotes on Binance, OKX, Deribit and Bybit (`experiments/locked_carry_v1/FINDINGS.md:130-132`, "Proposed, not started (the owner decides)"). Next steps: a paper lock ticket, then a real lock "placed by the owner" (lines 133-134).
- R335 must not: place orders. It also says the offer "does not guarantee that the offer will be rich when you look" (`FINDINGS.md:128`).
- R536 must: add BNB, XRP and SOL to that board, "an hourly alert when a lock beats the T-bill by 3%/yr at 1x. It authorizes no order" (`experiments/locked_carry_alts_v1/FINDINGS.md:123-124`). A forward paper design "needs its own PREREG" (same lines). Building the board "needs no order and no money" (`:129`).
- Engine (`scripts/run_locked_carry.py`): COST 0.0025 (`:36`), TAU 14-200 d (`:35`), TBILL_LAG 2 d (`:39`), best lock `e = (g - cost)*365/tau - r` (`:95`).

## WHAT EXISTS
- **Already built, the closest match:** `scripts/forward_lockcarry2.py` (R406), hourly, paper-only on Deribit. Its docstring says it prices a $10k lock on every BTC and ETH dated future each run and appends `journal/offers.csv` (lines 1-6). The rule is `scripts/lockcarry_rule.py`: H0 (excess >= 0) and H3 (excess >= 3%/yr), 7+ days to delivery, USDC spot book, DTB3 lag 2 d (`experiments/lockcarry_fwd2/PREREG.md:36-50`). It runs from the local task graph, not GitHub: `grep` found no workflow that calls it. I did not open its journal (room rule).
- `scripts/record_funding_board.py:2`: "Binance and Bybit refuse this container." This is the lab's own record of the geo-block.
- `scripts/fetch_coinm.py` (lines 1-3): Binance COIN-M history from data.binance.vision, batch, not live.
- `scripts/run_qbasis.py` (R301): historical COIN-M basis signal, not a live board.
- `.github/workflows/`: no workflow greps for basis, quarter, coinm or dapi. Precedent for a venue recorder exists: `claude-okx-recorder.yml` (name only; not read).
- Not found: any live recorder of quarterly basis on OKX or Bybit.

## ENDPOINTS (tested, one curl each, 20 s)
| Endpoint | Result |
|---|---|
| Binance dapi `exchangeInfo` | HTTP 451, "restricted location" |
| Binance dapi `ticker/bookTicker` | HTTP 451 |
| Binance spot `ticker/bookTicker` | HTTP 451 |
| Deribit `get_book_summary_by_currency` BTC, futures | 200; bid/ask present; quarterlies 25DEC26, 26MAR27, 25JUN27, 24SEP27 (plus weeklies 18DEC26 etc., excluded) |
| Deribit same, ETH | 200 (bid/ask, same expiries) |
| Deribit `ticker` BTC-25DEC26 | 200; index 60625.97; expiry in name |
| Deribit `get_index_price` btc_usd | 200; 60625.97 (index, not a bid/ask) |
| Deribit `ticker` BTC_USDC (spot) | 200; bid 60550.04, ask 60550.05 |
| OKX `instruments` FUTURES | 200; inverse BTC-USD-YYMMDD and ETH-USD-YYMMDD carry `expTime` (ms); linear `_UM` excluded |
| OKX `tickers` FUTURES, uly BTC-USD | 200; bidPx, askPx, ts |
| OKX `tickers` SPOT | 200; BTC-USDT bid 60678.0 / ask 60678.1 (no BTC-USD spot row) |
| Bybit `tickers` inverse | HTTP 403, CloudFront geo-block |
| FRED DTB3 csv | 200; 2026-11-26 blank, 2026-11-27 = 4.17 |
| `data/macro/ust_3m.parquet` | not read (pyarrow missing here) |

Quarterlies listed today (within 14-200 d only BTC and ETH 25DEC26 and 26MAR27 are eligible):
- Deribit: BTC and ETH 25DEC26, 26MAR27, 25JUN27, 24SEP27.
- OKX: BTC and ETH 261225, 270326, 270625, 270924, 271231.

## TODAY'S OFFERS (1x, gross from future bid vs spot ask; T-bill DTB3 4.17%, dated 2026-11-27, usable from 2026-11-29)

| Coin | Venue, contract | tau (d) | fut bid | spot ask (venue) | g | n = g-0.25% | y = n*365/tau | excess vs 4.17 | alert (>=3) |
|---|---|---|---|---|---|---|---|---|---|
| BTC | OKX 261225 | 23.6 | 60766.2 | 60678.1 (OKX USDT) | 0.145% | -0.105% | -1.62% | -5.79 | no |
| BTC | OKX 270326 | 114.6 | 61497.4 | 60678.1 (OKX USDT) | 1.350% | 1.100% | 3.50% | -0.67 | no |
| BTC | Deribit 25DEC26 | 23.6 | 60752.5 | 60550.05 (Deribit USDC) | 0.334% | 0.084% | 1.31% | -2.86 | no |
| BTC | Deribit 26MAR27 | 114.6 | 61475.0 | 60550.05 (Deribit USDC) | 1.528% | 1.278% | 4.07% | -0.10 | no |
| ETH | OKX 261225 | 23.6 | 1688.45 | 1687.42 (OKX USDT) | 0.061% | -0.189% | -2.92% | -7.09 | no |
| ETH | OKX 270326 | 114.6 | 1703.7 | 1687.42 (OKX USDT) | 0.965% | 0.715% | 2.28% | -1.89 | no |
| ETH | Deribit 25DEC26, 26MAR27 | - | - | - | not computed (no ETH_USDC spot tested) | | | | |

Arithmetic, row BTC Deribit 26MAR27: g = 61475.0 / 60550.05 - 1 = 0.015282; n = 0.012782; y = 0.012782 x 365 / 114.6 = 0.04071 (4.07%); excess = 4.07 - 4.17 = -0.10. The alert needs y >= 7.17%, that is F >= about 62,064 for this spot.

No row beats the T-bill by 3%/yr today. The best is BTC Deribit 26MAR27 at -0.10. The board's first output would be a record, not an alert. The quotes are taken at different seconds (OKX 17:27:18, OKX spot 17:27:32, Deribit ~17:27:20).

## SPEC: scripts/offer_board.py (not written)

**Inputs (public, no keys):** Deribit book summary (BTC, ETH, kind=future); Deribit `ticker` BTC_USDC and ETH_USDC for spot; OKX `instruments` and `tickers` (FUTURES by uly, SPOT); FRED DTB3 csv. Binance and Bybit only if the run site can reach them (no: they refused here). Filter: inverse quarterlies only, expiry in Mar/Jun/Sep/Dec, last Friday, 08:00 UTC.

**Formula (1x, COST = 0.0025):**
- tau = (expiry_ms - now_ms) / 86400000
- eligible iff 14 <= tau <= 200
- g = F_bid / S_ask - 1
- n = g - 0.0025
- y = n * 365 / tau
- r = DTB3 / 100 for the latest obs dated <= now - 2 d (else NaN)
- excess = y - r; alert iff eligible and excess >= 0.03

**Output CSV columns:** ts_utc, venue, coin, instrument, expiry_utc, tau_days, fut_bid, spot_source, spot_ask, gross_g, net_n_1x, locked_yield, tbill, tbill_date, excess, eligible, alert, quote_age_s.

**Run:** printing plus append to a small CSV, hourly, via the local task graph (like R406), which avoids the Binance/Bybit block. A GitHub Actions version writing to a data branch is possible, but its runner region is untested. Any new venue or spot leg needs its own PREREG (`FINDINGS.md alts:123-124`).

**Three unit tests:**
1. Identity: `locked_value_usd(b, f0, ft) == b*f0` for a grid of ft; and the example above returns y = 4.07% (+/-0.01).
2. Eligibility: tau = 14.0 and 200.0 are included, 13.99 and 200.01 excluded; weeklies (18DEC26) excluded; expiry is 08:00 UTC.
3. T-bill as of: a DTB3 value dated d is used only from d+2 days; a blank row (2026-11-26) is skipped; with no observation in the last 10 days, excess is NaN and alert is false.

## RISKS
1. **Duplicate work.** R406 (`scripts/forward_lockcarry2.py`) already does this hourly on Deribit with a frozen PREREG. Extend it, or write a PREREG first.
2. **Geo-blocks.** Binance (451) and Bybit (403) refuse this environment; the lab's own note says the same (`record_funding_board.py:2`). R335's venues are partly unreachable.
3. **Spot proxy.** OKX spot is USDT, Deribit's spot leg is USDC. The USDT/USDC basis is not measured here.
4. **T-bill basis.** DTB3 is a discount rate. On the standard bond-equivalent conversion it reads about 0.1 pp higher (assumed, not checked against the lab's convention). That lowers every excess by about 0.1 pp, so the -0.10 row becomes about -0.2.
5. **Fees.** The 1x cost of 0.25% is the engine's. R406's rule uses venue taker fees and an assumed 2.5 bp delivery fee, so the numbers differ.
6. **Stale quotes.** Thin quarterlies can be minutes old (`FINDINGS alts:135`); record quote_age_s.
7. **No offer today.** Silence is the expected output for now; do not read it as a bug.
8. **Venue and settlement risk** are not priced here (`FINDINGS.md:` assumptions list). No orders, accounts or credentials were used.
