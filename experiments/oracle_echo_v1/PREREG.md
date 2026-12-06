# PREREG: oracle_echo_v1 (R547), does the xyz weekend move echo OKX's mark, and does the gap narrow by Monday?

Freeze with `lab.prereg.freeze()` before any statistic. Never edited afterwards; a change is a new lane.

- **Registry id:** R547
- **Method id:** M571
- **Owner (single writer):** the session that froze it
- **Date registered (UTC):** 2026-12-04
- **Code:** `scripts/run_oracle_echo.py` (selftest: `--selftest`, synthetic fixtures under `/tmp` only)
- **Trials:** 0. This is a mechanism measurement, not a decision cell; no registry trial-count increment is claimed.
- **Mode:** mechanism-only. No P&L, costs, funding, Sharpe, equity curve, or trading verdict.

## Question

Over Friday-Monday weekends in the window, is there a Sunday-evening gap between trade.xyz's US-stock perp and
OKX's X-Perp mark price, and does that gap narrow by Monday 10:00 New York? This is a question about the
tradable-proxy relationship only. It is not a test of the OKX index formula and not a test of capturability.

## What the author had seen / seen exclusions

- `data/oracle_echo/manifest.json` records raw public OKX acquisition only and states that no returns, spreads,
  correlations, performance or market statistics were computed. The xyz files are the matching hourly acquisition.
- **2026-12-01 through 2026-12-04 inclusive are already inspected and are excluded.** No statistic on those dates is
  used, reported, or allowed to influence a rule.
- No real-data statistic was run while writing this PREREG or the runner. The only execution so far is
  `scripts/run_oracle_echo.py --selftest` on synthetic fixtures under `/tmp`.
- The current OKX index-component weights are a **2026-12-04 snapshot only**. No historical weights are used. The
  component JSONs are hashed for provenance and their fetch timestamps recorded; their weights are never read into
  a calculation. This measures the tradable-proxy relationship, not the index formula.

## Data (read only)

Direct inputs are `data/oracle_echo/` files. `manifest.json` (OKX acquisition) and `xyz_1h/coverage.json` are frozen
by sha256 below, as is every direct CSV/JSON input. `manifest.json` also carries the per-file sha256 of the OKX CSVs,
component JSONs and raw pages; the run verifies those entries before and after reading. Funding files are hashed as
inputs but are **not used** in any calculation.

```inputs
03a83aa7b690d96da6df211213dfd141ff1a7e8b8042650b93be408c77319843 scripts/run_oracle_echo.py
831fe1dfa2c794bc0467137bb10f9395895ecddecfffcbc860b2c6273faae18d lab/sessions.py
b5e0700e75432eb3b651e6ab22295f2519ad8b16601fa824fa0f03f05ab1539a scripts/xyzwknd_rule.py
3574d23d3218e86f32305e670c492091bc2d6aa65d2e8a72675be3971b66c508 lab/prereg.py
ca88204a851426f967edba5e5d20154d2283c1a19edeb9591053a731cad80814 data/oracle_echo/manifest.json
239039efcd3f1d2a238846925cbd5e25b377c41508e0d8bbc5082df3c70661c9 data/oracle_echo/xyz_1h/coverage.json
8a135dde9295419b4052ef9355e0d3a8f2d55b1074e3c9e6c98667d43664367f data/oracle_echo/xyz_1h/AAPL.csv
72c9197079c52c88a1be08ab9a7a1fc3f9d9160aa17e2acee5e587012d0cdebb data/oracle_echo/xyz_1h/NVDA.csv
51aaf99568a2d719706f4135ab1782ed528dad4e6a19170559b93265930da0d9 data/oracle_echo/xyz_1h/TSLA.csv
a60d06ead8f00c9a0d6283c3241926d65e4af94987b4bbe1593d78cdd0a53a3c data/oracle_echo/xyz_1h/AMZN.csv
fdcd137214ec849faab7f59f16f2bc6425382d8ee9727cb656ca47e9f5799013 data/oracle_echo/xyz_1h/AAPL_funding.csv
d4f7c1031c40dd3762379e0619270b41c626a089644557e077df62b9df81c0df data/oracle_echo/xyz_1h/NVDA_funding.csv
268733e6ffda30be61ccea35c9d00b3c45c20a0179847a1e09cd54d5a1eecf76 data/oracle_echo/xyz_1h/TSLA_funding.csv
7e1539a34b9419352bff9fdc492f163e5ac21f129c7be1d9f98c7cb71bdaf404 data/oracle_echo/xyz_1h/AMZN_funding.csv
109d01c5bff7021219d190bf9ad05bf9b427e0e6f29455f30a994027962f28ea data/oracle_echo/index_1h/AAPL-USD.csv
413658b41f20ba67035a460d514164b992bdc5613981f5f864c981921a0a3e3c data/oracle_echo/index_1h/AMZN-USD.csv
389202826361c4fe31c51af34739279651b194ea81b1409d3f0b19fcdc0d2ade data/oracle_echo/index_1h/NVDA-USD.csv
19691849f944cd40d1eeabcff8966105bbcf9ac6004d983caa65bee4a0d256ee data/oracle_echo/index_1h/TSLA-USD.csv
33c1ef1bdd2b4999a44a183b60c3addb3641c21de47a70c1a1a98e6ef12941f7 data/oracle_echo/mark_1h/AAPL-USD_UM_XPERP-310613.csv
bbb0f06f12b8d5817f5f23d2884a59bb6421a1a0102a038ef30e349f7350b91a data/oracle_echo/mark_1h/AMZN-USD_UM_XPERP-310613.csv
0ca2c79ad77fd1680d08ad191138ceb5b9eebf2e1c91e46b65ccd3ac0b4d297f data/oracle_echo/mark_1h/NVDA-USD_UM_XPERP-310613.csv
691021f4c4d61b354f1c6c089f4d3df7eccd89b16a8879e7e53be2fd37c94702 data/oracle_echo/mark_1h/TSLA-USD_UM_XPERP-310613.csv
54744ae91f9287dd839706216af2cd8f622514e1f04112c043c93c1f570ffb17 data/oracle_echo/index_components/AAPL-USD.json
b7107521e8b2059e8d5c2eb7b9e18fe188d637a596e364f14d0d4cc08ceea0d4 data/oracle_echo/index_components/AMZN-USD.json
a14b6b6042c19de4a3e52e64a022dda6f88c5d84777aea91355d5c71a05645a9 data/oracle_echo/index_components/NVDA-USD.json
6796beca12fc2651c3f1620e39d1a1c7043f147546e7a8cb24bc67ec2423bfad data/oracle_echo/index_components/TSLA-USD.json
```

