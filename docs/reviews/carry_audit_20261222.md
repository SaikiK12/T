# Carry money audit: the engines against a clean room, and whether R510's 3.97 bp a day is real (2026-12-22)

Unit CARRYAUDIT of the Kiro edge campaign. Code: `scripts/carry_cleanroom.py` (tests `tests/test_carry_cleanroom.py`),
`scripts/carry_audit.py`. Outputs: `docs/reviews/carry_audit_20261222/`. No round registered, no lane read, no data added.

## Résumé pour le propriétaire

- **Les 3,97 bp par jour de R510 sont justes pour l'arithmétique, un peu optimistes pour un vrai compte.** Le moteur
  de R509/R510 (`lab/xfund.py`) paie exactement ce que Kraken et Hyperliquid paieraient à un livre remis à notionnel
  égal chaque jour : mon calcul indépendant donne le même chiffre à 2e-16 près, jour par jour et jambe par jambe.
- **L'intervalle de financement (1, 2, 4 ou 8 h) est bien traité :** chaque taux est ce qui est payé à ce règlement,
  et le moteur les additionne tous. Ce n'est pas un bug.
- **« Le funding est payé sur le notionnel courant » : c'est vrai, et c'est ce que font les venues** pour une position
  de quantité fixe. Cela concerne les moteurs v2/v3 (R565, R568, R569, R600, R601...), pas R510. Le problème est le
  rendement en % du capital : quand le prix est multiplié par 5, la position vaut 5 fois la mise. Sur SEI, le short
  Hyperliquid à 1x aurait été liquidé au bout de 20 jours. Les rendements v2/v3 sont gonflés en marché haussier
  (+1,78 bp/jour en 2024 sur Binance+HL) et réduits en baisse (−0,47 en 2026 sur Kraken+HL).
- **Ce que le moteur de R510 oublie :** un vrai compte garde des quantités fixes. Sur janvier-septembre 2026, il
  aurait touché 0,45 bp/jour de funding en moins. Remettre le notionnel à égalité chaque jour coûterait plutôt
  0,63 bp/jour aux coûts mesurés. Les décisions à 01:18 UTC (et non 00:00) coûtent 0,07.
- **Corrigé de ces effets, R510 vaudrait environ 3,3 à 3,6 bp/jour**, au-dessus du cash (1,21) et du seuil (1,52).
  L'erreur-type d'une lecture de 30 jours (environ 2,6 bp/jour) est bien plus grande que ces corrections.

## 1. What each engine books (code reading)

| | `lab/xfund.py` (R275 twin; R508, R509, read by R510 and R527) | `lab/xfund_v2.py` / `lab/xfund_v3.py` (the lanes listed in §5) |
|---|---|---|
| Settlements a leg collects | Day d is 00:00 UTC. A stamp s, floored to the hour (`xfund.py:54`), belongs to day ceil((s − t0)/day). A pair decided at day D collects the stamps in (D, D′] (`Book.interval`, `xfund.py:230-231`). It misses the stamp at its entry instant and collects the one at its exit instant. | Same windows (`v1.daily_funding`) |
| Notional basis | One unit per leg, re-based every day: funding = Σ rates (`xfund.py:231`) | Fixed base quantity q = 1/entry price; funding = q × val[d] × Σ rates of (d, d+1] (`xfund_v2.py:173`, `xfund_v3.py:135`), so it is paid on the day-start notional |
| Interval | Not read and not needed: `rate` is the fraction paid at that settlement, and all settlements are summed | Same |
| Price P&L | Daily returns of the closes, long minus short (`xfund.py:230`) | q × Δ valuation (mark, else last trade); loss-only on an untraded day (`xfund_v2.py:166-170`) |
| Fees, rounding | `net = (gross − cost × legs)/(2 × slots)` (`xfund.py:266-267`); 2 leg-sides per entry and per exit; R509 journals at 10 decimals | Same |
| Dead legs | Exit when a leg's last traded day is past (`last_fresh`); R509 adds a 3-day stale exit (`carrylane.py:695`) | v2: the same, plus `blowout`; v3: stale exit after 3 days and an identity recheck after a gap |

