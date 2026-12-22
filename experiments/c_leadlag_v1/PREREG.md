# PREREG: c_leadlag_v1. Does Binance USD-M lead Bybit linear (and OKX swap) by enough that an actor with latency L >= 1 s can trade the lagger, as a taker or as a gated maker?

Freeze with `lab.prereg.freeze()` before running anything. After that this file is never edited.

- **Registry id:** R701
- **Method:** M1001 (dossier `docs/methods/c_micro_maker.md`).
- **Family:** micro. Track C (microstructure) campaign 1, feature FEAT-002.
- **Owner (single writer):** the Track C session on branch `kiro/edge-micro-1` (checkout `/projects/sandbox/T-micro`).
  `scripts/c_run_leadlag.py` is the only writer of `experiments/c_leadlag_v1/results/`.
- **Date registered (UTC):** 2026-12-21

## The page before the test (CLAUDE.md "How I approach a subject")
0. **What the lab already knows** (checked on the pages):
   - R431 (`experiments/rawlead_v1/FINDINGS.md:52`): within Binance, USDT-to-USDC catch-ups are "almost instant.
     Median 7 ms"; half of the "leads" are noise that reverts; no edge at any delay from 1 ms.
   - R348 (`experiments/tapelag_lighter_v2/FINDINGS.md:9`): "Lighter's makers close the gap with Binance within a
     second"; a taker entering after 1 s earns -0.03 to +0.32 bp before costs.
   - R367 hftlead_v1: INCONCLUSIVE on one usable day (registry row).
   - R534 (`experiments/hft_ofi_v1/FINDINGS.md:10-11`): Hyperliquid absorbs its own flow more slowly than Binance;
     a cross-venue lead was "not measured here".
   - Family ledger `docs/reviews/family_ledger.md:26`: "a cross-venue lead (Binance OFI into Hyperliquid)" is open.
   - `python scripts/seen_rounds.py --pages lead` lists 15 pages (top: `docs/archive/SOURCES.md`,
     `docs/reviews/room_20261125c/critic_o7.md`); none tests Binance into Bybit/OKX alt perps at 1 s with a maker form.
   - Data no question has used: Bybit ob500/ob200 full books and OKX swap trades on these days (D3, downloaded for
     this lane), Binance aggTrades on the same days.
1. **Economic question:** does price discovery on the largest perp venue leave the second and third venues stale for
   longer than a retail actor's latency, by more than their fees?
2. **Mechanism:** each venue's matching engine; arbitrageurs who quote both venues move the lagger's book toward the
   leader. Fees (`docs/provenance/c_fee_records.json`): Bybit VIP0 maker 2.0 / taker 5.5 bp, **read**
   ("VIP 0 ... 0.0550% 0.0200%"); OKX 2.0 / 5.0 bp, **assumed**.
3. **Barrier:** none. Colocated cross-venue arbitrageurs act in milliseconds (R431: 7 ms median within one venue).
   Expect the lagger's catch-up after 1 s to be small.
4. **Fermi size:** a taker round trip on Bybit costs 11 bp in fees plus the spread; the R348 and R431 gross after
   1 s is 0-0.3 bp. A maker-gated entry pays 2.0 + 5.5 bp. So the taker form needs a catch-up of 11+ bp after 1 s,
   which only the largest leader moves (theta 10 bp) could leave. Assumed range if real: +1 to +3 bp a trade on a few
   hundred events.
5. **What we see that others do not:** nothing private; the free Bybit L2 archive lets the lagger be priced on its
   own book, which R348 could not do for Lighter at this resolution.
6. **Cheapest decisive observation:** the catch-up decay curve (lagger move after L, mid to mid) at L = 1 s. If it is
   inside +-1 bp, neither form can pay.

## Question
Does Binance USD-M's price lead Bybit linear and OKX swap for SOL/DOGE/LINK by enough that an actor with latency
L >= 1 s can act on the lagger, (a) as a taker on Bybit priced on its reconstructed book, or (b) as a gate letting a
passive Bybit quote rest only on the side the leader predicts, with strict trade-through fills on Bybit trades, net of
fees, at 1x/2x/3x?

## Universe
SOLUSDT, DOGEUSDT, LINKUSDT (`docs/provenance/c_micro_sample_d3.json`, fixed before the D3 download). Leader: Binance
USD-M perp of the same symbol. Laggers: Bybit linear perp (decided), OKX `<BASE>-USDT-SWAP` (diagnostic, taker form
only). A venue-own-universe lane of survivors; no cross-sectional score.

