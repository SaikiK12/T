# PREREG: closeclock_v2 (R532). Does the 16:00 New York reset of leveraged ETFs leave a footprint in bitcoin's close hour?

Freeze with `lab.prereg.freeze()` before `scripts/run_closeclock.py run`. Never edited afterwards.

- **Registry id:** R532. **Method:** M565.
- **Family:** calendar (a clock); the payer is a mandated flow.
- **Why v2:** the same text was frozen once as `closeclock_v1` (sha dd1a19e7…) and discarded before any commit or
  statistic, because its metadata line did not parse in `scripts/check_research_integrity.py`. Only the metadata
  lines and the lane name differ.
- **Owner (single writer):** the Claude session that froze it. `scripts/run_closeclock.py` is the only writer of
  `experiments/closeclock_v2/results/`.
- **Date registered (UTC):** 2026-11-30 · **History only, paper only, no money decision rides on it.**

## Why
- The approach page is `docs/reviews/reflection_20261126_closeclock.md`.
- **Mechanism:** a fund promising L times the daily return trades L(L−1) × AUM × r at the 16:00 New York NAV. Leveraged
  and inverse funds trade in the direction of the day's move (Barbon, Beckmeyer, Buraschi and Moerke 2021, sec. 2.3).
- **The field, checked by me on the page** (`room_20261126c/letf_papers.md`; author copy, unisg):
  - in US stocks over 2012-2019, the last-30-minute return loads on the rebalancing demand: "a coefficient equal to
    33.214 (t-value: 5.42)";
  - "32% of the impact of leveraged ETF rebalancing is reversed at the next open".
- **Size in bitcoin, 2026** (`room_20261126c/letf_aum.md`; BITX checked by me on the issuer page: $577,350,424.80 on
  11/27/2026):
  - about $28-34M of demand per 1% move, gross;
  - on a 2.4% day, about $70M against a close hour where Binance's perp alone trades a median $365M (2026), so a few
    percent of the hour;
  - about 0.2% of the day's global volume (assumed);
  - the funds were larger in 2024-25 (BITU $1.18bn on 2024-11-30, one snippet).
- **Not blind:** R185's atlas looked at clock views on 2021-23. No round has regressed the close hour on the day's
  move, in either period.

## Data (held; nothing is downloaded)
- `data/klines_1h/BTCUSDT.parquet`, `data/klines_1h/ETHUSDT.parquet`: Binance USD-M perp hourly bars, opens, 2020-01..2026-09-30
  (manifest sha in `data/klines_1h/manifest.json`).
- `data/databento/es_1h/`: ES.v.0 ohlcv-1h (`docs/provenance/es_1h.json`). It gives the calendar of US full-close days
  (an ES bar opening at 15:00 New York) and the ES close-hour return used as a reported control.
- Samples counted before the freeze (`run_closeclock.py check`, no return statistic):
  - pre 2021-01-04..2023-12-29: 749 days;
  - post 2024-01-11..2026-09-30: 675 days;
  - |r_day| ≥ 2% on 304 post days for BTC (377 for ETH).

## Variables (consecutive full-close days prev, d; P(d, h) = the coin's open at h:00 New York)
- r_day = ln P(d,15)/P(prev,16); r_close = ln P(d,16)/P(d,15).
- Placebo: r_pre = ln P(d,15)/P(d,14) on x_pre = ln P(d,14)/P(prev,16).
- Overnight: r_after = ln P(d+1,9)/P(d,16).

## Decision (one decided test; everything else reported)
- **PASS** if, in the post period:
  1. BTC's slope b of r_close on r_day (OLS, HC1) has t ≥ 2.5 and b > 0;
  2. it is larger than BTC's placebo slope (r_pre on x_pre);
  3. ETH's slope is positive.
- **Otherwise NULL.** Trials: 1 decided.
- **Reported, not decided:**
  - the pre-period slopes and the change (post − pre);
  - the close slope controlling for ES's close-hour return;
  - the overnight slope (the mechanism predicts negative);
  - the money rule at 1x/2x/3x by year: at 15:00, if |r_day| ≥ 2%, hold sign(r_day) to 16:00, at a round-trip cost of
    11 bp at 1x (Hyperliquid taker 4.5 bp a side plus 1 bp of spread a side, assumed).

## Power, break-even and forecast (written before the run)
- **Standard error:** SE(b) ≈ σ_hour / (σ_day × √N) ≈ 0.0055 / (0.027 × √675) ≈ 0.008.
- **Expected slope:**
  - the square-root impact law (assumed Y 0.5-1) on the 2024-26 flow gives b ≈ 0.02-0.05, so t ≈ 2.5-6;
  - if 30-50% of the gross is offset (fund flows, pre-hedging), t ≈ 1.8-5.
- **Power at t ≥ 2.5** if the mechanism holds at Fermi strength: about 0.55.
- **Break-even of the money rule:**
  - on a big day (|r_day| about 3.5%), b = 0.03 gives about 10 bp gross against 11 bp of cost at 1x;
  - so the money rule is expected at about 0 or below at taker cost even if the mechanism passes;
  - a pass would buy a maker-execution design, not a stake.
- **Base rates (`scripts/base_rates.py`):** calendar 23% of decided tests, flow 17%.
- **My prior π = 0.12, below both base rates:**
  - the flow is about 0.2% of daily volume;
  - R528 found nothing on ES with the same clock;
  - against that, the equity effect is strong and did not decay in Barbon et al.
- **P(PASS) = 0.12 × 0.55 + 0.88 × 0.005 ≈ 0.07.**
- **Why it is still worth a cycle under 10%:** one run on held data, under an hour. It settles a class the venue map lists
  as unmapped: mandated end-of-day flows in a 24/7 market. The reversal half is the only part a crypto trader can
  reach that an equity desk cannot.

## Pre-mortem ("it failed because…")
1. Swap dealers hedge through the day, not at the close, so the hour carries no concentrated flow. Likely, and it
   cannot be fixed by design: it is the question.
2. About $70M is too small for a market of this depth. Likely; same.
3. US equity close momentum spills into bitcoin and fakes a pass. The ES control is reported. R528 found no close
   momentum on ES.
4. Monday r_day includes the weekend (about 71 hours). That is correct for the funds (their exposure drifts since
   Friday's NAV), but it adds noise. Accepted.
5. The 13:00 half days are excluded by the ES calendar. Their reset happens at 13:00; they are too few to matter.