- **R509/R510/R527.** `scripts/forward_xfund_eea.py:29` pins `lab/xfund.py`; `lab/carrylane.py` books `funding / 2K`
  plus the live-fill gap (`carrylane.py:398`); R510's `series` subtracts `measured_cost/(2K)`
  (`read_xfund_eea_fast.py:48-49`); R527 takes R510's series (`read_combined_gap3_fast.py:28`). All share v1's accounting.
- **`lab/funding_values.py`** types live MEXC/Lighter quotes as evidence. It is not on the path of any carry number.

## 2. The clean room (`scripts/carry_cleanroom.py`, imports no engine)

- **Stamp venues** (Hyperliquid, Binance, Gate, OKX, ...): a leg is paid a settlement stamped s iff `entry < s <= exit`.
- **Kraken PF_:** the payout is contracts × absolute × time held, and absolute = relative × index (`lab/funding_math.py`
  `kraken_payout`). I read the rate stamped s as accruing over [s, s + 1 h), pro rata to the time held.
- **Cash:** −side × qty × price(s) × rate. Prices come from daily bars, linear from the open to the close inside the day.
- **Quantity rules:** `fixed_qty` (q = notional / entry price: a venue position) or `fixed_notional` (re-based at every
  00:00: v1's book).
- **Dead contracts:** cash and price stop at `dead_ms`. `dead_after_gap` gives the first settlement gap of ≥ 72 h.
- **Tests (6, all pass), each computed by hand:**
  - an 8 h → 1 h interval change (3 × 1e-4 = 24 × 1.25e-5 = 3e-4 a day);
  - a price that doubles (fixed quantity 8.45e-4, re-based 6.05e-4, raw rate sum 4.8e-4);
  - entry and exit on a stamp, Hyperliquid's +56 ms stamps, Kraken's partial hour (1 + 1 + 0.5 h);
  - a dead contract whose ticker is reused at 50x (6e-4 and 0 price; booking the reprint would give −49);
  - engine parity: v1 equals `fixed_notional` over an interval change; v2 equals `fixed_qty` at day-start prices
    (3.168e-3 against a raw sum of 1.32e-3 when the price rises 5x).

## 3. Engine against clean room, pre-forward only

Both books run R275's rule as R509's book A does: L14, th 5%, K20, corr 30/0.9/20, 3-day stale exit. The data is
`data/allvenue_funding`, and every file is read with `t < 2026-10-01`. Units: bp a day of total two-leg capital (÷ 2K).

| Series | Kraken + HL, 2026-01-08..09-30 (266 d, 106 coins, 184 trades) | Binance + HL, 2023-07-01..2026-09-30 (1,188 d, 216 coins, 581 trades) |
|---|---|---|
| Engine `lab.xfund`, funding | **7.234** | **2.527** |
| Clean, re-based, engine timing and day-start prices | 7.234 (max \|Δ\| 1.2e-16 per leg-day, 11,336 leg-days) | 2.527 (1.1e-16, 48,628 leg-days) |
| Clean, re-based, Kraken accrual [s, s+1 h) | 7.300 (+0.066, NW t 4.1) | 2.527 (no Kraken leg) |
| Clean, re-based, settlement-time prices | 7.259 (+0.025, t 0.9) | 2.474 (−0.052, t −0.8)¹ |
| Clean, re-based, decisions at 01:18 UTC | 7.167 (**−0.067**, t −3.6) | 2.472 (−0.054, t −0.8) |
| Clean, **fixed quantity** | 6.788 (**−0.446**, t −2.5) | 2.980 (**+0.453**, t 3.1) |
| Engine `lab.xfund_v2` = `v3` (fixed quantity) | 6.759 (−0.475 vs v1, t −2.7) | 3.044 (+0.517, t 4.2) |
| Price legs (engine) | −0.486 | +0.100 |
| Daily re-basing turnover × measured cost² | 0.633 | 0.764 |
| Costs at measured levels² 1x / 2x / 3x | 1.145 / 2.289 / 3.434 | 0.816 / 1.632 / 2.448 |

¹ One pair-day (HYPER, 2025-07-11, a huge intraday move) accounts for −0.064 of it. Without that day the gap is +0.01.
² 17.5 bp per leg-side: R510's measured Kraken 23 bp and Hyperliquid 12 bp, fees included.

The fixed-quantity effect follows the market. On Binance + HL, v2 minus v1 is +0.21 bp a day in 2023, **+1.78** in 2024,
−0.13 in 2025 and −0.10 in 2026; in 2024-03, 12.23 against 5.92. On Kraken + HL it is negative in 7 of 9 months, from
−1.72 (January) to +0.71 (September). The largest coins are NEIRO (−0.135) and CFX (−0.126 bp a day). Legs found dead by
a 72 h gap: 0 and 3. Closed trades' price legs, in units of one leg's notional: on Kraken + HL, the engine −0.469 and
fixed quantity −0.397; on Binance + HL, +0.475 and +2.060 (not investigated).

**Units of `rate`** (`intervals.csv`, ≤ 400 files a venue, rows before 2026-10-01). Interest venues print the floor scaled
to the interval, 1e-4 × N/8, on Binance 8/4/2 h 53/66/58% of rows, Gate 8/4 h 75/77%, OKX 4 h 62%, MEXC 4 h 61%,
Hyperliquid 1 h 48% (1.25e-5); the unscaled 1e-4 is on ≤ 0.09% of non-8 h rows. Kraken has no floor (median −7e-7/h).

## 4. The SEI case (R565's fixed book, Gate long, Hyperliquid short, days 1037-1200 = 2023-11-04..2024-04-15)

| | Funding, units of entry notional |
|---|---|
| `lab.xfund_v2` (the critic: 1.470) | **1.4700** |
| Clean, fixed quantity, day-start prices (Gate long −0.441, Hyperliquid short +1.911) | 1.4700 (equal to 1e-15) |
| Clean, fixed quantity, settlement-time prices | 1.4876 |
| Raw rate sum: Hyperliquid − Gate (the critic: 0.383 − 0.078 = 0.305) | 0.3790 − 0.0765 = **0.3025** |
| Clean, re-based notional (Gate −0.077, Hyperliquid +0.384) | 0.3070 |

- Hyperliquid's close went from 0.11126 to 0.54408 (Gate 0.11111 to 0.54455): the short's notional averaged 5.26x its
  entry. With a 3% maintenance margin (assumed) and no transfer between venues, it is liquidated on 2023-11-24 at 1x
  (11-23 at 1.5x, 11-13 at 3x), 20 days into a 163-day hold. The raw sums differ from the critic's by 0.003 (his
  `data/hyperliquid` and `gate_hist` files are not on this host; I used the pool's); the engine figure is identical.

## 5. Verdicts

**1. "Funding interval is ignored by the engine": CORRECT BY DESIGN.**
- Each row's `rate` is the fraction of notional paid at that settlement: the pool defines it so
  (`scripts/fetch_allvenue_funding.py:4-5`) and the floor shares above confirm it. `daily_funding` sums every
  settlement of the interval (24 rates a day for a 1 h contract), matching the venue rule to 1.1e-16 per leg-day.
- A file whose `rate` held a per-8 h normalised rate would break this; none does in the pool. The critic's
  `data/fresh_funding` files are not on this host and were not checked.

**2. "Funding is credited on current notional" (v2/v3): CORRECT BY DESIGN as cash; the % of capital is not consistent.**
- Venues pay a fixed quantity on the notional at settlement: Hyperliquid size × oracle × rate, Kraken contracts ×
  relative rate × index, Binance/Gate/MEXC position value at mark or fair price (`lab/funding_math.py` lines 8-38 and
  the venue pages cited there). v2 equals that cash exactly at day-start prices; settlement-time prices add 1.2% on SEI.
- **The yield is the problem.** `net` divides by 2 × slots units of entry notional, while the fixed-quantity book's
  notional, and the margin it needs, move with the price. Its yields assume free instant transfers between venues and a
  leverage that drifts with the price; they are not "% a year at the stated leverage". The bias is positive when the
  held coins rise (2024: +1.78 bp a day) and negative when they fall (Kraken + HL 2026: −0.47).
- **Lanes whose frozen inputs include `lab/xfund_v2.py`:** R437-R439, R487, R516-R519, R525, R526, R531, R533, R535,
  R547, R565, R568, R569, R600, R601. How much each relies on its fixed-quantity funding was not checked.

**3. What `lab.xfund` leaves out (R509/R510/R527): UNCLEAR (a cost the engine does not book, not a cash error).**
- Its cash is right for a book re-based every day, and its % of capital is consistent at 1x, but nothing charges the
  re-basing trades. A stake that holds fixed quantities gets the fixed-quantity cash instead (−0.45 bp a day in 2026,
  +0.45 on Binance + HL 2023-26); one that re-bases every day pays about 0.63 (Kraken + HL, measured costs).
- The Kraken accrual window [s, s + 1 h) is my reading of the spec; the other reading makes the engine exact (±0.07).

No case qualifies as a BUG under this unit's definition (the engine's cash differs from what the venue pays for the
position the engine holds). So no `lab/xfund_v4.py` is shipped, and no line is added to `label_caveats.md`.

