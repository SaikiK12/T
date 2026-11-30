# PREREG: gap_breadth_ext_v1 (R535). Did the design-gap carry keep paying in the seven weeks after R525's window?

Freeze with `lab.prereg.freeze()` before `scripts/fetch_gap_ext.py fetch` and before
`scripts/run_gap_breadth_ext.py run`. Never edited afterwards.

- **Registry id:** R535. **Method:** M552.
- **Family:** carry (a refresh: the same rule on later data; decay measurement).
- **Owner (single writer):** the Claude session that froze it. `scripts/fetch_gap_ext.py` is the only writer of
  `data/gap_ext_20261117/`, and `scripts/run_gap_breadth_ext.py` the only writer of
  `experiments/gap_breadth_ext_v1/results/`.
- **Date registered (UTC):** 2026-11-30.

## Why
- **The owner, 2026-11-30:** "quand t'as un breakthrough tu te poses pas la question sur des anciennes runs si elles
  ont besoin d'un refresh". Plan step 4, queue row Q2 (`registry/refresh_queue.csv`).
- **R525** (`experiments/gap_breadth_v1`) ended on 2026-09-30. The December money reads (R523 about 12-13, R510
  about 12-19) read forward journals that start on 2026-11-19. The weeks between are the freshest look at whether the
  carry still pays before money, and nobody has run the twelve books on them.
- **The decay estimate** ("l'usure : environ −30 % du niveau par an (cycle 8)", `docs/strategies/STRATEGY_BOOK.md:58`;
  `docs/reviews/december_decision_20261125.md:7`) is an in-sample trend; this measures the level on later data.

## Design (R525 unchanged; only the end date and three venues' file copies change)
- **Same** frozen loader (`scripts/run_carry_v2_audit.py`), engine (`lab/xfund_v2.py`), book (R275's L14d th5% K20
  with the correlation guard), costs (7/14/21 bp a leg) and universe (`symbols.csv`, a byte copy of R525's: coins
  listed after 2026-09-30 are not added).
- **Window:** 2021-01-01..2026-11-17, so every book carries its history into October as it would have live.
- **Data:**
  - Kraken, KuCoin, Hyperliquid and Deribit: the held folders, which already reach 2026-11-17 (rebuilt 2026-11-17..21
    for R508, R511 and R519).
  - Binance, Gate and Bitfinex: `python scripts/fetch_gap_ext.py fetch` after this freeze. It writes copies under
    `data/gap_ext_20261117/` (held rows, then 2026-10-01..11-17 from the same archives and parsers that built them;
    the held row wins on a duplicate time). It refuses to write while Binance's or Gate's November archive is
    unpublished (expected 2026-12-01..02). It never writes to a held folder.
  - Before this freeze, `python scripts/fetch_gap_ext.py check` rebuilt September 2026 by the same code paths:
    Binance BTC/ETH/SOL klines and funding, Gate BTC/ETH candles and funding, and Bitfinex BTC/ETH candles and
    funding (REST, 2026-09-25..30) all equal the held rows. It read nothing after 2026-09-30.
- **Engine checks done before this freeze, on seen data:** R525's book cut at 2026-08-31 equals R525's daily nets to
  1e-16 on every day but the last, which carries the engine's forced exit (7 bp on the book; four pairs checked). So
  the engine is causal, and a window's last day is not a normal day.

## Decided
- **Reproduction first:** every pair's 1x daily net up to 2026-09-29 must equal R525's saved series within 1e-12. On
  any gap, or fewer than 12 pairs, the run writes REPRODUCTION_FAILED with the gaps and no other statistic.
- **Decided window:** 2026-10-01..2026-11-16 (47 days). 2026-11-17 carries the forced exit: reported, not decided.
- **Decided statistic:** the equal-weight portfolio of the 12 pairs (each day, the mean 1x net of the pairs live that
  day): mean, annualized, and Newey-West t (lag 10, as R525).
- **Verdict:**
  - **HOLDS:** mean > 0 and NW t ≥ 1.0;
  - **FADED:** mean ≤ 0;
  - **WEAK:** otherwise.
- **What each verdict does (written now):**
  - **FADED:** cards A1-A4 get a warning line, and the stake I propose after a December pass is half of what the
    December rule (`docs/reviews/december_decision_20261125.md`) would give.
  - **HOLDS or WEAK:** the cards gain the numbers; no rule changes.
  - The December rule and dates do not change on this result.
