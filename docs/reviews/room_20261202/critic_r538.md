# Critic report, R538 (kappa_amplify_v1)

**Checked:** every FINDINGS table value against run.log, summary.json and by_year_fix.log (all match). Freeze: `git log` shows PREREG.md unchanged since f5624183, before the run. Code read for look-ahead and signs. The model size was recomputed from the Binance klines (read-only): 1e6 x median(L)^2 = 952.5 (BTC) and 2331.6 (ETH), against 951.9 and 2305.0 in summary.json, so the size arithmetic holds.

## Findings

1. **Wrong number.** FINDINGS.md:58 "For the model to fit, Binance's flow would have to stand for under about 4%." summary.json validation.T1m: BTC hi 0.0439, ETH hi 0.0192. The model fits only below each coin's upper end, so s <= 4.4% (BTC) and s <= 1.9% (ETH). Fix: "under about 2% for both coins; ETH binds, BTC alone allows 4%." Direction: the stated bound is looser than the data, so it keeps the model alive more than the data do.

2. **Unsourced.** FINDINGS.md:59 "That is not plausible." FINDINGS.md:93-94 says the lab "has no measure of s." Fix: delete, or source a measured s. Direction: cleaner (dismisses the model-consistent reading without a number).

3. **Wrong number.** FINDINGS.md:93 "If Binance's hourly flow coefficient were more than three times the market's per-dollar impact, the model's size would fall into the interval." The interval is reached only at s <= 0.044 (BTC) or s <= 0.019 (ETH), i.e. Binance's coefficient about 23x and 50x the market's, not 3x. Fix: state those factors. Direction: makes the rejection look fragile when it is not.

4. **Overclaim.** FINDINGS.md:61 "one of the model's inputs is wrong in crypto, and I cannot tell which"; FINDINGS.md:65 "In this data it is absent." A REJECTED verdict fails the size prediction of the whole specification. It does not isolate an input, and FINDINGS.md:101-102 concedes the L control could bias the test. Fix: "the size prediction fails; the cause is not identified." Direction: cleaner.

5. **Overclaim (status word).** PREREG.md:86-87 "ETH already rejects in discovery"; feedback_number_20261202.md:102 "ETH rejects the model at its own size even at s = 0.3." The discovery verdict was MIXED (discovery.log:78; PREREG.md:76). F064 (PREREG.md:94-95) uses this as its lifting evidence. Fix: "ETH's discovery interval lies below 0.3 x model slope; discovery verdict MIXED." Direction: cleaner, and it inflates F064.

6. **Omission.** FINDINGS.md:69-72 "It rests on 2026 alone." discovery.log:74 gives 2023 no-blocks T1 t -1.87 (ETH -2.12, BTC +0.62), a pre-freeze negative reading that the FINDINGS does not report. Fix: report 2023 (-1.87), 2026 (-3.49), and that 2024 and 2025 are near zero. Direction: cleaner (single-year story).

7. **Overclaim, selective citation.** FINDINGS.md:73 "It has the same sign as R292's discovery." dealerflow_v1/FINDINGS.md (Result, "Neither held up in validation") shows R292's discovery sign failed out of sample. Fix: say so. Direction: cleaner (gives the lead a precedent that failed).

8. **Overclaim (near-result wording).** The no-blocks variant (run.log:7, t -2.91, BTC -225, ETH -1,139, both negative) clears the frozen DAMPS bar (t <= -2.5, both coins negative) if it were the decider. FINDINGS.md:70-71 presents it as "the lead that remains." It is the fourth variant, read after a null. Fix: state that it would be DAMPS if it were the decider, and that it is post hoc. Direction: more interesting than the data.

9. **Wording, wrong direction.** FINDINGS.md:96 "the no-blocks variant is the check, and it leans the other way." The no-blocks pooled t (-2.91) is more negative than the all-positions t (-1.56), the same direction. Fix: "it leans the same way, more strongly." Direction: cleaner (the check reads as passed).

10. **Wrong number (inconsistent forecast).** PREREG.md:87 "P(REJECTED) is about 0.55" against PREREG.md:94 "F064: P(T1m = REJECTED) = 0.50." Fix: one number, and the reason for any change. Direction: neutral.

11. **Omission of a reported item.** PREREG.md:65 requires "T1 by calendar year, with the best year's share." FINDINGS.md:43-51 gives the years but no best-year share (2024 +73.4 against a pooled -75.3). Fix: add it.

12. **Wrong number, unsourced.** feedback_number_20261202.md:61-62 "the perp's own taker flow, which is a hundred times larger than D." Recomputed: BTC 2024-26 median |f| = 0.041 of qv30; 2023 median |D|/qv = 0.0020 (discovery.log:11). The ratio is about 20, not 100. Fix: give the measured ratio and its source. Direction: strengthens the case for perp flow as the test.

13. **Omission of a process rule.** feedback_number_20261202.md:88-89 "At the median it is below 0.5% of hourly volume." CLAUDE.md step 4 says a forced flow below about 0.5% is a stop. The median is 0.20% (discovery.log:11). The doc does not say why the rule does not bind. Fix: state it, or hold T2 and T3. Direction: toward proceeding.

14. **Unsourced, unstated assumption.** feedback_number_20261202.md:49 "against about $300M of hourly Binance volume (discovery log)." The log has no volume. The klines give a 2023 BTC median of $302M, so the value holds, but the citation is wrong. The "-$0.03M per hour" is at sigma 0.5 (discovery.log:16), which the page does not state. The clock is also not checked for ETH. "Consistent with R296" is a loose link. Direction: neutral.

15. **Unverified scope claim.** PREREG.md:21-22 says positions are complete for options alive from 2023-01-01. FINDINGS.md:95 says options alive in 2024-26 "were all listed after" 2022-01. These are different claims. The room audit (docs/reviews/room_20261202/audit_flow_hourly.md, section 4) was not in my read list. Fix: quote its line in FINDINGS.

## Checked and clean
- **Verdicts:** T1 NULL (t -1.56; coins -1.11, -1.76, so no AMPLIFIES or DAMPS). T2 NULL (t -0.01, coins disagree). T3 NULL (t +0.05). T1m REJECTED (both hi < 0.3 x slope). `model_size` (run_kappa_amplify.py:161-172) matches the PREREG Decision.
- **Signs:** D = sum((buy - sell) x delta) (kappa_flow.py:151): a taker buy of a call gives D > 0. G = sum((-P) x gamma) (kappa_flow.py:146): taker long gives G < 0, so g > 0 is short gamma. kappa = -lambda G S^2 > 0 when short. The identity E[dDelta] = -sigma^2 S Gamma dt re-derives from Black-Scholes with r = 0.
- **Look-ahead:** G uses start-of-hour positions and earlier IVs (kappa_flow.py:112-123, 146). lambda excludes bar h (kyle_lambda, roll). qv30 is shifted. The last T3 row is NaN, so there is no leak. D and f use the hour's own flow by design.
- **predicted_gamma** (run_kappa_amplify.py:149-158) matches the PREREG gamma* definition.
- **Feedback table** values (lines 78-82) match discovery.log, with quantiles read as q01, q10, q50, q90, q99.

**Overall verdict:** the numbers and the frozen verdicts are right, but the prose around the null runs toward a cleaner story in five places (the 4% bound, "not plausible," "one input is wrong," "rests on 2026 alone" with "same sign as R292," and "ETH already rejects"), and it misstates the two bounds (4% and three times).