## Data
| Split | Days (UTC) | Leader (Binance) | Lagger | Manifests |
|---|---|---|---|---|
| discovery | 2023-07-13, 07-20, 07-26, 08-22, 09-23, 10-14 (first 6 of the seed-700 2023 days) | aggTrades (+ bookTicker diagnostic) | Bybit ob500 + trades; OKX trades | `c_binance_um_tick.json`, `c_bybit_okx.json` |
| validation | 2024-01-01, 01-12, 01-21, 01-31, 02-12, 03-11 (first 6 of the 2024 days) | aggTrades (+ bookTicker diagnostic) | same | same |
| holdout | 2025-07-01, 09-01, 11-01, 2026-01-01, 03-01, 05-01, 07-01, 09-01 | aggTrades (Tardis quotes as a diagnostic on 2025-07/09/11) | Bybit ob500 (2025-07-01) or ob200 (later days) + trades; OKX trades | + `c_tardis_fom.json` |

- **Format fallback, stated:** Bybit's archive switched from ob500 to ob200 files in late August 2025 (HEAD
  2026-12-21: 2025-08-15 ob500 200, 2025-08-25 ob500 404 / ob200 200). The 21 holdout book files after 2025-07-01 are
  ob200 (200 levels a side; the top of book, which is all this lane reads, is the same). Recorded in
  `docs/provenance/c_micro_sample_d3.json` (`head_2026_12_21`). D3 total 6.07 GB, under its 9 GB budget, so the
  fixed trim rule (drop LINKUSDT, then holdout to 6 days) did not apply. 180 of 180 D3 files ok.
- **Counts read before the freeze (`c_run_leadlag.py` listing):** 18 / 18 / 24 symbol-days usable in discovery /
  validation / holdout; bookTicker on 18 / 18 / 0; Tardis quotes on 0 / 0 / 9; OKX on all 60.
- **OKX day files are UTC+8 days** (the 2023-07-13 file's first row has created_time 1689177600912 =
  2023-07-12T16:00:00.912Z, a format read): OKX file D covers D-1 16:00Z to D 16:00Z, so the OKX diagnostic uses only
  00:00-16:00 UTC of each day, where it overlaps the Binance and Bybit UTC files.
- **Splits:** `lab/config.py` PROGRAM_VERSION 1. Seed SEED + 701 = 20261713.

## Feature lineage and point-in-time availability
Clock: each venue's own event time. Binance aggTrades `transact_time` (ms), bookTicker `event_time` (ms), Tardis
quotes `timestamp` (µs); Bybit ob500/ob200 message `ts` (ms); Bybit trades `timestamp` (s with ms decimals); OKX
`created_time` (ms). A decision at t reads only rows with time <= t; it acts at t + L. **Availability by venue time + L
underestimates real latency** (FEAT-001 measured receive ages p50 74 ms Binance, 81 ms MEXC, 73 ms Lighter, 328 ms
Hyperliquid on this machine, `docs/provenance/c_live_smoke.json`), and the venues' clocks may differ by tens of ms,
which is small against L >= 1 s but not measured.

| Feature / formula | Parent fields | Provider, venue, instrument, units | Measurement window and close rule | Published / first-received / computed time | Available by decision time? | Membership and coverage vintage | Revision / missing-value rule |
|---|---|---|---|---|---|---|---|
| leader trade mid m_L(t) = (last buyer-aggressor price + last seller-aggressor price) / 2 | aggTrades price, is_buyer_maker, transact_time | Binance USD-M perp, USDT | both last prints within (t - 5 s, t] | transact_time | yes | point-in-time archive | undefined if either side has no print in 5 s: no event |
| leader move r_L(t) = 1e4 (m_L(t) / m_L(t - 1 s) - 1), bp | m_L | same | 1 s | computed at t | yes | same | undefined if m_L(t - 1 s) undefined |
| diagnostic leader bookTicker mid | best bid/ask, event_time | Binance, discovery and validation only | last row <= t | event_time | yes | same | stale > 60 s: undefined |
| lagger Bybit mid, best bid/ask | ob500/ob200 snapshot + deltas, `ts` | Bybit linear perp, USDT | book after the last message with ts <= t | ts | yes | point-in-time archive | a snapshot resets the book; crossed or empty book: undefined |
| lagger move r_B(t) | Bybit mid | same | 1 s | computed at t | yes | same | undefined: no event |
| Bybit fill evidence | trades price, side, size, timestamp, RPI | Bybit | live window | timestamp | outcome only | same | RPI = 1 trades are not fill evidence (reported) |
| OKX lagger price | trades price, side, created_time | OKX swap | last buyer / seller-aggressor print <= t, within 5 s | created_time | yes | 00:00-16:00 UTC only | undefined: no trade |