- **Reported, not decided:** 2x and 3x costs; the window with its last day; by month; the 12 months before
  (2025-10-01..2026-09-29) from the same run; each floorless sleeve (Kraken's is the money sleeve); each pair.

## Power, break-even and supply (CLAUDE.md step 4)
- **Supply:** continuous holding; 12 pairs, about 7 live a day in R525's history; 47 days.
- **Power** (R525's seen daily nets, 2025-10-01..2026-09-29: annual +7.25%, Sharpe 4.19):
  - expected t over 47 days if the edge holds at full strength: 4.19 × √(47/365) ≈ 1.50, so P(t ≥ 1) ≈ 0.69;
  - at half strength (Thorp's shrink): t ≈ 0.75, P ≈ 0.40;
  - with no edge: P ≈ 0.16.
  - Rolling 48-day windows of the seen portfolio since 2024-10: mean > 0 in 93%, t ≥ 1 in 83% (in sample, so high).
- **Break-even:** the books cleared 3x costs in R525. The decided statistic is at 1x (7 bp); measured Kraken costs are
  15-20 bp (`docs/reviews/recost_20261130.md`), so the 2x and 3x rows are the realistic ones and are reported.

## Forecast (Ioannidis; `registry/forecasts.csv` the same hour)
- **Family pass share:** carry 60% of 30 decided (`scripts/base_rates.py`). This is a persistence question, not a new
  idea, so the prior is on persistence.
- **Prior** that the edge is at least half its last-12-month level in Oct-Nov: 0.70 (decay estimated at about −30%
  a year, `STRATEGY_BOOK.md:58`; R525's 2025 year was weak at +2.19%; the non-Kraken pairs were "at about zero in
  2026", `december_decision_20261125.md:7`).
- **P(HOLDS)** ≈ 0.70 × 0.55 (a mix of full and half strength) + 0.30 × 0.16 ≈ **0.43**.
- **P(FADED)** ≈ 0.70 × 0.10 + 0.30 × 0.50 ≈ **0.22**.

## Pre-mortem: "it failed because…"
1. **The reproduction failed:** an extended copy differs from a held file on a held day. The merge keeps the held row
   and the September check passed, so this is unlikely; the run stops cleanly if it happens.
2. **A venue's November file is missing for some coins** (delisted in October): the coin's data ends early, the engine
   closes it on its last day at mark, as in R525. Reported in the manifest's `missing` lists.
3. **47 days are too few:** a WEAK verdict is likely even if nothing changed (power 0.40-0.69). WEAK is read as "no
   evidence either way", never as a fade.
4. **The window is partly seen** (below), so a HOLDS is not a clean out-of-sample confirmation for Kraken's or
   Deribit's legs.
5. **A market regime** (October 2026's moves) dominates 47 days. The by-month row and the sleeves show it.

## What the author has seen in this window
- **Kraken's funding, 2026-10..11,** was read as a leg in R511 (Kraken + Aster, 2025-11-17..2026-11-15) and R515
  (Kraken + OKX, 2026-08-10..11-15). Their verdicts are known to me; their October-November means by coin are not.
- **Deribit + Hyperliquid** was run by R519 on 2023-05-01..2026-11-17: one of the twelve books, with this window
  inside its full-window result (not split by month).
- **Hyperliquid's funding** after 2026-09-30 was read as a leg in R519. **KuCoin's** held files were rebuilt on
  2026-11-18 (`data/kucoin_hist/manifest.json`); no PREREG of R508-R526 names a KuCoin read after 2026-09-30.
- **Never computed on this window:** the other ten pairs' books and the portfolio. Binance, Gate and Bitfinex rows
  after 2026-09-30 have not been fetched (the September check stopped at 09-30; Bitfinex's check fetched to 10-01
  exclusive).

## Trials
- **This round:** 1 (the portfolio verdict). The pairs are reported, not decided.
- **Program trials:** 9,785,796 before, 9,785,797 after.

## Inputs
| File | sha256 |
|---|---|
| `scripts/run_gap_breadth_ext.py` | 7bb1d1091af03cfd6ba3e26f111bd32a8e1698d20c33a37d5fc24e72197dfd78 |
| `tests/test_gap_breadth_ext.py` | c16c425fa83b025dde796b6d409f9d7d0b887c9895772b1c46872a467e723f89 |
| `scripts/fetch_gap_ext.py` | 1adb67fce10ef9c022b3e74e124b3cc7d6d1b12d1d11aaff2d2d5169913dad37 |
| `scripts/fetch_bitfinex_history.py` | 424442fdec25bb5ed9112bc5333baa348499d7c9b029067202f2e0b4b4907baf |
| `scripts/fetch_gate_history.py` | 6a91ed98edafeb769c21f3dba52c4f4d1c800e3c0451d2096003c20b0e523c26 |
| `lab/data.py` | a32e993454728aa37e52559d798406ee64bffdcd9196b183ec908addd63b5dbe |
| `scripts/run_gap_breadth.py` | 501c0286dbb28bd0adc519c3c9e953c68d1cdd872d7a34c001a9dcc83494b27b |
| `scripts/run_carry_v2_audit.py` | 1ba92fe3df40a0eac920e47c69ac4b7b9024750d4ba13f94edcfbe8f4550b7e5 |
| `scripts/run_xfund_bfx.py` | 62c1c214856c80b5006527824778815069cf341b740bb5d48c4d646364d30b79 |
| `lab/xfund.py` | d34e99a05241899543feacc4f443a0115dfd779c61f134b9880e241101dafe1d |
| `lab/xfund_v2.py` | fa85ef56885a1d6736dd92e73f8bce44e97ce9ee001739526caef86ae1ba62cd |
| `lab/stats.py` | bc323ae56d57077dcace41ea9e0af02dfc03c0d954cf7eb736979350a537ca34 |
| `experiments/gap_breadth_ext_v1/spec.toml` | 82a2afe7d897362b13ea277219153038563f5b818e8c3b8938260857d8ca4dd3 |
| `experiments/gap_breadth_ext_v1/symbols.csv` | 74494ecaa77f7aa5db6b63afa562e3c044a7388cc74d8c8c47c547d3dbd1f9d9 |
| `experiments/gap_breadth_v1/results/pair_daily_net_1x.csv` | f1720372f66acc53023a2b4653278085cfa462b46f97b240eaed9dd1ad0ab0dd |
