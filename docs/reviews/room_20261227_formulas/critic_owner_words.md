# Critic: owner_words_technical_20261227.md

Read 2026-12-27. Checks named in the brief. Kraken OHLC `XBTUSD` interval 1440, closes 2026-01-01 through 2026-12-27.

## Numbers that match

- `registry/methods.csv`: 734 rows. TESTED 372, BLOCKED 121, PARTIAL 96, UNTESTED 74, QUEUED 29, REGISTERED 28. Page line 21.
- `docs/provenance/`: 164 JSON files. Absent folders in this checkout: 156 records. Page line 15.
- `adaptive_policy.md` line 18: `c(L)` and `L` as quoted. Lines 60 and 76: +24.7, −71.9, gap +1.5 (t 0.6). Line 63: 4.0 of 15.1. Line 53: 862 contracts.
- `carry.md` lines 168-172: Hyperliquid hourly rate, slope 0.47, t 4.9, R² 0.38.
- `open_questions.md` line 92: R² 0.367 with, 0.379 without.
- `volatility_sale.md` line 46: hedge-rhythm formula. Line 64: `T* = 7 × (2F ÷ (G − h))²` days.
- `decision_rules.md` line 26: gain = κ × gap − c.
- `scripts/base_rates.py`: carry 18/41 = 44%; charts 2/23 = 9%; all 35/187 = 19%.
- BTC: 361 closes, 360 log returns. Sample σ (n−1) = 263.75 bp, written 263. Population σ = 263.39 bp. 1/√360 = 0.053. ρ bars 10/263.75 = 0.0379, 20/263.75 = 0.0758, 40/263.75 = 0.1517, still 0.038 / 0.076 / 0.152.

## Faults

1. **Methods split omits 14 `N/A`.** 372+121+96+74+29+28 = 720, not 734. The six counts do not exhaust the register.
2. **σ 263 bp** is the rounded sample value 263.75, or the population value. A reader who recomputes with n−1 gets 264 bp. The ρ bars do not move.
3. **Nets of a strategy, historical, not a live book:** DYN1 +24.7 pb gross, **−71.9 pb** after 5 bp a side, gap +1.5 pb, static 4.0 of 15.1 pb. Page lines 32-33 and 55. They match the dossier. They are still nets of DYN1.
4. **No stake in euros.** Line 115: “Rien à mettre. Argent réel : cash.”
5. **Citations:** every named line says what the page claims. Line 63 of the adaptive dossier writes “4.0 of 15.1” without “bp”; the table header is bp a day. Carry line 170 is the older-rule caveat, not the formula (formula is 168-169).
6. **Units missing on this page:** `E[gain | I] > c` (gain, c); `u_t` and `g_t` in formula B; `gain_{t+1}`, `ḡ_t`, `x_t` in formula C; κ × écart − coût; `T*` leaves G, F, h without units (source: bp of the coin); Hyperliquid `P` and `c` not copied. Formula A names pb of the two-leg capital. `c(L)` and `L` name their terms.

## What changes the owner’s reading

The omitted 14 `N/A` rows: the register is not fully described by the six counts. Missing units on B and C, the next formulas named for a freeze. The BTC bars, DYN1 quotes, CAP1 R², provenance 164/156, and family pass shares hold.