## Rule (closed list)
- **Event:** at each Binance aggTrade time t, with D = sign(r_L(t)): |r_L(t)| >= theta, and the lagger's move in the
  same direction D x r_B(t) < theta / 2. theta in {2, 5, 10} bp. After an event, no new event for that symbol and
  cell until the cell's trade ends (refractory). No event in the last 120 s of a UTC day (every trade ends inside
  the day's files); for the OKX diagnostic, none after 15:58 UTC.
- **Timing of the event:** the event is stamped at its trade's matching time t, which precedes its publication by
  milliseconds; acting at t + L with L >= 0.1 s covers that (the archive carries no push time for trades).
- **Latency L:** {0.1, 0.25, 0.5, 1, 2, 5} s. **Decided L = 1 s; also reported at 2 s.** H in {1, 5, 30} s.
- **Form (a) taker on the lagger (Bybit):** at t + L, buy (D = +1) at the Bybit best ask, or sell at the best bid, of
  the book at t + L; close at t + L + H at the opposite touch of the book at t + L + H. Net = D x 1e4 x (exit - entry)
  / entry - k x (5.5 + 5.5) bp.
- **Form (b) gated maker on the lagger (Bybit):** at t, a passive order at the Bybit touch on side D (buy at the best
  bid for D = +1) of the book at t; live from t + L (rejected if it would cross then); cancelled when an update at s
  shows the touch moved away, effective s + L, or at t + L + H; filled at its price by the first Bybit trade strictly
  through it (RPI = 0) while live; closed at t_f + H at the opposite touch of the book at t_f + H + L. Net = D x 1e4 x
  (exit - P) / P - k x (2.0 + 5.5) bp. Unfilled orders are counted with their would-be outcome (reported, not scored).
- **OKX diagnostic, taker form only:** entry at the last OKX buyer-aggressor print (D = +1; seller for D = -1) at or
  before t + L, exit at the last opposite-aggressor print at or before t + L + H, fees k x (5.0 + 5.0) bp (assumed).
- **Primary output, the decay curve:** for every event, the lagger's remaining catch-up after L,
  D x 1e4 x (mid_B(t + L + H) - mid_B(t + L)) / mid_B(t + L), per L, theta, H, venue (OKX on its trade mid) and year
  bucket 2023 / 2024 / 2025H2-26. Also the leader's own continuation over the same window.
- **Decided leader signal: the trade mid, for all splits** (Binance bookTicker ends 2024-03, so the holdout has trades
  only; using trades everywhere keeps the splits comparable). The bookTicker-mid leader is a discovery/validation
  diagnostic; Tardis quotes on 2025-07/09/11 a holdout diagnostic.
- **Grid count:** decided (Bybit, trade mid) 3 theta x 6 L x 3 H x 2 forms = 108; OKX taker diagnostic 3 x 6 x 3 =
  54; bookTicker-leader diagnostic on Bybit 108. **270 trials**, all counted. Selection uses only the 18 decided cells
  at L = 1 s.

## Splits and cost
Splits above (program version 1). Cost 1x = the fees above; 2x and 3x multiply them. The spread is paid through the
touch prices, not multiplied.

## Gates
Observation = one event's trade (form a) or one filled order (form b). t = mean / standard error clustered by UTC day
(CR1, the three symbols of a day in one cluster) on net bp at 1x; Newey-West t (5 lags) reported.
- **Discovery:** among the 18 decided L = 1 s cells, eligible with >= 120 observations, mean net 1x > 0 and t >= 3.5;
  top 3 by t selected and committed to `results/selection.json` before validation is read.
- **Validation:** >= 60 observations, t >= 2.0 at 1x, mean net > 0 at 2x, and SIGNAL under the null.
- **Holdout (read once, for validation passes only):** >= 40 observations, t >= 2.0 at 1x, mean net > 0 at 2x.

## Null
60 replicas per selected cell: the leader's series is shifted by an offset drawn once per replica from U[30, 300] s
(seed 20261713) against the real lagger; events, entries and exits are recomputed. SIGNAL if the cell's mean net at
1x exceeds the 57th of the 60 sorted replica means (p <= 0.05), else NOISE. Run on validation (decides) and on any
holdout pass (reported).

## Verdict (frozen vocabulary)
- **PASS:** a selected cell passes validation and holdout.
- **WEAK:** a selected cell passes validation, not holdout.
- **BELOW_COST:** no PASS or WEAK, and the largest discovery mean catch-up (mid to mid, form-free) among the
  decided L = 1 s (theta, H) pairs is > 0 with day-clustered t >= 2.0: the lead outlives 1 s but costs take it.
- **NULL:** otherwise.
A PASS earns a forward paper lane under a new id before any claim.

## Multiplicity
This lane 270 trials. Program trials so far 9,785,964 before R700-R702 (`lab.registry.program_trials`,
2026-12-21); with R700 (240) and R702 (12), 9,786,486. Bookkeeping, not an effective independent-test count.

