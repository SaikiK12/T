# Funding math: each venue's formula, the design-gap map, why R510 pays, and collateral yield (FUNDMATH, 2026-12-22)

**Scope.** This is descriptive work with 0 trials. It registers no round and freezes nothing. The historical panel is
cut before 2026-10-22 00:00 UTC, the first day of the earliest forward carry window (R278 and R279). No later day was
read. For R510 and R527 I use only what their FINDINGS publish.

- Code: `lab/funding_math.py` (pure functions, no I/O).
- Tests: `tests/test_funding_math.py` (21 tests, all passing).
- Scripts: `scripts/fetch_funding_kat.py` and `scripts/funding_gap_map.py`.
- Outputs: the CSV files in `docs/reviews/funding_math_20261222/`.
- New data: `data/a_funding_kat_20261222/` (5.6 MB, provenance `docs/provenance/a_funding_kat_20261222.json`).

## Short answer
1. **The design gap is one term.** On interest-type venues, funding is `P + clamp(0.01% − P, ±0.05%)` per 8 h. That
   is exactly 0.01% while the premium P stays between −0.04% and +0.06%. Kraken, Deribit, Bitfinex and dYdX's cross
   markets have no interest term. So at zero premium, a short on an interest-type venue against a long on a zero-type
   venue collects **3 bp a day per unit of notional** (1.5 bp a day of a two-leg stake at 1x).
2. **The gap moves with the premium, and on Kraken + Hyperliquid it changes sign.** Suppose both venues see the same
   premium P (8 h basis). Then long Kraken / short Hyperliquid earns `3 × clamp(0.01% − P, ±0.05%)` a day:
   - +3 bp at P = 0;
   - 0 at P = +0.01%;
   - +15 bp at P ≤ −0.04%;
   - −15 bp at P ≥ +0.06%.

   R510's direction therefore pays in flat or discount markets. In a premium regime the opposite direction pays.
3. **Bitfinex + Binance is one-sided.** Their dead bands are the same width, shifted by 0.01%. The differential is
   +3 bp a day inside the band and exactly 0 outside it, so it is never negative at a common premium.
4. **Realized history (equal weight over coin-days, cut 2026-10-21).**
   - Kraken → Hyperliquid averages +0.35 bp a day: structural +3.00, premium-driven −2.65. The median is +2.60, and
     65% of coin-days are positive.
   - The structural part is real, but premium differences on a minority of coins erase most of the unconditional
     mean.
   - R510's selection on persistent spreads is what turns this into 4.72 bp a day of stake. I estimate the structural
     share of that at about 29% (19 of 20 pairs long Kraken).
   - The same 14-day selection on the history gives 8.35 bp a day per unit of notional before costs, 14% of it
     structural (§3c).
   - Bitfinex + Binance (R524) is the exception: 74% of its selected differential is structural.
5. **Collateral yield is the larger lever, and it is not a statistical question.**
   - At 1x, a two-leg book earns half of each venue's collateral APY on the whole stake. That yield does not grow
     with leverage.
   - On Kraken EEA, Earn balances count as futures collateral in the Unified Wallet (fetched). With USDG at up to
     6.15% APY (Fixed Rate; whether locked balances count as collateral is not stated), the Kraken half alone adds up
     to 0.84 bp a day of stake.
   - On Hyperliquid, supplied USDC earns the borrow rate under portfolio margin. Whether that balance still backs
     perps was not verified.
6. **The pooled forward lane is left as a written proposal.**
   - At the expected decayed level (0.67 bp a day over cash), its anytime-valid read would need 660 to 934 days.
   - Two of its three data paths (R520, R524) have failing forward tests according to the OPS unit.

## 1. The formulas
Each formula was fetched on 2026-12-22. "Snippet" means the page refused web_fetch (HTTP 403) or rendered only by
JavaScript, so the text comes from the search engine's copy of the official page. The URLs are in the docstring of
`lab/funding_math.py`. A positive rate means longs pay shorts on every venue.

