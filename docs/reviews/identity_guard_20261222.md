# Symbol identity guard, and the dead-leg check of lab.xfund v1 (2026-12-22)

**En bref.** `lab/xfund.py` (v1, le moteur de R507/R508 et des livres forward R509/R520/R524) a le même défaut que v2 :
une paire dont une jambe ne cote plus reste ouverte tant que le fichier contient un cours plus tard, et v1 comptabilise
la réimpression d'un ticker réutilisé en entier (-25,97 puis +22,34 unités sur le cas NU synthétique). Les livres
forward ne passent pas par cette règle : `lab/carrylane.py` impose sa propre sortie (3 jours sans cotation, ou contrat
retiré de la liste de la venue). **R509/R510/R527 ne sont donc pas touchés par la règle du fichier entier**, et aucun
contrat Kraken ou Hyperliquid de leur univers n'a de drapeau d'identité (réutilisation, renommage, multiplicateur)
avant le 2026-10-01. Le correctif est un nouveau module, `lab/xfund_v1_guard.py`. Le garde d'identité
(`lab/identity_guard.py`) relève 1 195 drapeaux sur 7 258 séries, dont NU, LUNA, MATIC→POL et LIT (Litentry→Lighter).

## 1. lab.xfund (v1) is flawed the same way as v2

- `Book.exits` forces a pair out only when a leg's last traded day *in the whole history given* is past
  (`lab/xfund.py:198`). The spread exit is checked only on days both legs trade (`:200`). The interval books each
  leg's re-based close-to-close return (`:230`). v1 has no blowout exit.
- Proof, `tests/test_xfund_v1_guard.py` (NUUSDT fixture of `tests/test_xfund_v3.py`): long Binance, short Gate from
  day 7; both stop on days 40/41; Gate reprints the reused ticker at $14.672 on day 100, Binance at $12.29 on day 110.
  v1 keeps the pair open through day 112 (`last_fresh` = 129 for both legs), books -25.97 units on 99→100 and +22.34
  on 109→110. Same flaw after a one-day gap (-27.08) and on a ×1/1000 redenomination without a gap (+1.00).
- **Fix: `lab/xfund_v1_guard.py`** (new; `lab/xfund.py` is a hashed input of frozen lanes and is not edited).
  `stale_forced(u)` is a `forced_fn` for `Book.exits` (v1's rule, or 3 untraded days: carrylane.py:695's rule, tested
  equal on random patterns); `identity_break`/`breaks(u, book, d)` check the interval about to be booked (after a
  gap, the legs' close ratio against the last day both traded, 20% bar as v3; without a gap, a one-day power-of-ten
  step); `interval` holds a broken reprint flat and floors the pair at zero, keeping the unbooked move in `jump_pnl`;
  `replay` is `xfund.replay` with all of it. Without gaps or power-of-ten steps it equals v1 to 0 (parity test).
  9 tests pass.

## 2. Impact on R509, R510, R527 (code and contract lists only; no forward P&L opened)

- **The whole-file rule never decides there.** `scripts/forward_xfund_eea.py` (R509) runs `lab.carrylane.Lane.tick`,
  which rebuilds the universe each day from data to day D and passes `forced_fn` = 3-day stale or not on the venue's
  live list (`carrylane.py:692-698`) to `xfund.Book.exits`. R510 reads R509's journal; R527 reads R509, R520 and R524,
  whose runners (`forward_xfund_dhl.py`, `forward_xfund_bfx.py`) are the same Lane.
- **What v1 still books in full under carrylane:** a leg that reprints at another level after a 1-2 day gap (below
  the 3-day stale bar), and a power-of-ten contract change without a gap. `xfund_v1_guard.breaks` reports both.