Universe: AAPL, NVDA, TSLA, AMZN only; no delisted-symbol question and no cross-sectional membership claim. xyz
columns `t,T,o,h,l,c,v,n` (hourly, `t` = open epoch ms); OKX columns `instId,ts,o,h,l,c` (hourly, `ts` = open epoch
ms). The xyz funding CSVs are provenance-only inputs.

## Window and calendar (exact)

- Dates **2026-06-09 through 2026-11-30 inclusive**. The first Friday is 2026-06-12. A weekend is in scope when its
  Friday is in the window and its Monday X2 is on or before 2026-11-30. **2026-12-01..04 are excluded** as already
  inspected.
- A weekend is Friday R to Monday X2. Skip it when:
  - Friday is an NYSE holiday (or otherwise not a weekday trading day) per `lab.sessions.NYSEHolidays`;
  - Friday is an actual 2026 early close: **2026-11-27** and **2026-12-24**. **2026-07-02 is not an early close**;
  - Monday is an NYSE holiday (or weekend).
- Also skip a whole weekend if any required price is missing for any name (complete four-name panel only).
- All clock times are America/New_York with DST, using `scripts/xyzwknd_rule.py`'s `NY` and epoch-ms conversion.

Targets (New York): **R** Friday 20:00; **E** Sunday 19:00; **X1** Sunday 22:00 (after xyz's 20:05 external resume);
**X2** Monday 10:00.

## Prices (exact)

- **xyz:** R462 `price_at` semantics after filtering to volume-positive candles (`v > 0`): the close of the last
  hourly candle whose open time is in `[target - 3h, target - 1h]`; NaN when there is none, or when that close is not
  positive. A zero-volume candle is never used even if it is the latest.
- **OKX index and OKX mark:** the same `[target - 3h, target - 1h]` window and last-available-close rule, with no
  volume requirement (R462 `price_at` on the unfiltered series).
- A weekend requires all 12 prices (xyz, index, mark at R, E, X1, X2) for all four names; otherwise the whole weekend
  is skipped and counted.

## Features, formulas and lineage

| Feature | Parent fields | Venue / units | Window and close rule | Availability / missingness |
|---|---|---|---|---|
| `W_xyz` | xyz `t,c,v` | trade.xyz hourly close, bp | `1e4 ln(P_E/P_R)`, R462 price_at, volume-positive | all four targets required; else weekend skipped |
| `W_index` | OKX index `ts,c` | OKX index hourly close, bp | same window, last available close | same |
| `W_mark` | OKX mark `ts,c` | OKX X-Perp mark hourly close, bp | same window, last available close | same |
| `Gap_E`, `Gap_X1`, `Gap_X2` | xyz and OKX mark closes | bp | `1e4 ln(xyz_k / okx_mark_k)` at k = E, X1, X2 | same |
| `convergence_X1`, `convergence_X2` | gaps | bp | `|Gap_E|-|Gap_X1|`, `|Gap_E|-|Gap_X2|`; positive = narrowing | same |
| same-sign flags | gaps, W | boolean | `sign(Gap_E)==sign(Gap_Xk)`; `sign(W_xyz)==sign(W_index/W_mark)` | same |
| W ratios | W | ratio | `W_index/W_xyz`, `W_mark/W_xyz`; NaN when `W_xyz == 0` | descriptive only, never hedge ratios |

All inputs are historical public candles (latest-vintage acquisition, not point-in-time membership). There is no
universe selection, ranking, normalization, funding, cost, or execution assumption. The component weights are
current-snapshot-only and are not a feature.

## Reporting (exact)

`experiments/oracle_echo_v1/results/weekends.csv`: one row per name-weekend, columns `weekend` (Friday ISO date),
`coin`, `W_xyz`, `W_index`, `W_mark`, `gap_E`, `gap_X1`, `gap_X2`, `abs_gap_E`, `abs_gap_X1`, `abs_gap_X2`,
`convergence_X1`, `convergence_X2`, `narrow_X1`, `narrow_X2`, `same_sign_gap_X1`, `same_sign_gap_X2`,
`W_index_over_W_xyz`, `W_mark_over_W_xyz`, `same_sign_W_index`, `same_sign_W_mark`.

`summary.json`: lane/registry/method, `trials: 0`, window and exclusions, calendar rules, counts (Fridays, eligible
weekends, holiday/early-close skips, weekends skipped for missing prices, name-weekends used/skipped, per-coin
missing counts), per-name and pooled blocks with median/mean of W, signed and absolute gaps at E/X1/X2,
convergences, W ratios, fractions narrowing at X1/X2, fractions with same gap sign at X1/X2, fractions with same W
sign for index/mark, data hashes, component-snapshot timestamps, and the screen outcome.

- **Fraction narrowing:** `convergence > 0` (strict); zero is not narrowing.
- **Fraction with same sign:** primary is `sign(Gap_E) == sign(Gap_X2)`; X1 is also reported. W-sign agreement with
  index and mark is a separate descriptive fraction.
- W ratios are per-weekend descriptive diagnostics only, **never hedge ratios**. Median/mean ratios omit NaN
  (zero `W_xyz`).

## Primary mechanism screen (exact)

On pooled name-weekends:

1. median `|Gap_E|` >= **20 bp**, AND
2. median `convergence_X2` > **0 bp**, AND
3. at least **60%** of name-weekends have `convergence_X2 > 0`.

All three true -> **DATA_PASS**; otherwise **NULL**. An empty sample is NULL. This is a mechanism screen only: it is
not a SIGNAL/NOISE verdict, not evidence of a tradable edge, and it carries no P&L, cost, funding, Sharpe or trading
claim.

## Multiplicity

0 trials, 0 variants, 0 parameter searches, 0 registry trial increment. The screen thresholds are fixed here before
any real-data read. There is no holdout, no null model, and no cross-family selection claim.

## Stop rules and future lane requirement

- This lane ends after the single frozen mechanism measurement and its `summary.json`. No new features, thresholds,
  exits, or date ranges may be added after seeing results; any change is a new lane id.
- **Any trading lane requires a new registry id, forward component recording, and an explicit cost model.** This
  lane's DATA_PASS/NULL cannot be used as a trading verdict or as evidence of executable returns.
- No real orders, no credentials, no data edits, no registry/journal edits under this lane.

## Selftest

`python scripts/run_oracle_echo.py --selftest` builds synthetic fixtures only under `/tmp` (temporary directory
`oracle_echo_selftest_*`) and never opens `data/oracle_echo`. It checks: the calendar (plain weekend, Juneteenth,
observed Independence Day, Labor Day Monday, 2026-11-27 early close, 2026-12-24 in the explicit set, 2026-07-02 not
an early close); xyz volume-positive `price_at` and the 3 h staleness limit; OKX price_at without volume; exact
W/gap/convergence/W-ratio arithmetic on a synthetic weekend; a DATA_PASS fixture; NULL fixtures for the 20 bp floor
and for widening gaps; and whole-weekend skipping when one name has a missing price. Selftest writes only under
`/tmp`; it does not write `experiments/oracle_echo_v1/results/`.