| Venue | Premium index | Interest term | Clamp / cap | Interval and settlement | Notional paid on |
|---|---|---|---|---|---|
| **Hyperliquid main dex** | impact-spread vs oracle, 5 s samples, averaged over the hour | **0.01% per 8 h** (11.6% APR to shorts, compounded) | `P + clamp(I − P, ±0.05%)` on the 8 h basis, **±0.03% before 2023-12-11 23:00 UTC** (measured, §2); cap 0.5%/h | hourly, at 1/8 of the 8 h rate | oracle notional, not mark |
| **Hyperliquid HIP-3** | impact mid by default (formula "m"), or impact-spread ("s"), per asset | set by the deployer, −1%..+1% per 8 h; default not documented | clamp 0..1% per 8 h (default 0.03%); multiplier 0..10; cap 0.5%/h | hourly | oracle notional |
| **Kraken (PF_)** | impact mid vs the real-time index, 60 minutely values; **mean of the middle 30** | **none**, and no dead band | ±0.5%/h (±0.25%/h until 2026-06-02; some contracts wider, e.g. DEXE at 2%) | rate computed over hour H, paid continuously over H+1, settled hourly | absolute rate = relative rate × index at calculation; payout = contracts × absolute × time held |
| **Binance USD-M** (snippet) | impact-spread vs index; minute values weighted 1..n over the interval | 0.03%/day × N/24 per interval (0 on BNBUSDT and ETHBTC) | `P + clamp(I_N − P, ±0.05%)`, then the contract's cap/floor; TradFi form divides the 8 h core by 8/N | 8 h default, 4 h and 1 h on some contracts | mark |
| **OKX** (updated 2026-10-28) | impact-spread (impact value 200 × max leverage), minute values weighted 1..n | 0.01% (fixed) | `clamp([P + clamp(I − P, ±0.05%)] / (8/N), floor, cap)`; uses the rate computed the minute before | N ∈ {1, 2, 4, 8} h | — |
| **Bybit** | impact-spread, N-hour TWAP per minute (snippet) | 0.01% per 8 h | `clamp([P + clamp(I − P, ±0.05%)] × N/8, lower, upper)` from the 2026-11-24..12-01 rollout; before it, not rescaled | per contract | — |
| **Bitget** | impact-spread (200 USDT × max leverage); 5 s sampling since 2026-07 (academy) | 0.01% (0 for metals) | `clamp([P + clamp(I − P, ±0.05%)] / (8/N), min, max)` | 8 h default, 2 or 4 h on some contracts | — |
| **Gate** (snippet, 403) | minute values weighted 1..n | 0.01% per 8 h ("interest differential") | `P + clamp(0.01% − P, ±0.05%)`; interval scaling taken from Gate's perp-DEX page | 8 h default | — |
| **KuCoin** | until 2026-07-24 on most contracts: MA of (mid − index)/index + interest, **no dead band**; then impact-spread with a dead band | 0.01% | old: `clamp(MA[mid premium + I], floor, cap)`; from 2026-07-24 all contracts: `clamp([P + clamp(I − P, ±0.05%)] / (8/N), …)` | per contract | — |
| **MEXC** | **not published** on its funding page | not published | not published; the panel prints the 0.01% floor in 54.9% of settlements, the floor-form signature | 8 h default (00/08/16 UTC) | fair price |
| **Lighter** | impact-spread vs index, one random time per minute, 60 a hour | 0.01% (0.0032% on many RWA markets, 0 on FX, US10Y, STRC) | `clamp(P·m + clamp(I − P·m, ±0.05%·m), ±4%) / 8`, multiplier m: 1 crypto, ½ RWA, 1/100 pre-IPO | hourly | index notional |
| **dYdX v4** | impact-spread vs index; 1-minute samples (median of proposers' votes), mean of 60 | **0 on cross markets**; 0.125 bp/h on isolated markets (vote 220) | `P/8 + I` with no dead band; 8 h cap 600% × (IMF − MMF), e.g. 12% for BTC | hourly | — |
| **Deribit** | (mark − index)/index, continuous | **none** | dead band: `max(0.025%, PR) + min(−0.025%, PR)`; cap ±0.5% BTC, ±1% ETH per 8 h, per-instrument caps otherwise | continuous accrual, rate × size × Δt/8 h | — |
| **Aster** | impact-spread, 5 s; weighted 1..n (simple mean on 1 h contracts) | 0.01% (0 on BNBUSDT) | `[P + clamp(I − P, ±0.05%)] / (8/N)`; intervals change without notice | 8 h default | mark |
| **Paradex** | weighted median of six venues' impact premiums over spot | 0.01% per 8 h baseline | `clip(m × (PR + clip(I − PR, ±0.05%)), ±max)`, max 2% BTC/ETH/SOL, 5% others; published rate = EWMA, half-life 30 min | continuous, 1 s funding index | spot oracle / USDC |
| **Bitfinex** (official blog) | average perp-spot gap over 8 h | **none** | dead band ±0.05%: zero inside it, the gap minus 0.05% outside | 8 h | — |

**Interest-type at zero premium (3 bp a day to shorts):**
- Binance, OKX, Bybit, Bitget, Gate, KuCoin, MEXC (empirically), Aster, Lighter (crypto markets);
- the Hyperliquid main dex;
- Paradex;
- dYdX isolated markets.

**Zero-type (0 at zero premium):**
- Kraken, Deribit, Bitfinex and dYdX cross markets;
- Binance BNBUSDT and ETHBTC, and Aster BNBUSDT;
- HIP-3 assets whose deployer sets the interest to 0.

**Not checked:** Bybit's help page (snippet only), Gate's CEX page in full (403), and MEXC's formula (not published).
Also not checked are the per-contract caps beyond those named, and the date of every historical formula change
(OKX's and Binance's older forms are not encoded).

## 2. Known-answer tests: does each formula return the venue's own number?
| Venue | Venue inputs | Result |
|---|---|---|
| **Hyperliquid** | `fundingHistory` publishes each hour's average premium next to the settled rate: 13,972 rows over 6 coins and 5 windows (2023-11 .. 2026-06) | **All 13,972 reproduce within 6e-11**, the venue's 10-decimal rounding. This holds only with the inner clamp at **±0.03% until 2023-12-11 22:00 UTC and ±0.05% from 23:00 on**. On the 3,000 BTC hours of 2023-11-20 .. 2024-03-24 the switch is sharp. The docs give only 0.05%. |
| **Binance** | `premiumIndexKlines` 1 m (data.binance.vision) for BTC, ETH and DOGE on 6 days from 2021 to 2026 (18 settlements each); settled rates from `data/allvenue_funding` | Every settlement whose reconstructed premium sits inside the band (with a 0.5 bp margin) prints exactly 0.01000000. Out-of-band settlements are close but not exact. With the 1 m OHLC mean as the minute premium, the median error is 0.04 bp per 8 h (90th percentile 0.09 BTC, 0.25 ETH, 0.43 DOGE). One settlement is far off: 2021-05-19 16:00, the crash, misses by 0.42 bp on BTC, 27.7 bp on ETH and 7.9 bp on DOGE. Either the proxy fails in that hour or a cap applied; not resolved. Binance does not publish its 5 s samples, so exactness cannot be tested out of band. |
| **Kraken** | `historicalfundingrates` (relative and absolute) for 4 PF_ contracts; charts v1 `mark` and `spot` 1 m on 3 days | Timing confirmed: the rate stamped H+1 matches the premium of hour H better than lags 0 or 2 on all three coins. No interest offset (intercept below 2e-6 against the 1.25e-5 a floor would add). The absolute rate divided by the relative rate equals the spot index to a median 0.2 bp. **The level is not reproduced:** the mark-price proxy gives slope 0.38-0.51 and correlation 0.85-0.92. Kraken's impact mid is not public, and its mark is an EMA with a 1% cap, so this proxy is not the venue's input. The page's six worked examples are reproduced exactly (`HandComputed.test_kraken_doc_examples`). |
| Others | the venues' own worked examples (OKX, Lighter, Paradex, Bitfinex, HL) and hand-computed cases | exact (`HandComputed`) |

**Second source.** The Hyperliquid rates fetched now equal the panel's stored rates for the same BTC and ETH hours:
1,996 rows each, maximum difference 0.

**Empirical form, from the panel's settlements (`pins.csv`).** The table gives the share of settlements printed
exactly at the floor (1.25e-5 an hour equivalent).

| Venue | Share at the floor |
|---|---|
| Binance | 58.7% |
| OKX | 35.9% |
| OKX X-perps | 94.1% |
| Bitget | 66.5% |
| Gate | 64.6% |
| MEXC | 54.9% |
| KuCoin | 22.7% (the old linear form) |
| Hyperliquid | 47.5% (by year: 18.1% in 2023, 59.1%, 55.3%, 39.3% in 2026) |
| Kraken | 0.0001% (median print −2.06 bp a day) |
| Deribit | 0.0001%, with 7.4% exact zeros |
| Bitfinex | 0, with 64.6% exact zeros |
| dYdX | 10.6% (the isolated markets), with 57.4% exact zeros |

Lighter prints 0% at 1.25e-5 but 50.9% at exactly 1.2e-5, and every Lighter value sits on a 1e-6 grid.
- **The venue pays the rounded rate.** The API's `fundings` rows give the rate as a 4-decimal percent string, plus a
  `value` (the payment per unit of base) with 8 decimals.
- On BTC at 2026-06-01 03:00 UTC, `value` 0.885474 over Kraken's BTC index 73,709 gives 1.2013e-5, at a published
  0.0012%. The four neighbouring hours agree to about 0.13%.
- So Lighter's floor pays 2.88 bp a day, not the documented 3.0, and the panel stores what is paid. This is not a lab
  bug. `lab.funding_math.lighter_paid_rate` encodes the grid.
- Truncation versus round-half-even is not determined: one floor observation cannot tell them apart.

## 3. The design-gap map
### 3a. The pure formula (`gap_curves.csv`)
Each cell is the differential in bp a day per unit of notional, short-leg rate minus long-leg rate. Both legs see the
same premium P, 8 h basis.

| P (bp per 8 h) | −20 | −5 | −4 | −2 | 0 | +1 | +3 | +6 | +20 |
|---|---|---|---|---|---|---|---|---|---|
| long Kraken / short HL (also Kraken/Binance, dYdX-cross/HL) | +15 | +15 | +15 | +9 | **+3** | 0 | −6 | −15 | −15 |
| long Deribit / short HL | +7.5 | +7.5 | +7.5 | +3 | **+3** | +3 | +1.5 | −7.5 | −7.5 |
| long Bitfinex / short Binance | 0 | 0 | +3 | +3 | **+3** | +3 | +3 | 0 | 0 |
| long Deribit / short Bitfinex | +7.5 | +7.5 | +4.5 | 0 | 0 | 0 | −1.5 | −7.5 | −7.5 |
| long Kraken / short Deribit | +7.5 | +7.5 | +7.5 | +6 | 0 | −3 | −7.5 | −7.5 | −7.5 |
| long Binance / short HL | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

**Reading the curves:**
- A linear venue (Kraken, dYdX cross) passes the whole premium to the other side. A floor venue absorbs up to
  ±0.05% of it.
- So linear against floor is a bet on the premium's level: +3 bp at zero premium, up to ±15 bp at the clamp.
- Venues with dead bands (Deribit ±0.025%, Bitfinex ±0.05%) absorb a band around zero. Against a floor venue of the
  same width (Bitfinex/Binance), only the 0.01% shift is left, and the differential is never negative.

### 3b. Realized, 2021-2026 panel (`gapmap.csv`, 269 pair-years)
Per unit of notional on each leg. Every coin-day carries equal weight, all days are complete, and only rows passing
the identity guard are used.

| Pair (long → short) | Coin-days | Mean bp/day | Structural | Premium-driven | Median | Days > 0 |
|---|---|---|---|---|---|---|
| **Kraken → Hyperliquid** (2025-12-17 .. 2026-10-21) | 27,481 | **+0.35** | +3.00 | −2.65 | +2.60 | 65% |
| Kraken → Lighter | 21,566 | +1.08 | +3.00 (Lighter pays 2.88, §2) | −1.92 | +2.12 | 67% |
| Kraken → Binance / OKX / Gate / MEXC | 35,645-45,215 | +0.50 / +0.51 / +0.97 / +0.95 | +3.00 | −2.0 to −2.5 | +1.7 to +1.9 | 61-64% |
| Kraken → KuCoin | 43,238 | −0.06 | +3.00 | −3.06 | +1.39 | 58% |
| **Deribit → Hyperliquid** (2023-2026) | 19,001 | +0.59 | +3.00 | −2.41 | +2.09 | 65% |
| **Bitfinex → Binance** (2025-2026) | 9,059 | +1.00 | +3.00 | −2.00 | +1.70 | 74% |
| Bitfinex → Hyperliquid | 5,696 | +2.48 | +3.00 | −0.52 | +3.00 | 80% |
| dYdX → Hyperliquid / Binance | 79,398 / 100,487 | −0.03 / −1.75 | +3.00 | −3.0 / −4.8 | +2.05 / +0.97 | 65% / 60% |
| Binance → Hyperliquid (same type) | 178,198 | +1.15 | 0 | +1.15 | +0.17 | 53% |
| 36 interest/interest pairs | — | median +0.08, mean of absolute values 0.73 | 0 | all | — | — |

**By year.**

| Pair | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|
| Kraken → HL (December only in 2025) | — | — | — | +2.24 | +0.25 |
| Deribit → HL | — | −5.72 | −2.15 | +2.11 | +4.44 |
| Deribit → Binance | +4.46 | −5.99 | −5.16 | +0.83 | +1.40 |
| dYdX → HL | — | +11.40 | +2.40 | −0.76 | −2.06 |

- In the bull years (2023-2024), the premium-driven part was −5 to −9 bp a day on Deribit pairs. That is the
  formula's own sign flip in a premium regime (§3a). The structural part showed only in 2025-2026.
- **Share of structural to realized:** where the realized mean is positive, structural ÷ mean is above 1 on almost
  every zero/interest pair. Unconditionally, the premium-driven part works against the structural gap.
- Two exceptions have positive premium parts: Bitfinex → OKX X-perps and Deribit → OKX X-perps, with 36 days only.
- The structural gap is a floor on the formula at zero premium. It is not what an unconditional book earns.

### 3c. The same split under a carry selection (`selected.csv`, descriptive, no costs)
**Rule.** On each coin-day, hold the direction of the trailing 14-day mean differential (days t−14..t−1) when it is
at least 5% a year per unit of notional (R275's th5%). There is no top-20 cap and no cost. The held differential is
diff × sign, and its structural part is structural × sign.

This is a description of history that earlier lanes have already read. It is not a test, and its pairs are not
independent trials.

| Pair (long → short) | Held coin-days | Held bp/day | Structural | Premium-driven | Structural share | Held long the no-interest venue |
|---|---|---|---|---|---|---|
| Kraken → Hyperliquid (2026 to 10-21) | 19,782 | 8.35 | 1.16 | 7.20 | **14%** | 69% |
| Kraken → Binance / Gate / MEXC / OKX | 23,570-29,710 | 8.2-10.5 | 0.8-1.1 | 7.1-9.8 | 7-13% | 63-68% |
| Kraken → Lighter | 7,188 | 6.96 | 1.31 | 5.65 | 19% | 72% |
| Deribit → Hyperliquid (2023-2026) | 13,567 | 7.18 | 1.08 | 6.10 | 15% (2025: 29%, 2026: 28%) | 68% |
| **Bitfinex → Binance** (2025-2026) | 4,977 | 3.24 | 2.39 | 0.85 | **74%** | 90% |
| Bitfinex → HL / OKX / Gate / KuCoin / MEXC / Lighter | 2,254-5,779 | 3.4-4.5 | 2.3-2.6 | 0.7-2.1 | 54-78% | 88-94% |
| dYdX → Hyperliquid / Binance | 55,590 / 62,547 | 5.21 / 5.20 | 1.06 / 0.39 | 4.16 / 4.81 | 20% / 8% | 68% / 57% |
| Binance → Hyperliquid (same type) | 97,783 | 3.75 | 0 | 3.75 | 0 | — |

**What the selection shows:**
- On linear/floor pairs (Kraken, dYdX) and band/floor pairs (Deribit), selection lifts the held differential to
  4-10.5 bp a day. At most about a quarter of that is structural (−3% to 27% across these pairs; Deribit against
  Binance, OKX and Gate under 4%). The rest is persistent premium gaps that the 14-day signal picks up.
- On Bitfinex pairs the level is lower (3.2-4.5 bp a day), but the structural part is the majority. The selection
  stays long Bitfinex 88-94% of the time.
- So R524 (Bitfinex + Binance) is the lab's most structural carry lane. R509 and R510 (Kraken + HL) are mostly a
  premium-gap book standing on a structural floor.

## 4. Why R510 (Kraken + Hyperliquid) pays: the mechanism
1. **Hyperliquid's short leg sits on the floor.**
   - The premium is an impact-spread premium, zero while the oracle sits inside the impact spread.
   - The inner clamp then pins the rate at 0.01%/8 h whenever P is in [−0.04%, +0.06%]. That covered 47.5% of hours
     (59.1% in 2024, 39.3% in 2026 to October).
   - Shorts collect 1.25e-5 an hour (3 bp a day) on oracle notional.
2. **Kraken's long leg pays the raw premium, and that premium is negative on median.**
   - The rate is the mid-30 mean of impact-mid premiums ÷ 8, with no floor or band.
   - The median Kraken print is −2.06 bp a day (−1.35 in December 2025, −2.10 in 2026). Kraken longs are paid on the
     median coin-hour.
   - Why Kraken perps sit below the index is not explained here.
3. **Together** the pair collects 3 bp at zero premium, plus Kraken's discount, on the typical coin-day: median
   +2.60 bp a day per unit of notional.
   - The mean (+0.35) is cut by coins where Hyperliquid's premium falls far below the band, so its shorts pay.
   - R510's rule holds only coins whose trailing 14-day spread is above 5% a year. That filter avoids those coins.
4. **R510's own numbers (FINDINGS):** 4.72 bp a day of stake in funding before costs, which is 9.4 bp a day per unit
   of notional on each leg.
   - 19 of the 20 pairs are long Kraken, so the structural part is (19 − 1)/20 × 3 = 2.7 bp per unit of notional,
     or 1.35 bp a day of stake. **That is about 29% of R510's funding.**
   - The other 71% is the selected premium gap. It is persistent but not guaranteed, and it decays (+18.7% a year in
     August to +2.5% in November at 1x, per the FINDINGS).
5. **When it stops paying.**
   - If the common premium rises above +0.01%/8 h, the formula turns against long Kraken / short HL (−15 bp a day at
     P ≥ 0.06%).
   - A funding boom therefore flips R510's direction. The book's direction rule follows the trailing spread, so it
     reacts with a 14-day lag.

**Other pairs with the same structure** (a linear or no-interest long leg against a floor short leg):
- dYdX cross markets against any floor venue;
- Kraken against Lighter, Binance, OKX, Gate, MEXC, Bitget and Aster;
- Deribit against any floor venue, with a smaller amplitude (its ±0.025% band);
- HIP-3 assets with interest 0 against the HL main dex.

**One-sided structure:** Bitfinex against any ±0.05% floor venue.

## 5. The forward carry books: structural or premium-driven?
| Lane | Venues | Gap type | Note |
|---|---|---|---|
| R278 `xfund_fwd` | A gate+HL, B binance+mexc, C gate+mexc | **premium-driven** | all floor/floor; structural 0 |
| R279 `xfund_kc_fwd` | gate+kucoin, binance+kucoin | **premium-driven**, with a formula-shape gap | KuCoin's linear mid form ran until 2026-07-24; both legs pay 0.01% at zero premium |
| R294 `xfund_lt_fwd` | mexc+lighter | **premium-driven** | floor/floor; Lighter's stored rates are truncated (§2) |
| R390 `xfund_bg_fwd` | binance+gate | **premium-driven** | floor/floor |
| R440 `xfund5_fwd` | binance+gate+HL+mexc+kucoin | **premium-driven** | all floor-type |
| R509 `xfund_eea_fwd` (R510, R527) | Kraken+HL | **structural** (linear/floor) | §4 |
| R512 `xfund_eea3_fwd` | Kraken+HL+Aster | **mostly structural** | Kraken against both is structural; HL/Aster is floor/floor |
| R514 `passive_kraken_fwd` | Kraken legs | n/a | a cost measurement, not a carry book |
| R520 `xfund_dhl_fwd` (in R527) | Deribit+HL | **structural** (dead band/floor) | half the amplitude of Kraken/HL |
| R524 `xfund_bfx_fwd` (in R527) | Bitfinex+Binance | **structural, one-sided** | never negative at a common premium; the most structural lane (74% of its selected differential, §3c) |
| R285 `xbook_fwd` | carry from R278 A/B and R279 A/B | **premium-driven** | plus flow and event families |
| R415 `paperacct_fwd` | a third in R285's carry | **premium-driven** | |

All the lab's PASS reads so far (R510, R527) sit on structural pairs. The floor/floor books (R278, R279, R294, R390,
R440) depend entirely on premium differences.

## 6. Collateral yield ("leverage" bet 1)
**Arithmetic** (`lab.funding_math.book_bp_per_day`). A two-leg book puts half the stake on each venue. It earns
`fund × L + ½ (y_A + y_B) / 365`. The yield term is the same at every leverage. What it changes is the comparison
with cash: posted margin that earns y no longer costs the 1.13 bp a day of the T-bill.

| Venue | Yield-bearing margin asset (official page) | Haircut / collateral ratio | Rate (public) | EEA / France |
|---|---|---|---|---|
| **Kraken** | Unified Wallet (EEA since 2026): "spot, margin, Earn and futures balances" back futures; 40+ coins plus USD, EUR and XAU (blog, fetched) | "collateral value ratio that reflects liquidity", not given | USDG up to 6.15%, USDC 5.70%, EURC 3.55% Fixed Rate (blog, Dec 2026, snippet); flexible Opt-In rates not fetched | EEA yes (PEDSL-CY, CySEC; Unified Wallet in the EEA since 2026-10-16). Not stated on any page I could read: whether Fixed-Rate (locked) balances count as collateral, and whether flexible rewards keep accruing on balances backing a position. Kraken's support pages now render by JavaScript, so the Unified Wallet FAQ could not be fetched. One snippet says "Auto Earn funds remain in the Main wallet", the wallet the Unified Wallet pools ("How Wallets Work on Kraken Pro"). |
| **Hyperliquid** | portfolio margin: supply USDC/USDT to earn the borrow rate; HYPE (LTV 0.65) and BTC (0.5) as collateral (docs and article, snippets) | LTVs above | formula with a 5% floor below 80% utilization (third-party page, not official) | DEX, no KYC. Geo-blocking for France **not checked**. Whether supplied USDC also backs perps **not checked** |
| **Deribit** | USYC (T-bill NAV token), USDe (rewards), BUIDL, stETH, and USDC rewards (insights page, fetched) | haircuts apply (support page, snippet); 2% for USYC/BUIDL (third party) | USYC 4.325% on 2024-10-02 (support, snippet) | **not checked** |
| **Binance** | BFUSD, a reward-bearing margin asset in Multi-Assets mode (snippets) | "almost 100%" collateral ratio | Base APY plus a Boosted APY for traders; rates not fetched (JavaScript pages) | futures not offered to French residents (unit rules; not re-verified) |
| **OKX** | USDG rewards "while using it as margin and collateral" (en-gb page, snippet); OKUSD for VIPs at a 98% discount rate | 98% (OKUSD) | USDG 3.5% (regular) / 4.1% (VIP) APY | the USDG rewards list names the US, Australia, LatAm, CIS and SEA, **not the EEA** |
| **Bybit** | BYUSDT (tokenized Flexible Easy Earn) at a 100% collateral value ratio in UTA; USDe up to 4.75% (earn page) | 100% (BYUSDT) | snippets only | Bybit EU derivatives for retail **not checked** |
| **Aster** | USDF at a 99.99% collateral value ratio, with two reward streams; asBNB | 99.99% | not fetched | DEX; **not checked** |
| **dYdX** | USDC only, no yield on collateral (FAQ); MegaVault is a separate deposit | — | — | — |
| **sUSDe (Ethena)**, the reference rate | DefiLlama pool `66985a81…` (`data/defi_yields`) | — | mean APY 17.5% (2024), 6.5% (2025), 4.2% (2026 to Oct 21) | — |

**What the yield adds to an R510-type book** (bp a day of stake; R510 fund_book 3.66 at 1x; cash 1.13; the stake's
bar 1.52):

| Collateral yield | 1x: fund + yield | Excess over cash | 1.5x (stake cap) | Excess over cash |
|---|---|---|---|---|
| none (today) | 3.66 | 2.53 | 5.49 | 4.36 |
| Kraken half at 6.15% | 4.50 | 3.37 | 6.33 | 5.20 |
| Kraken 6.15% and HL 5.0% | 5.19 | 4.06 | 7.02 | 5.89 |
| **at the expected decayed level** (1.8 fund at 1x, FINDINGS) with both yields | 3.33 | **2.20** (0.67 without them) | 4.23 | 3.10 |

At the level the FINDINGS expect, the collateral yield moves the book from about cash (+0.67 bp a day of excess) to
+2.2 bp a day of excess at 1x. That move is larger than anything the carry selection is likely to add.

**The risks are counterparty and depeg.**
- USDe and sUSDe are themselves funding carry, so they fall when funding falls. They also add a depeg path.
- USYC and BUIDL are T-bill tokens and are the closest to cash.
- A haircut h shortens a leg's distance to liquidation to (1 − h)/L − mm. At 1x with h = 5% and mm = 5%, that is
  90% instead of 95%.

## 7. Proposal: one pooled forward lane over the structural pairs, read anytime-valid (not registered)
**Design.**
- Equal weight on the three live structural books: R509 (Kraken+HL), R520 (Deribit+HL) and R524 (Bitfinex+Binance).
  Kraken+Lighter and Bitfinex+HL would be added when runners exist.
- Each book is booked as in its own PREREG, from a freeze date onward. No earlier day is read.
- The decided series is the pooled daily net minus cash (1.13 bp).
- The read is `lab.anytime.monitor` (AHAC mixture, E ≥ 40, burn-in 30 days), with a −3% kill switch.

**Power** (`lab.power`). The long-run sd is 7.35 bp a day per book, from R510's net at t = 2.96 over 30 days. Pooled
over three books it is 5.36 bp at a book correlation of 0.3 and 6.29 at 0.6.

| True excess over cash | Anytime median crossing day (ρ 0.3 / 0.6) | Fixed-n MDE at 90 / 180 / 365 days (ρ 0.3) |
|---|---|---|
| 2.84 (R510's look-1 level) | 35 / 47 | 1.41 / 0.99 / 0.70 |
| 1.50 | 119 / 165 | |
| 0.67 (the decayed level the FINDINGS expect) | 660 / 934 | |

**Decision: not registered or frozen.** Two reasons:
- At the expected level the lane cannot decide within a year. It would be a monitor, not a test (rule 4).
- Two of its three data paths (R520 and R524) have failing forward tests according to the OPS unit. I did not verify
  them myself.

The proposal becomes sound in either of two cases:
- the collateral yield is booked into the series (§6), which lifts the expected excess to about 2.2 and brings the
  median crossing day to 56-76 (ρ 0.3 / 0.6);
- R520's and R524's runners are fixed and checked.

Ids R603 and M903 are left free for it.

## 8. Limits
- Kraken's level is not reproduced from public inputs (§2).
- Binance is exact only in-band. The venue's 5 s samples are not public.
- The gap map uses settled rates, not premiums. The premium-driven part is a remainder, not a measured premium.
- It is equal-weight over coin-days, with no selection, so it describes the opportunity set, not a book.
- MEXC's formula is not published. Gate's, Bybit's and Binance's pages were read through snippets.
- Collateral eligibility and rates for the EEA are partly unverified: the cells above say so. No account was opened
  and nothing was traded.
- The R510/R527 windows were not opened. The 29% structural share uses only FINDINGS numbers and the 19-of-20 pair
  count.
