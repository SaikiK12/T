# FINDINGS: closeclock_v2 (R532). No footprint of the predicted size from the leveraged-ETF reset in bitcoin's close hour: NULL

**Verdict: NULL** by the frozen rule. Run once on 2026-11-30, after the PREREG (sha 02351620…) was frozen and pushed in
commit 420068fe. Results: `experiments/closeclock_v2/results/report.json`. Trials: 1 decided.

## The decided test (post 2024-01-11..2026-09-30, 675 US full-close days)
| Slope (OLS, HC1) | BTC | ETH | Expected if the mechanism held at Fermi strength |
|---|---|---|---|
| Close hour (15:00→16:00 New York) on the move since the previous 16:00 | **−0.003 (t −0.30)** | +0.003 (t 0.27) | +0.02 to +0.05 (PREREG) |
| Placebo hour (14:00→15:00) on the move to 14:00 | +0.017 (t 1.44) | +0.014 (t 1.13) | about 0 |

- **Two of the three conditions fail.** BTC's slope is below zero and below its placebo, far from t 2.5. ETH's slope
  is positive (+0.003), the one condition that holds.
- **The gross effect is bounded.** With a standard error of about 0.009, the 95% interval for BTC's slope is about −0.021
  to +0.016. It excludes most of the range the Fermi estimate predicted (0.02-0.05).

## Reported, not decided
| Quantity | BTC pre (2021-23, 749 days) | BTC post | ETH pre | ETH post |
|---|---|---|---|---|
| Close-hour slope | −0.006 (t −0.45) | −0.003 (t −0.30) | −0.007 (t −0.64) | +0.003 (t 0.27) |
| Overnight slope (16:00 → 09:00 next day, on the day's move) | +0.015 (t 0.46) | −0.052 (t −1.95) | −0.012 (t −0.39) | −0.038 (t −1.46) |
| Close hour, controlling for ES's close hour | −0.008 (t −0.57) | −0.000 (t −0.05) | −0.008 (t −0.76) | +0.004 (t 0.48) |
| Money rule at 1x (11 bp), bp a trade | −8.6 (t −1.63, n 381) | −11.2 (t −3.35, n 304) | −3.3 (n 431) | −7.4 (n 377) |
| Money rule at 2x / 3x | −19.6 / −30.6 | −22.2 / −33.2 | −14.3 / −25.3 | −18.4 / −29.4 |

- **Money rule by year (BTC, 1x):** −14.8 (2021), −8.1 (2022), +2.0 (2023), −3.4 (2024), −14.0 (2025), −19.1 (2026). Its
  gross is about 0 bp a trade, so it loses its cost.
- **Against cash:** the rule loses money in every cost case, so the comparison with euro cash after the 31.4% tax does
  not arise.
- **Overnight, post hoc:** after 2024 the move from 16:00 to 09:00 leans against the day's move (BTC t −1.95, ETH
  t −1.46; pre-period about 0).
  - This is not the mechanism's reversal: there was no close-hour push to reverse.
  - It is one of six reported quantities, so at |t| < 2 it is noise until shown otherwise.
  - Recorded as a watch: it becomes a question only if it holds on bars after 2026-09-30 that no one has read.

## What it means
- **Leaning (one test, two coins, one venue, power about 0.55): the class shows nothing in crypto at today's size.**
  - US crypto leveraged ETFs hold about $28-34M of rebalancing demand per 1% move (`docs/reviews/room_20261126c/letf_aum.md`).
  - Bitcoin absorbs that without a visible close-hour footprint.
  - The equity effect (Barbon et al., t 5.42) is measured with demand scaled by each stock's volume. No bitcoin
    demand-to-volume ratio is in the files, so the comparison is not made here.
- **Consistent with the lab's other clock reads:** R528 (ES close momentum) and R289 (US open flush, Deribit settlement
  window) were also NULL.
- **Forecast:** P(PASS) 0.07 (F048), resolved 0 (F049).

## What could invalidate this
- **Hourly bars, Binance only.** A push concentrated in the last minutes before 16:00 would still sit inside the
  15:00-16:00 bar, so the bar cannot hide it. But a push that pre-hedgers spread from 14:00 would show partly in the
  placebo hour: BTC's placebo is +0.017 (t 1.44), not significant.
- **AUM is from issuer pages read once (2026-11).** The 2024-25 flow was larger (one snippet: BITU $1.18bn on 2024-11-30).
  The test used the move, not the dollar demand, as the regressor, because dated AUM history is not held.
- **The calendar comes from ES bars.** A missing ES bar drops a day; it cannot add one.

## Corrections after the room's critic (`docs/reviews/room_20261126c/critic_r532.md`; each checked by me)
- "All three conditions fail" was wrong: ETH's condition holds. Two of three fail, and the verdict is unchanged.
- The ES-controlled slope was in the decided table; it is a reported item and has moved.
- The title and "the class is answered" overclaimed. They now say "of the predicted size" and "leaning".
- "A large share of volume" for stocks compared unlike quantities; removed.
- Not accepted: the critic doubted the 32% reversal and BITX's $577M. Both are on the page: Barbon et al. line
  "32% of the impact of leveraged ETF rebalancing is reversed at the next open" (unisg copy), and the BITX issuer
  page "Net Assets as of 11/27/2026 $577,350,424.80", read by me on 2026-11-30.

