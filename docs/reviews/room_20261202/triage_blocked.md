# Triage: BLOCKED methods whose data the lab now holds (2026-12-02)

Owner, 2026-12-02 ("pas assez précis… les retenir"). Twice today a method was "blocked for data" that the lab already
held: M451 (SqueezeMetrics GEX, tested as R539) and M047 (spot klines, `data/spot_1h` since 2026-10-20). To fix the
class, two room auditors went through all 119 BLOCKED rows of `registry/methods.csv` against `data/` and
`docs/provenance/` (`audit_blocked_a.md`, `audit_blocked_b.md`).

## What I checked myself
- **M047.** Its blocker is "spot klines for top-50" (`registry/methods.csv:48`); `data/spot_1h` holds 482 pairs.
  Its discovery is done (`m047_discovery/README.md`): at retail cost the trade lived in 2021.
- **M055** (15-minute taker imbalance): `data/klines_5m` (built today) holds BTC and ETH with taker volume,
  2023-01..2026-09. Its own note gives about 1.3 bp gross against a 5 bp round trip (`methods.csv:56`): cost-bound
  before any test.
- **M095, M100, M192:** `data/macro` holds `sp500`, `nasdaq`, `cot_crypto` and `stable_total` (listed 2026-12-02).
- **M056 / M187** (Binance against MEXC price gap): `data/mexc_hist/klines_1h` exists. R216 read Binance against
  MEXC prices for "transport only" (`registry/rounds.csv`, R216 row), so the gap was never tested as a signal.
- **27 provenance records point to folders absent from this checkout,** among them `klines_1m`, `bookDepth_1h`,
  `binance_options`, `tradfi_perps`, `unlocks` and `xyz_ns`. Methods built on them only look held. The lab board now
  prints this list (`scripts/lab_board.py`, section 3).

## Triage (value × P ÷ cost; P from the family's base rate)
| Method | Family (pass share) | What a test would answer | Call |
|---|---|---|---|
| M047 convergence | carry (55%) | HMRW's exact rule, 2024-26 | discovery says no supply after 2021; HMRW's two-sided clamp-adjusted version at maker cost is the open rung (carry dossier, rung g) |
| M056/M187 Binance-MEXC gap | micro/flow (0-15%) | does the gap revert next hour on MEXC? | low prior (Binance leads, K33); cheap; queue |
| M100 CFTC leveraged money | macro/pattern (low) | weekly BTC timing | low prior; cheap; queue |
| M095 equity correlation | pattern (low) | daily crypto returns | low prior; queue |
| M192 stablecoin z-score | pattern (low) | weekly market | the row says low prior (Griffin-Shams against VoxEU) |
| M055 15-minute imbalance | micro (low) | reversal at 15 minutes | cost-bound before any test (1.3 bp gross against 5 bp) |
| M284, M248, M249 (options surface, parity, IV regime) | options (0/14) | partly held (Deribit trades with IV) | rung h of the GEX dossier is the place for them |

None of these beats the December carry reads or the carry dossier's open rungs on P × value. They go into the
register with the cheapest next step from the auditors' tables. The lesson is about the class: a BLOCKED row is a
claim about data at the time it was written, and the board now shows which held data is really absent.