- **Universes (identity flags on rows before 2026-10-01 plus listing metadata):** R509/R510 (`xfund_eea_v1/symbols.csv`,
  111 coins): no reuse, rename, multiplier, relisting or late listing; 4 volume breaks in 2023 (HL STX, kBONK, kPEPE,
  Kraken PF_PEPEUSD, all at HL's 2023 start), none near the forward window. R520 (Deribit+HL): 2 volume breaks only.
  R524 (Binance+Bitfinex), so R527: Binance `LITUSDT` is a reused ticker (Litentry to 2025-01-31, Lighter from
  2025-12-23, ×6.13 after 325 days), before R524's window; the panel has no Bitfinex `LIT` row before the cut, so
  whether Bitfinex's LIT is the same coin is **not known**. Bitfinex `KAITO` prints off-market on a thin book
  (0.556 on 2026-08-24 against 0.34 elsewhere, then 0.297), flagged as reuse; R524's entry needs 20 fresh days of
  30, which such a series rarely has.
- **Historical v1 replays are exposed:** R507/R508's runners call `xfund.replay` (`scripts/run_xfund_bfx.py:227`),
  which uses the whole-file rule. In R508's window (2025-11-17..2026-11-15) Kraken `PF_MONUSD` had untraded runs of
  8, 5 and 21 days (2026-01-03..02-10) at an unchanged cross-venue level: a pair held then stays open, books the HL
  leg unhedged while the Kraken close is frozen, and the catch-up at the reprint. Not an identity change (the sum nets
  out), but the daily path R508's NW t rests on would differ. Whether R508 held MON then was not checked.

## 3. lab/identity_guard.py: what it flags

Signals, per (venue, symbol) daily series of `data/allvenue_funding/panel_bars_daily.parquet`, traded rows only:
untraded **gaps** (≥5 days, with the step across them, the volume regime and whether the asset traded elsewhere);
**cross-venue level steps** (7-observation medians of log price minus the other venues' median; a step at k ln 10 is
a multiplier change, a whole-life k ln 10 level a wrong multiplier); unconfirmed one-day **jumps**; **volume regime
breaks** (≥100× in 30-observation medians of log volume against the other venues); **orphans** and cross-key
**handovers** (an asset key continued by another at the same price or a power of ten, return corr ≥ 0.9 on the
overlap); **listing metadata**: venue listing dates (Kraken, KuCoin `listed_ms`) and months with a bars file in the
archive listing (Gate `listing.json`, data.binance.vision file names), with a ≥3-month hole the panel also shows.

**Point in time.** Rows dated 2026-10-01 or later are never read: a pyarrow filter at read time (`day < cut`), asserted.
Listing months may be later (file names only). R600/R601 trades are used only when they closed before the cut.

| flag | all | in Track A universes | what it is |
|---|---:|---:|---|
| relist | 687 | (not an identity flag) | long gap at an unchanged level, other venues continuous |
| volume_break | 211 | 202 | relative volume ×100 |
| orphan | 79 | - | trades 30+ days after the asset stopped elsewhere |
| reuse | 47 | 46 | gap or jump at another level (NU, LUNA, LIT) |
| relisted | 43 | 42 | archive hole of 3+ months (6 end after the cut) |
| xvenue_break, jump, level | 40, 28, 22 | 39, 28, 16 | level step, unconfirmed move, whole-life offset |
| multiplier, redenom | 11, 5 | 11, 5 | power-of-ten step or level |
| rename, rename_candidate | 2, 20 | - | MATIC→POL; X:OIL→X:WTIOIL |

300 contracts carry an identity flag (284 inside R600-R602's guard-passed universe). Files (pool, provenance
`docs/provenance/identity_guard_20261222.json`): `data/identity_guard_20261222/flags.csv` (with a `carry_lanes`
column), `series.csv`, `lanes.csv`, `known_cases.csv`, `multiplier_check.csv`; the last two are copied to
`docs/reviews/identity_guard_20261222/`.

**Known cases.** NU: Gate `NU_USDT` relisted 2026-10 after 55 months, Binance `NUUSDT` 2026-11 after 56 (listing
months only). LUNA: Gate `LUNA_USDT` reuse 2022-05-26→28 (×32,900), Binance spot `LUNAUSDT` reuse 2022-05-13→31,
Kraken spot `LUNAUSD` level -7.8 (still the classic coin). MATIC→POL: rename 2024-09-04/10 (log ratio -0.0005).
1000PEPE/1000SHIB/1000BONK: no flag on `close_adj` (the panel's ×1000 multipliers are right); on raw closes each
asset shows multiplier flags with |k| = 3 (`multiplier_check.csv`). Other multipliers: HIP-3 `km:US500`/`mkts:US500`
vs Lighter `US500` (×10), `vntl:WHEAT` vs Lighter (×100), PURR (HL 100× below the others; ×10 steps on OKX
and Bitget in 2026-08).

**Relisted after the cut, like NU:** Binance `ANTUSDT` and Gate `ANT_USDT` (2026-11, after 29/26 months), Gate
`OXY_USDT` (2026-11, 48 months), Gate `MDT_USDT` (2026-10, 11 months). They sit in R275/R390, R277/R279, R439/R440,
R525/R535 and R568's universes (`lanes.csv`). Any lane reading them after the cut needs the identity recheck.

**Caveats.** Gate's archive lists 235/249 contracts in 2023-08/09 against 313 in 2023-07: 20 Gate `relisted` flags
from 2023-07 are that hole. Volume breaks are weak evidence (venue share moves). A flag is for review, not a verdict.

## 4. Lookahead spot-check: lab/daily.py and lab/panel.py pass

`tests/test_audit_data_lookahead.py` changes every numeric column of every fixture source known after t (bars by
their end, settlements by the minute), or drops those rows (a future delisting), and asserts every output at or
before t is equal: `daily.build` rows and market rows up to the decision at t; `panel.load_panel` fields,
`liquidity_rank`, and `align(resample(p, k))` for k = 4, 8, 24 at an hour inside each bar. 4 tests pass. Mutants are
caught: a 2-hour early `row_of` in lab.daily, a backward fill in lab.panel. **No lookahead bug.**

## 5. Fix path

1. Forward v1 readers: call `xfund_v1_guard.breaks(u, book, d)` before booking day d (report, then exit as
   `identity`); this is a new reader version, since `lab/carrylane.py` is pinned by frozen lanes.
2. Historical v1 replays (R507/R508 family): rerun with `xfund_v1_guard.replay` as a registered rerun (ids
   R890-R899, prefix x_) on rows before 2026-10-01 and compare trades; start with R508's PF_MONUSD window.
3. Lanes reading Gate/Binance after 2026-10-01: drop or recheck NU, ANT, OXY, MDT; pair LIT only after a level check.
4. Re-run `scripts/run_identity_guard.py` when the panel grows; it reads nothing after its cut.

## 6. Not checked

Forward P&L of R509/R510/R520/R524/R527 (not opened). Whether R508 held PF_MONUSD in its gaps. Bitfinex LIT's
identity. Listing metadata for OKX, Bitget, MEXC, HL, Lighter, dYdX, Deribit, Bitfinex (none on disk). The guard's
false-positive rate beyond the cases read here. Funding rows (the guard reads daily prices and volumes).