## Forecast (outside view, written before the freeze)
- **Base rate:** micro 1 of 9 decided passed (`scripts/base_rates.py --family micro`, Laplace 0.18); the pass did
  not reach a forward edge.
- **Prior pi = 0.02:** R431 and R348 show catch-ups in milliseconds to under a second; at 1 s the remaining move is
  expected inside +-1 bp, against 7.5-11 bp of fees.
- **Power** about 0.5 (assumed). **P(PASS) = 0.02 x 0.5 + 0.98 x 0.01 = 0.02;** PPV 0.51.
- P(BELOW_COST) 0.30, P(NULL) 0.66, P(WEAK) 0.02.
- **Why run it:** the cross-venue lead is the ledger's named open micro question; the decay curve by year answers
  whether the lead ever outlived a second on alt perps, and form (b) tests the maker use of a lead that R431's Part C
  only described.

## Evidence lineage and admission
- Canonical method id M1001. Parent rounds R431, R348, R367, R534. Decision group: R701 alone.
- Samples already seen: none (D1/D3 integrity checks only).
- `docs/GATES.md` sha256 e7dd02fa43747598959838677cb413578ce8f7cfee59704bd20e4fdfca15a926; this lane does not meet its
  admission requirements (no dependent-null calibration, trimming, leave-two-coins-out or 80%-power calculation);
  its verdict is lane-native and exploratory; no across-family selection control.

## Stop rules
- Discovery -> commit selection -> validation -> holdout, once each. Under the frozen runner the first `run` computes
  discovery only and writes `results/selection.json`; the second `run`, which the implementation refuses while that
  file is absent or uncommitted, reads validation and then the holdout for validation passes only. No new thetas, latencies, venues, symbols or
  days after any result.
- The implementation (`scripts/c_impl_leadlag.py`, `tests/test_c_impl_leadlag.py`) is written after this freeze and
  before any statistic, locked by `python scripts/c_run_leadlag.py lock-impl` and committed; `run` refuses otherwise.
- `scripts/c_fetch_micro.py fetch` is not re-run on `data/c_manifest/d3.json` (it would rewrite the frozen
  `docs/provenance/c_bybit_okx.json`).

## Pre-mortem
1. Trade-mid leader is noisier than a quote mid; the bookTicker diagnostic on discovery/validation measures the loss.
2. Bybit book reconstruction errors (a missed delta) would show as crossed books; such seconds are undefined and their
   count is reported.
3. Cross-venue clock offsets are not measured; L >= 1 s for decisions makes tens of ms immaterial.
4. 6 / 6 / 8 day clusters; the holdout spans 15 months of regime.

## Input hashes
| path | sha256 |
|---|---|
| `scripts/c_run_leadlag.py` | aff0d5f8e33d718ed1ed9813b7ad50c02685d6bf2688c55c1c58f317a64fcbe3 |
| `scripts/c_lane_common.py` | 991c8c1d026cfd507da8417a904651706f67dc1ea359ec2dce41b8252fb2e007 |
| `tests/test_c_lane_common.py` | b033f34bcf2ad9d8e890f2c135d48600e0f7404123290329deb0c86a99c582bc |
| `scripts/c_fetch_micro.py` | 545d9d410b054b6789dbd5bd1a272bbce6e48197bc0c3ef7b240c4fe56fa230e |
| `lab/config.py` | bcfb9b3376e8f7be62940288a8d358f72597a2b95bbde84f76d409b00f4b8e59 |
| `lab/prereg.py` | 3574d23d3218e86f32305e670c492091bc2d6aa65d2e8a72675be3971b66c508 |
| `docs/GATES.md` | e7dd02fa43747598959838677cb413578ce8f7cfee59704bd20e4fdfca15a926 |
| `docs/methods/c_micro_maker.md` | 3c8cfcebacd1bc8f9c69b0c94bcba16061906acabe9f83695ad86e5b345dda7b |
| `docs/provenance/c_binance_um_tick.json` | 36bb3eeaecc6827fbc2959e65d448e7579227d7518275cfd9767125f6de025ca |
| `docs/provenance/c_tardis_fom.json` | 79814d801f1c379eb78495522345721ebda3559b0a757af059e716db124374d9 |
| `docs/provenance/c_bybit_okx.json` | 17e37a1b0aefa25574a58fdba9769b5e0eff4061077dd4a400ced8bef401ec50 |
| `docs/provenance/c_micro_sample_d3.json` | cb489f921d0e8a544d639d3b99487c5f4a59d968a302eecfce485bb631da096c |
| `docs/provenance/c_fee_records.json` | 3712495cf0e6598f2019c7227471b2da59a1c530112a9641527fe6cab3db7139 |