## 6. Impact on R510-type numbers (Kraken + HL, R275's rule, pre-forward)

| bp a day, 266 days of 2026 | 1x costs | 2x | 3x |
|---|---|---|---|
| Net as the engine books it (funding 7.23 + price −0.49 − measured costs) | 5.60 | 4.46 | 3.31 |
| Fixed-quantity stake (−0.45 funding, +0.07 price, −0.07 timing) | 5.16 | 4.01 | 2.87 |
| Stake re-based daily (re-basing at the same cost multiple, −0.07 timing) | 4.90 | 3.13 | 1.35 |

- Cash is 1.21 bp a day (DGS3MO, R510 FINDINGS); the stake's bar is 1.52. The fixed-quantity price term comes from
  closed trades only (164 of 184).
- **R510 forward (3.97 net, 4.72 funding).** Scaled by the pre-forward ratios, a fixed-quantity stake gives about 3.6
  (4.72 × 6.79/7.23 = 4.43, then −0.07 timing); a daily re-based stake about 3.3 (−0.63 − 0.07). The sign of the
  fixed-quantity term in Nov-Dec 2026 depends on the held coins' price path, and those days were not opened. Both
  corrections are well within one standard error of a 30-day read (about 2.6 bp a day). R509's 90/180-day looks and
  R527's Kraken + HL lane carry the same accounting and corrections; their readers add no v2-style notional term.

## 7. Not checked

- R565's whole fixed book (the critic's 13.65 against 9.84 on HL/Binance pairs): only SEI was reproduced.
- Exact R508/R509 replays: R509's listed-venue filter, ready wait and live fills are not replayed, and 5 of its 111
  coins have no Kraken file in the pool (PIXEL, PEOPLE, ACE, PNUT, USUAL).
- Intraday prices (daily bars interpolated; oracle and index approximated by closes); R527's R520 (Deribit) and R524
  (Bitfinex) legs; the forward roots' Gate `funding_applies` files. No row at or after 2026-10-01 was loaded.

## 8. Reproduce
```
.venv/bin/python -m unittest tests.test_carry_cleanroom
.venv/bin/python scripts/carry_audit.py all     # sei, book (Kraken + HL), book_binance_hl, intervals; about 90 s
```
