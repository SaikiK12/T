# PREREG: stockperp_gap_v1 (R547). Stock perps: short Kraken (premium-only funding, rich), long trade.xyz (half floor)

Freeze with `lab.prereg.freeze()` before any reserved row is read. Never edited afterwards; a change is a new lane.

RESERVED-VENUE-READ (declared in `RESERVED.md`; Kraken's reserved sample, batch 1 of 4, `docs/GATES.md`)

- **Registry id:** R547
- **Method:** cross-venue funding carry (M468's family) on a new asset class. The side is short Kraken, long xyz,
  fixed from the open-set measurement below. The venues' rules alone gave the opposite side in the first draft.
  **Claim:** Claude, session on `claude/yo-9a1k5w`, 2026-12-07 (owner: "continue tes recherches… est-ce que tu fais
  ton truc le mieux possible").
- **Paper only.** Nothing here orders, deposits or moves money.
- **History of this file:**
  1. A first draft (long Kraken, from the crypto design gap of R507/R508) was read by a critic
     (`docs/reviews/room_20261207/critic_r547_prereg.md`, eleven must-fix items).
  2. The open-set measurement then reversed the side, and a second critic read the rewrite
     (`critic2_r547_prereg.md`, nine must-fix items).
  3. This file applies both.

## The approach page (CLAUDE.md "How I approach a subject")
0. **What the lab knows.**
   - R475 measured xyz's stock funding against the stock (+10.11%/yr on the names it held, a selected sample).
   - The census lists Kraken as floorless (`reflection_20261125_census.md` §1).
   - R525 (`experiments/gap_breadth_v1/symbols.csv` lines 49, 274, 371, 491, 498, 569, 656, 667, 809) read Kraken's
     funding on the open names below against Binance, never against xyz.
   - No lane has read Kraken's reserved contracts: they have no Binance perp and sit in `data/kraken_hist/reserved/`.
     No batch has read Kraken's reserved sample (registry: R286, R391 and R392 read 2020, Gate, MEXC-only, KuCoin, dYdX
     and Lighter).
1. **Economic question.** Do Kraken's stock-perp longs pay a funding rate well above what trade.xyz's longs pay on the
   same stock, by more than costs and the drift between the two marks?
2. **Mechanism.** The rules, from the venues' pages (`room_20261207/reader_stockperp_funding.md`, WebFetch summaries):
   - **Kraken:** funding from the average premium, clamped ±0.5% an hour, paid hourly, **no interest term**.
     - `data/kraken_hist/contracts.csv` (public instrument metadata, not the reserved files) gives `funding_ms` 3600000
       for every contract here.
     - Dividends: "a payment from short position holders to long position holders at the time of the cashflow event
       ex-date" (reader 1c).
   - **trade.xyz:** F = 0.5 × [P + clamp(r − P, −c, c)], paid hourly, with r = 0.01%/8 h (0 for EUR, GBP, JPY and KRW).
     - The deployer's c is 0.0003 per 8 h by default (reader 2a; the core page says 0.0005, unresolved).
     - Inside |r − P| ≤ c the rate is 0.5 × r, 5.48%/yr, whatever the premium; outside, half the premium passes.
   - **Measured on the open set:** xyz's longs paid 2.0-9.5%/yr (mean 7.1). Kraken's longs paid 13.8-44.6%/yr (mean
     28.4). So xyz halves and bands its premium, and Kraken passes its own premium through whole: retail longs who bid
     Kraken's perp above the index pay that premium.
3. **Barrier.**
   - Kraken's xStocks perps exclude several countries: the US, UK, Canada and Australia on the app page, and the EEA on
     the xStocks product page (reader 1e).
   - An arbitrageur needs margin on two venues, one of them on-chain.
   - The premium can widen while held.
   - The contracts are new (listed 2026-02 and later).
4. **Fermi size, measured on the open set** (`pilot_open/pilot.json`, `funding_gap_pct_yr`).
   - Over the seven open stock pairs whose price levels match (SKHY/SKHX excluded, below), the gap (xyz − Kraken) runs
     from −4.4 to −37.9, mean −21.3%/yr. Kraken paid more on 59-92% of days.
   - On capital (two legs), half the gap is 10.6%/yr, 2.9 bp a day, if the pair is held every day and the premium does
     not widen.
   - **The decision's open analogue falls short.** The fixed book on the seven open stocks over 52 days: 0.39 bp a
     day, NW t 1.01 (p 0.157), 2x −0.19. It passes two of the four checks.
5. **What we see that others do not.** Kraken's history of these contracts (the reserved files) and xyz's, side by
   side; the lab holds both, never read together.
6. **Cheapest decisive observation.** The fixed book on the reserved names, in one run: about 250 book days on nine
   pairs that the open set did not choose.

## The open-set pilot (gate 0, seen data; run before the freeze)
`python scripts/run_stockperp_gap.py pilot experiments/stockperp_gap_v1/pilot_open` never touches `reserved/`. Its
output is committed with this file.
- **Units and cadence.**
  - Per Kraken contract, the median of (rate_usd / rate) / close is 0.999-1.002
    (`units_rate_usd_over_rate_over_close`). The relative rate is per hour as paid; `rate_usd` is USD per contract per
    hour (`experiments/kraken_carry_v1/PREREG.md:49`).
  - Both venues settled at least 20 times on at least 96% of settled days on every open pair (`cadence_share`).
- **Level.** SKHY (Kraken) against SKHX (xyz) has a median log price ratio of −1.97, a price ratio of 0.14
  (`level_log_ratio`): another instrument, although its returns pass R275's correlation guard. The other nine open
  pairs sit within ±0.2%. Hence the level check below.
- **The fixed book (short Kraken, long xyz).**
  - Open stocks: 52 days, 0.39 bp a day at 1x on full capital, NW t 1.01, 2x −0.19, 3x −0.77.
  - With gold and silver: 95 days, 0.47 bp a day, NW t 2.15, 2x +0.15, 3x −0.16.
  - Over that book's nine trades, funding added 13.01% of a slot and the price legs +0.38%
    (`trades_open_all_C1_fixed.csv`).
  - Its daily nets reverse: lag-1 autocorrelation −0.58 (stocks) and −0.56 (all). The 5-day iid t is 1.83 and 1.87.
- **R275's book (C2):** −0.07 (stocks) and +0.04 (all) bp a day. Its spread exits pay costs on short holds.
- **The gap moves over time** (`funding_gap_by_month`, open stocks, mean over pairs): −1.7%/yr in September (five
  pairs), −21.6 in October, −16.7 in November.
- **Forks taken after seeing the open set:**
  - the side (short Kraken);
  - C2 reported, not a candidate;
  - the level check (2%) and the cadence check (90%);
  - the estimator (NW lag 10, below).

  Its looks were four books on seen data and diagnostic re-runs. They are gate 0, decide nothing and are not counted
  as trials.

## Question
On the nine reserved single stocks, does a book short Kraken's perp and long trade.xyz's earn a positive net at 1x
costs, after the drift between the two marks, from March to November 2026?

## Universe (`symbols.csv`)
- **Decided** (column `decides` = yes; reserved), with Kraken's listing dates from `contracts.csv` `listed_ms`:
  - TSLA, NVDA, HOOD, GOOGL, CRCL and AAPL, listed 2026-02-06;
  - AMZN, COIN and META, listed 2026-08-05.

  Kraken `PF_<X>XUSD`, xyz `xyz:<X>` (xyz listed all nine in 2025-11/12, `data/hip3list/universe.csv`).
- **Reported (reserved):** GOLD_GLD (PF_GLDXUSD, a gold ETF token, against xyz:GOLD, which follows gold: another
  instrument), COPPER (PF_XCUUSD against xyz:COPPER) and EUR (PF_EURUSD against xyz:EUR).
- **Reported (open, seen):** the ten open pairs of the pilot.
- **Not paired** (no xyz listing in `data/hip3list/universe.csv`), all left unread:
  - MSTRX, SPYX, QQQX, US100, WTIOIL, BRENTOIL, SPCXX, OPENAIX, ANTX, OURAX, MOONSHOTX, GBP and CHF;
  - Kraken's reserved crypto (ZIG, CRO, CSPR, MNT, TREAD, USDT). CRO and MNT also sit in Gate's reserved set.

## Data
- **Kraken:**
  - `data/kraken_hist/{reserved,open}/funding/<symbol>.parquet`: t in ms, `rate` = Kraken's `relativeFundingRate`
    (`scripts/fetch_venue_history.py:196`);
  - `candles_1d` (t, close, volume). Kraken's 1d candles open at the previous close (L088); only closes are used.
- **xyz:** `data/hip3list/funding/xyz_<X>.parquet` (t, rate, hourly) and `prices/` (4 h candles: t, close, volume).
- **Cut:** every file is read with a filter t < 2026-11-16 00:00 UTC.
  - R479 (hip3carry_fwd) reads xyz from 2026-11-16; none of its rows is materialised.
  - The last xyz bar opened 2026-11-15 20:00 closes at the cut instant.
- **Window:** 2026-01-15..2026-11-15. A pair is eligible once both legs have 14 days of funding and R275's identity
  guard holds (30 days, return correlation ≥ 0.9 on 20 observations).

## Fail-closed checks and order (`scripts/run_stockperp_gap.py run`, one run)
1. The PREREG is frozen (`lab.prereg.verify`) and declares `RESERVED-VENUE-READ`.
2. Every file of every row exists and is non-empty (existence and size only).
3. The hashes of every non-reserved input in the table below match.
4. `results/.read_started` is created with an exclusive create; the runner refuses if it exists. A check that fails
   after this point leaves the lane spent and UNREADABLE.
5. The hashes of the reserved files match. Only then are rows loaded.

While loading:
- every `t` lies in [2025-01-01, cut) in ms, checked as each file is read;
- **level:** a pair whose median log(Kraken close / xyz close) over its first 20 days with both legs fresh lies
  outside ±log(1.02), or that has fewer than 20 such days, is dropped and reported. Fewer than 5 decided pairs left:
  UNREADABLE;
- **cadence:** each kept decided pair has at least 20 settlements on at least 90% of its settled days on both venues;
  otherwise UNREADABLE.

The run loads the reserved files several times (per set, after the level filter, for the sensitivity). All of that is
the one read.

## Rule (on `lab.xfund_v2`)
`lab.xfund_v2` holds fixed quantities. A day a leg did not trade credits no gain and keeps losses. A 20% move in the
price ratio is a blowout exit.
- **C1 FIXED (the batch's only candidate):**
  - short Kraken, long xyz on every kept pair from its first eligible day;
  - one slot per pair: K = kept pairs, so each leg is 1/(2K) of capital, capital being the two legs' notional at 1x;
  - no spread exit: a pair leaves only dead or blown out, and re-enters when eligible again, 14 days after its exit at
    the earliest.
- **Reported, not candidates:**
  - C2 R275: R275's book unchanged (L14d th5% K20), the side chosen by the trailing 14-day spread;
  - C1 without spikes: C1 with Kraken settlements above 20 times the pair's median |rate| set to zero.
- **Dividends cut against C1.** On an ex-date the short Kraken leg pays the dividend through funding and gains it back
  on the price drop. The long xyz leg takes the price drop, and is compensated only if xyz credits its longs (not
  known). So the book loses up to the dividend. AAPL, GOOGL, META and NVDA pay about 0.03-0.5%/yr of price (assumed),
  at most about 0.2%/yr on the book. The decision keeps the book as it is (real cash). C1 without spikes and the spike
  counts (`kraken_spikes`) are reported.
- **Cost per leg per side:** 15 / 30 / 45 bp at 1x / 2x / 3x, assumed.
  - Kraken's derivative taker fee is 5 bp (`experiments/kraken_carry_v1/PREREG.md:52`, "0.05% derivative").
  - xyz's lowest-tier taker fee is 9 bp (the reader's reading of the fee page, not a quoted line).
  - Half-spreads are not measured.

## Decision (one candidate in the batch, so alpha 0.05 one-sided under GATES' Bonferroni; R391's batch rule)
C1 on the kept decided pairs:
- **Estimator, fixed before the read:** the Newey-West t with lag 10 (Bartlett) of the 1x daily net, normal p, as R391.
  The daily nets reverse (open-set lag-1 autocorrelation −0.58); Newey-West takes that into account. The iid t of
  5-day sums is reported beside it, never decides.
- **UNREADABLE:** fewer than 60 book days (from the first day a pair is held), fewer than 5 kept pairs, or a failed
  cadence check.
- **PASS:** all four of:
  1. the one-sided p ≤ 0.05;
  2. the 2x mean daily net > 0;
  3. the trimmed mean of the 1x daily net, top and bottom 10 days removed (GATES), > 0;
  4. the leave-two-out mean > 0: the 1x mean with the net of the two pairs that added most removed from the sum, over
     the same days.
- **FAIL:** otherwise.

**What a PASS earns:**
- a frozen forward paper lane (new id) at measured costs, labelled API (two venues, hourly funding);
- a row in the strategy book.

No money: access comes first (Kraken's xStocks perps and the EEA), then `lab.gate.go_real()`.

**Reported, not decided:**
- per pair: each venue's mean funding, the gap (%/yr), and the share of days Kraken pays more;
- the gap by month;
- the contrast (the stocks' mean gap minus EUR's);
- level ratios and dropped pairs; cadence; spikes;
- C2 and C1 without spikes;
- the reserved book with gold, copper and EUR; the open set;
- the block-bootstrap p, the 10% trimmed mean, the 5-day t and the lag-1 autocorrelation;
- by month; 3x; drawdown; capital in use and the net on it; unobserved pair-days; round trips per pair;
- the yield in bp a day and € a day on 2,000 €, beside cash (1.13 bp) and the stake's break-even (1.52 bp).

## Predictions, written before the read
- **Gap (xyz − Kraken), mean over kept decided pairs:** between −30 and −5%/yr. The open set gives −21.3. Mega caps
  may draw more arbitrage, and the open gap was only −1.7 in September.
- **Contrast:** EUR's gap is above the stocks' mean gap (Kraken's FX longs carry less leverage demand).
- **C1's 1x mean:** 0.3-1.2 bp a day on full capital. Capital in use is about 0.76: six pairs from about early March
  and three from about early September, of nine slots.
- **Break-even.** One round trip per pair is 4 × 15 bp of a leg, so 30 bp of capital per pair over K pairs: about
  0.12 bp a day at 1x over 250 days, more with blowout re-entries (reported). At 2x the gross needed is about 0.25 bp
  a day.
- **Power, by simulation.**
  - **Method:** the open stocks' daily nets per unit of capital in use are resampled in circular blocks of 10 days to
    250 days, then scaled by 0.76, under three effects.
  - **Checks:** NW t ≥ 1.645; mean less 0.12 bp > 0 for 2x; trimmed > 0; leave-two-out taken as 0.67 × the mean > 0;
    4,000 draws.
  - **P(all four):**

    | Effect | P(all four) |
    |---|---|
    | The open level (0.62 bp a day) | 0.74 |
    | Half of it | 0.31 |
    | Zero | 0.04 |

    The zero row is the test's size, near alpha.
  - On the open set with gold and silver the same three give 0.98, 0.62 and 0.06.
- **Forecasts (`registry/forecasts.csv`).**
  - The weights over the effect are 0.35 (the open level holds on the reserved names), 0.25 (half) and 0.40 (none:
    an autumn regime, or mega caps arbitraged).
  - **P(C1 PASS) = 0.35 × 0.74 + 0.25 × 0.31 + 0.40 × 0.04 ≈ 0.35.**
  - The family is carry_tradfi (`scripts/base_rates.py --family carry_tradfi`: pass rate 0.33, Laplace over 7
    decided). Its implied prior is (0.33 − 0.05)/(0.74 − 0.05) ≈ 0.41 at this power, so the weights sit near the
    family.
  - P(gap in [−30, −5]) = 0.55. P(EUR's gap above the stocks' mean) = 0.75.

## Pre-mortem: it failed because…
1. **The autumn regime.** Kraken's stock longs paid little from March to August; the gap is small and the book earns
   less than costs. This is what the read measures; nothing to fix.
2. **The premium widened while held.** The short Kraken leg lost on price what it earned in funding. Reported: the
   funding share and price legs by pair.
3. **Mega caps are arbitraged.** TSLA, NVDA and AAPL carry deep books on both venues, and their premium sits near
   xyz's. Reported per pair; leave-two-out guards against one or two names carrying it.
4. **Kraken quotes an xStock at a different unit,** and the level check drops pairs: UNREADABLE below 5. A constant
   ratio would not matter to fixed-notional returns, but the check cannot tell a unit from another instrument.
5. **A rule changed mid-window** (Kraken's clamp, an interest term, xyz's c): a break in one month. Reported by month.

## Trials
One decided (C1). Program trials before: 9,785,838 (`lab.registry.program_trials('registry/rounds.csv')`,
2026-12-07); after: 9,785,839. The open-set looks above are gate 0 and are not counted.

## Order
1. This file frozen (`lab.prereg.freeze`), then committed and pushed with:
   - `RESERVED.md`, `spec.toml`, `symbols.csv`, `pilot_open/`;
   - the runner and its test;
   - `docs/GATES.md`, which gains Kraken's sample and this batch.
2. A REGISTERED registry row and the three forecasts.
3. `python scripts/run_stockperp_gap.py run`, once.
4. FINDINGS with 1x/2x/3x, by month and the yield per day; a critic reads it before the owner.

## Inputs (sha256 of the bytes; checked by the runner)
| Path | sha256 |
|---|---|
| `scripts/run_stockperp_gap.py` | 668fee97d5a82ff8b7010bcb4b74582ac5eaa38126d87eebef97da6557f44189 |
| `tests/test_run_stockperp_gap.py` | ed96bdf068f884f5e481e1fb8d661f0257c5620ae6ca992cff2b92ee13d734b3 |
| `lab/xfund.py` | d34e99a05241899543feacc4f443a0115dfd779c61f134b9880e241101dafe1d |
| `lab/xfund_v2.py` | fa85ef56885a1d6736dd92e73f8bce44e97ce9ee001739526caef86ae1ba62cd |
| `lab/stats.py` | bc323ae56d57077dcace41ea9e0af02dfc03c0d954cf7eb736979350a537ca34 |
| `lab/prereg.py` | 3574d23d3218e86f32305e670c492091bc2d6aa65d2e8a72675be3971b66c508 |
| `scripts/fetch_venue_history.py` | 2577859c628e406c5a5eb70f64cff030d73561844d8b35b485a6aa20e3e24c4d |
| `experiments/stockperp_gap_v1/spec.toml` | 1c638b099583c3be794aa01b971a4ae78e21bf0fa6022b51de09890ac8fcdba3 |
| `experiments/stockperp_gap_v1/symbols.csv` | 59868b1acf7b40dd785f1d4de101d73fe5e2628f622cb1cc093e55b8b61178ff |
| `experiments/stockperp_gap_v1/RESERVED.md` | f16765faf2ce976cbde0536937ab6ab9811eefed5604938b044c3564502f9eea |
| `experiments/stockperp_gap_v1/pilot_open/pilot.json` | e225655b44ebe1051fa0d1ec6f57b64d5740a69c9d0dc1e99617051bcf4f1dca |
| `experiments/stockperp_gap_v1/pilot_open/pilot_daily.csv` | 8919f9ae2f174152ea899cb7e82fc702629445ff96094c7c84066a0a3b569024 |
| `experiments/stockperp_gap_v1/pilot_open/trades_open_all_C1_fixed.csv` | 5738d578351515afc38fedb1d4073d15469e70c1b6668454a81337337c44d42c |
| `experiments/stockperp_gap_v1/pilot_open/trades_open_all_C2_r275.csv` | 84a1a085813952cb0b7d3fd3d8d7ea63984284de6f4cf3c0b77abaa663b9f89c |
| `experiments/stockperp_gap_v1/pilot_open/trades_open_stocks_C1_fixed.csv` | 10a1d00cb878969b3a595dab326288dfbb8da50bf65b9fdcd97867c4e3652c39 |
| `experiments/stockperp_gap_v1/pilot_open/trades_open_stocks_C2_r275.csv` | e868d265f22dcf174f2cfff27b4bee2935b9440a82161299117606fadf62e5f2 |
| `docs/GATES.md` | aad7b27c4c0e39f02c6869233d9066220229812df15a563cc391ac00ed7eddf6 |
| `data/kraken_hist/contracts.csv` | 380cba59a89dbf0503f4c2a2f10f31761241635dfe613fe54b0138aa735adbdf |
| `data/kraken_hist/manifest.json` | 2ebac730e81d5acaccd21a9cd50985f35b618c31a2cdecf1779a0703e42cf453 |
| `data/hip3list/manifest.json` | 44207eb8ed108417cbdc2dcfc2adc900c66742ea5b9e5f89d423716fd44ffc3c |
| `data/hip3list/universe.csv` | 35ce7a4522088756ba1671e7e3eb6d0e2aa3fa27992f7834b1eab7c6dd9c0fe9 |
| `data/kraken_hist/reserved/funding/PF_TSLAXUSD.parquet` | da0893cdf50ee24c4dbc768277c73aabb4ef988c472f8e7f39231e35da999034 |
| `data/kraken_hist/reserved/candles_1d/PF_TSLAXUSD.parquet` | cb180edf6763646b95613a891c4b05fc4bf5377f37b95b6fea8dfa075ec35546 |
| `data/hip3list/funding/xyz_TSLA.parquet` | cb7681355e95f528e6daf6aa524066a7373023c3c24741b6d4cd28520851aba2 |
| `data/hip3list/prices/xyz_TSLA.parquet` | 121414ba32182a8e3ecfeb159f6188fce8270256ee54118b2dc2b23366c4c0bc |
| `data/kraken_hist/reserved/funding/PF_NVDAXUSD.parquet` | add98172e17e9f1849de90feda1b9d331760a001480f9715297d9bf7baf59afd |
| `data/kraken_hist/reserved/candles_1d/PF_NVDAXUSD.parquet` | 6517dfb5b020ff74a6d39d867a35516ff8b1fd2b8fbf92393a490a190e37f140 |
| `data/hip3list/funding/xyz_NVDA.parquet` | 8626e7f56c014ccaa2a3280e4a757b993142604bfd491d9a2d4e6ee72170c207 |
| `data/hip3list/prices/xyz_NVDA.parquet` | 7a7f1d45f57ed6fb98a1ed435ee6de13e007c9692d7193d7694cb79fbbfe19a2 |
| `data/kraken_hist/reserved/funding/PF_HOODXUSD.parquet` | 0bd1dbcb43b859d1ea42431a7155861da36d0c85d231f2dd52c358fbba638996 |
| `data/kraken_hist/reserved/candles_1d/PF_HOODXUSD.parquet` | 449ffe785093f9caadc25d1bf69c747bc4093eaaed6ce1511688aa98299d0bb0 |
| `data/hip3list/funding/xyz_HOOD.parquet` | 3e638b64503ff63ab2b45a65946ac282feb7a253e2ca4634e714ffd019ce6402 |
| `data/hip3list/prices/xyz_HOOD.parquet` | 6ceb6827b148671dad709d5fe727e0f372b14d513b3defb1824acd4c6ce58d0c |
| `data/kraken_hist/reserved/funding/PF_GOOGLXUSD.parquet` | 0eec3f1ff0005cb340317dd6db77ae42dce4c57ff1f0b1500b7fbec0a07efa5d |
| `data/kraken_hist/reserved/candles_1d/PF_GOOGLXUSD.parquet` | e5ab5cd78fd59b336af6f8bd3e3ec8a625bed00b73bba97ad8048816c0680b37 |
| `data/hip3list/funding/xyz_GOOGL.parquet` | a4b634803d4ae244b8f9d5502dfbc79aadf154c5010cb97368b04405f11139d7 |
| `data/hip3list/prices/xyz_GOOGL.parquet` | cf556652e7ee1beb5486c2951707582512901bb6b436127efffa3354b3fdb7d3 |
| `data/kraken_hist/reserved/funding/PF_CRCLXUSD.parquet` | 31d21d8340b6881455be1fc2349cb8d5bb62c5174b2bbcd98944d5a5504f1854 |
| `data/kraken_hist/reserved/candles_1d/PF_CRCLXUSD.parquet` | 3d19a12ad26db94c1db70c2c623aa9d168ec4b94665b3e462c35103e6177a5d7 |
| `data/hip3list/funding/xyz_CRCL.parquet` | 6fa614bcd6913497f72768e9f8d5a708f7531f83b3d5b6e4f9cb5af0e3fef820 |
| `data/hip3list/prices/xyz_CRCL.parquet` | 40be7ed9fed8f61797e1d8d6bc068d6348dd30c6260383859f555f340194776b |
| `data/kraken_hist/reserved/funding/PF_AAPLXUSD.parquet` | 37fe734af7736b350c02e91bd81df409cb961793aa03da87e69277ad0fe44ed5 |
| `data/kraken_hist/reserved/candles_1d/PF_AAPLXUSD.parquet` | 86dfb1a7ff51db466dc7fd4e28c3dbe14743a02302faa102fd42e9219e2c3912 |
| `data/hip3list/funding/xyz_AAPL.parquet` | 2960bf51a4fdc475b19f6461c241dc34e7b2643858d0a8bb80213ebbda7613ac |
| `data/hip3list/prices/xyz_AAPL.parquet` | 3c181c5c7c89a24ffc4d3a889063149e0cbb897f9eab56bb2cb15d79862f0f97 |
| `data/kraken_hist/reserved/funding/PF_AMZNXUSD.parquet` | 1d7ef4584406925b8c46fbb988eb82e9adfc8235ef717228b0a2768b78b1c73a |
| `data/kraken_hist/reserved/candles_1d/PF_AMZNXUSD.parquet` | f1c0596b3e9a325efa4907927ef3188a6be86cc31779fe2ce0047b3357ff5ab2 |
| `data/hip3list/funding/xyz_AMZN.parquet` | ac93c915b397221fc6f8a7ede550e063a8aa4bc48537613be122f94d1d3043ee |
| `data/hip3list/prices/xyz_AMZN.parquet` | 7275ea62e5f60da3184e4181db119543b85c41e01f63c7d7ed5628ca4320ef5b |
| `data/kraken_hist/reserved/funding/PF_COINXUSD.parquet` | 66a52631c3c6b7c202f4369131c002f015a9ca2868ac3dc5e1759ceb9fa7027f |
| `data/kraken_hist/reserved/candles_1d/PF_COINXUSD.parquet` | 2737fd6262491e69e742ee6afefe364425044fa1a330f9356fe695de893ece24 |
| `data/hip3list/funding/xyz_COIN.parquet` | 2f6266795f4c59db80ac5d0dfdf6b32685871d58cd043c50e07ace3c880c2638 |
| `data/hip3list/prices/xyz_COIN.parquet` | 06638dd36e82f66aa5bc267fc8cb19621ed963f5465260f5b4bf31fc71af28bc |
| `data/kraken_hist/reserved/funding/PF_METAXUSD.parquet` | ad018667f3b34c8e4f805054e950a60dd7eb961d530e83d929effc98e4204594 |
| `data/kraken_hist/reserved/candles_1d/PF_METAXUSD.parquet` | 9829bf41f3cb5b2a7418707431b33dee799b1a7f5c2bcd4c94dd532059d45bcc |
| `data/hip3list/funding/xyz_META.parquet` | d446665bff65cec36fa9cc6ea2fdb89913adb5b30cc68c097fa0252152a23a9e |
| `data/hip3list/prices/xyz_META.parquet` | 7a72d44b696afa62db7672cb62f3148361a786af0c3d8439565b8f03d3f5f438 |
| `data/kraken_hist/reserved/funding/PF_GLDXUSD.parquet` | 1d65ede6b82a8c47fa3e3ce326114693fc8e66815789dcb004e2a0136a95ead0 |
| `data/kraken_hist/reserved/candles_1d/PF_GLDXUSD.parquet` | f5563ff095f4e9004326a0ca30970e93bdf53292f4dfc813c074b802f3540f85 |
| `data/hip3list/funding/xyz_GOLD.parquet` | 2d2d47eba4f9b515ac90fe4a8697ef2f496f11a04ca5cfdfc5a3cbf6942f7028 |
| `data/hip3list/prices/xyz_GOLD.parquet` | b1d1bf780849965902d66db230ed86f2a57de56334c8956588004a8ead040251 |
| `data/kraken_hist/reserved/funding/PF_XCUUSD.parquet` | e4f8d1ff4687a946b2393261a6e4e781c6b2d10b3f62736aef8ebe78549bfeaa |
| `data/kraken_hist/reserved/candles_1d/PF_XCUUSD.parquet` | 61dd7a273b563155b8b8a67ab74ea7909c3e5dd0e07bde6757c97ed387dfc986 |
| `data/hip3list/funding/xyz_COPPER.parquet` | ebd078df1a8376adf6903f743edfa816fdb2d7ee3557f7958223ec02692fb05f |
| `data/hip3list/prices/xyz_COPPER.parquet` | b2aba287cba2921045a64e5f8176ed210ee3fd9b4f8ebfbb652f16bef40543fa |
| `data/kraken_hist/reserved/funding/PF_EURUSD.parquet` | 8ced6eaf3594ae7dd35d0aa98a7453cf27c04e5ba1f5c700f3903c0b56fed7ea |
| `data/kraken_hist/reserved/candles_1d/PF_EURUSD.parquet` | 02a0aa82ed032feb0d54f6a913dbd05e0f8addf18c98523fc0648a7cf4b9c49b |
| `data/hip3list/funding/xyz_EUR.parquet` | 4c7e32176903070e608195c253bafa7a9d2870c382b0cb1dcb6579de255aa56a |
| `data/hip3list/prices/xyz_EUR.parquet` | 7a9519e3478667a73b301f13ab49f750174cd9dc4d0668afea9130e074648e06 |
| `data/kraken_hist/open/funding/PF_XAUUSD.parquet` | 2f31fd855c34e7c4477ed649390338177d0074be90915c6a99e377e8b766d082 |
| `data/kraken_hist/open/candles_1d/PF_XAUUSD.parquet` | ef8913f22a89b9b8934aca6890b6e9a386fd471de92b965c6ae0d6cf71e47a20 |
| `data/kraken_hist/open/funding/PF_XAGUSD.parquet` | edd6af7757af1ab42e0b851f86a923ee3982771304f7eb13436cde83f19a30f5 |
| `data/kraken_hist/open/candles_1d/PF_XAGUSD.parquet` | ac59b9dc677184e45ca0d8756c65d6e1bb77cd29cf7c1789cea040067e887041 |
| `data/hip3list/funding/xyz_SILVER.parquet` | 0a05841b2ae90a104b79e9c166736b79dedb851d0b8349012c639d9242ca52d1 |
| `data/hip3list/prices/xyz_SILVER.parquet` | 1d72efe8d610166e46631ece405613b57a6fcc882f4848f72e857ff8912a60b5 |
| `data/kraken_hist/open/funding/PF_NBISUSD.parquet` | 474110a551548fae9884e382fbbd3f429e48d0fc27b72784e5e68628487f5f98 |
| `data/kraken_hist/open/candles_1d/PF_NBISUSD.parquet` | 3b5d95515579092e2bcca3b97688c15c38c15a2d6f0b48359aa566f20838c21a |
| `data/hip3list/funding/xyz_NBIS.parquet` | 202b82bf2759ea6b020c21714eddffd3e75b873b28a9624a964ca2024c94c56a |
| `data/hip3list/prices/xyz_NBIS.parquet` | 5da0ab2b9e2d43fd3c1f1a47948d612055cef9359c86e40388651aee1f7d485a |
| `data/kraken_hist/open/funding/PF_SKHYUSD.parquet` | 6aaa4a6959f7a59f1d789947e86f462dbe8bf95823034c9c43b825d7f0f19860 |
| `data/kraken_hist/open/candles_1d/PF_SKHYUSD.parquet` | ccd119257835abc95f66ae44dacbed16584ef84a30af644ac8179b0465596152 |
| `data/hip3list/funding/xyz_SKHX.parquet` | 794efc8ee8fb69df9b5f4e393b48a51e5f477e9b67c75a189f0c429726e7b0a4 |
| `data/hip3list/prices/xyz_SKHX.parquet` | 64336acdde6ea2a10db90dcf46305cf3edb9e9c13b53aef0d6198756495d19d8 |
| `data/kraken_hist/open/funding/PF_SNDKUSD.parquet` | e78f70dead7a7a1777be8bae8ba014d204eb65578722120b3589c4396078e234 |
| `data/kraken_hist/open/candles_1d/PF_SNDKUSD.parquet` | 6099315c24a56bf99ce5f1213a3c1fcc6a33e959b7dedfdb272dfb0a3676d62a |
| `data/hip3list/funding/xyz_SNDK.parquet` | 299e43aa5d1fdbb57b410adca0d67f83b2d6b5da0efc4c6c20b903acacfedd02 |
| `data/hip3list/prices/xyz_SNDK.parquet` | 1606ba5348dabb45ab00b9983619be9d2841702b3f847be9ff6ef5a784662b36 |
| `data/kraken_hist/open/funding/PF_INTCUSD.parquet` | 02fd1a86dfc801a9a341fb8e505e8dd19522a76292b99a388d2f659e71935057 |
| `data/kraken_hist/open/candles_1d/PF_INTCUSD.parquet` | 3ce90f4b8011a06f2d86407ba486460525a5db81bbcc93f7a4877c573977ac8c |
| `data/hip3list/funding/xyz_INTC.parquet` | e21cdcfdb098f604524e4dcef43d8ab7ae3a8d32911493d69c3ea920baedb5f9 |
| `data/hip3list/prices/xyz_INTC.parquet` | 058af32b317b599b316e2e2ab578dfbe8d9c5195fdeebdab23823f59ddf2e1e4 |
| `data/kraken_hist/open/funding/PF_MUUSD.parquet` | b4f437f911c5abdc537d03cd80e80f913897ed2fd82ca40234efa50cd0e9c10f |
| `data/kraken_hist/open/candles_1d/PF_MUUSD.parquet` | 867fde786894dfe668c269a23cf01eb27a7289fc59319943f07e033deebd3b81 |
| `data/hip3list/funding/xyz_MU.parquet` | e8488748765586f904aa23f14b7a2b76ed0f8dd269a815f8e8752e6c1d665d61 |
| `data/hip3list/prices/xyz_MU.parquet` | c5a4db022eb019c7c9fee2c65bc20e60b62dced6024d5b0f893bd9c2a7ed14e3 |
| `data/kraken_hist/open/funding/PF_EWYUSD.parquet` | bd3dff1de290458761c74b60f2f6eaa6609b4d1ef015196865a2d0ce8747567c |
| `data/kraken_hist/open/candles_1d/PF_EWYUSD.parquet` | f906a999d013b38a65a3e34c1a43fdb25c21d210159f9d352b21c1a3d7163c5e |
| `data/hip3list/funding/xyz_EWY.parquet` | d818e4876863b7ca8d5415528309888a2614dc7648fea30f99eb58e53a967e80 |
| `data/hip3list/prices/xyz_EWY.parquet` | 6769607e4341cd17c8e2239add73e0943c0293f79f3d94a62268da0eceb6ec2c |
| `data/kraken_hist/open/funding/PF_AMDUSD.parquet` | afb20784be6d468cfc1e6dd02b09fbaae398c0f5638af3956976d16af5f999f3 |
| `data/kraken_hist/open/candles_1d/PF_AMDUSD.parquet` | 18a17a43485a26ecb10e05c96cfd5077c7d12b8a10e1811d130f8bb9a260b7f3 |
| `data/hip3list/funding/xyz_AMD.parquet` | e9b77586f9ce73cb7b360af8db851c59a48618c1a5947c757e686e5d727856a1 |
| `data/hip3list/prices/xyz_AMD.parquet` | a1e1562b6e396c025f4f7ade7e88c6101371c5e57cac285da94c2f084dd7e775 |
| `data/kraken_hist/open/funding/PF_PLTRUSD.parquet` | 700a4d157399e64ad24f32108403602c9bdc868a39a3a53405f96fbd15714565 |
| `data/kraken_hist/open/candles_1d/PF_PLTRUSD.parquet` | 00c05b8d05285ed61a346c4089274d676e9abd95538f2a1f7958cb7a595b44e1 |
| `data/hip3list/funding/xyz_PLTR.parquet` | da77bf51d051ae2f95c85ff48c2afed1d2c7bee386c8edbcbd5b22eb2d981883 |
| `data/hip3list/prices/xyz_PLTR.parquet` | ff6ed72dea7e64f4ac4d2becc99f84147b833d61cc8f0be47752f3c2cac47af0 |
