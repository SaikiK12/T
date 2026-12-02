# Critic report: R540 gex_autocorr_v1 FINDINGS

## What holds
- Every FINDINGS table number matches summary.json. OLS with Driscoll-Kraay errors recomputed from days_*.csv gives T1 0.00182 (se 0.01072, t 0.17), BTC t 0.24, ETH t -0.07. T1x 0.0062 (t 0.40). Discovery T1 0.0397 (t 1.88) and T1x 0.1074 (t 3.26) also match.
- mech5 in the CSV equals -sign(gib)*0.9*rv_prev*sqrt(|gib|/m5_prev) to 5e-14. The 2023 medians (gib -0.109, sigma 1.87%, m 7.6 bp, mech +0.20) match the page.
- Verdicts follow the frozen rule: T1 NULL, T1x NULL, T1m REJECTED (upper 0.0228 < 0.3). Code and PREREG agree.
- No look-ahead. gex1 at 00:00 uses positions and IV known before 00:00 (kappa_flow.py). S is the price at the hour start. ADV is d-21..d-1. mech uses d-1 sigma and m.
- PREREG hash 042a6c84 matches. run.log:1 reports 126 inputs. Freeze commit 16ea30a5 holds PREREG.md.
- Barbon Table VI (-1.814, t -4.830; 10-60 min -1.47 to -1.98), the "1.5% and 2%" sentence (bb.txt near line 791), and Table I (10% -14.631, 90% 37.455, median 0.054, sd 124.513) all match.
- Not rechecked: the 5 unit tests, the 0/14 base rate, the discovery placebo code path, the ETF claim.

## Numbered findings
1. FINDINGS title: "Dealer gamma does not change the 5-minute autocorrelation of BTC or ETH in 2024-2026"
   - Wrong: the frozen verdict is NULL (not CONFIRMED, not REVERSED). The T1 CI is [-0.019, +0.023], a bound, not a zero.
   - Fix: "On Binance, the frozen 5-minute test is NULL: no effect shown in 2024-26 (T1 t 0.17)."
   - Class: overclaim. Runs toward cleaner story: yes.

2. FINDINGS title and "The size statement is the strongest result": "the mechanical hedging model is excluded above about 2% of its size"
   - Wrong: the bound covers mech built from the lab's measured gib (Deribit taker positions, BS gamma, Binance returns). The page's own candidates (makers not hedgers, Deribit futures hedging, passive hedgers, wrong-signed gib) leave real dealer hedging unexcluded.
   - Fix: "The mechanical model, built from this gib on Binance 5-minute returns, is excluded above about 2% of its size. It says nothing on the dealers' true hedging."
   - Class: overclaim. Runs toward cleaner story: yes.

3. FINDINGS: "the square-root law says the 5-minute autocorrelation would rise by about 0.2"
   - Wrong: the 0.2 is the lab's mapping (PREREG, "Mechanism"), not the law's output. The impact-to-autocorrelation step (divide by m) has no derivation, and its constants are dropped. Y = 0.9 is a metaorder coefficient (Donier-Bonart) applied to dealer hedging, unlabelled. gex.md line 34 cites p.8; I did not check it.
   - Fix: "The lab's mapping of the square-root impact law (Y 0.9 assumed, from metaorders; step not derived) gives about 0.2 at the median."
   - Class: unsourced, overclaim. Runs toward cleaner story: yes.

4. FINDINGS: "It was the winner's curse, item 1 of the pre-mortem"
   - Wrong: asserted, not tested. T1 discovery 0.0397 (se 0.0211) vs validation 0.0018 (se 0.0107): z = 1.6, consistent. Only T1x differs (z = 2.8), and T1x was added after discovery (PREREG says so; FINDINGS does not). Untested: the ETF regime change, and the gib scale shift (ETH sd 0.48 in 2023 vs 0.09; BTC 0.13 vs 0.26).
   - Fix: "The 2023 T1 estimate and the 2024-26 estimate are consistent (z 1.6). The T1x gap (z 2.8) fits a variant chosen after 2023. The cause is not identified."
   - Class: overclaim. Runs toward cleaner story: yes.

5. FINDINGS: "Its direction-at-intraday-horizon rungs on Binance are [closed]."
   - Wrong: a status word with no decided verdict. Only 5 minutes is decided. h15 (t -0.31) and h30 (t +1.13) are "reported, decide nothing". gex.md line 72 repeats the overreach ("NULL at 5, 15 and 30 minutes").
   - Fix: "Rung e at 5 minutes is NULL. 15 and 30 minutes are reported only and stay open."
   - Class: status word beyond decided verdicts. Runs toward cleaner story: yes.

6. FINDINGS, By year: "No year leans the published way at any t."
   - Wrong: 2024 (+0.010, t 0.37) and 2025 (+0.003, t 0.21) are positive, the published sign, at small t.
   - Fix: "No year reaches |t| 2 in the published direction."
   - Class: wording. Runs toward cleaner story: yes.

7. FINDINGS: "Barbon's own equity effect is also small next to the mechanics: -1.5 to -2 points ... per standard deviation"
   - Unit problem: the paper says "a unitary standard deviation increase" (bb.txt near line 791). Table I gives sd 124.5 for the raw imbalance; -1.814 per 124.5 units would be about -226 points, so the regressor must be standardized. Table VI does not say so (Table II does). The page sets this beside the lab's mech with no common unit.
   - Fix: quote the paper's unit and note that Table VI's standardization is not given. Drop "small next to the mechanics" or compute the lab's per-SD equivalent.
   - Class: unsourced, wording. Runs toward cleaner story: yes.

8. FINDINGS, F077-F078 evidence: "above all 200 shuffles"
   - Source gap: run_gex_autocorr.py computes the placebo on validation only (line 215, 500 shuffles). The 200-shuffle discovery placebo is in discovery/discovery.log; the code is in discovery/disc_script.py (not opened by me).
   - Fix: cite discovery/disc_script.py:<line> and say the frozen run script does not reproduce it.
   - Class: unsourced. Runs toward cleaner story: yes (it lifts both CONFIRMED forecasts).

9. FINDINGS, Forecasts: F078 "lifted by the 2023 discovery (t 3.26)"
   - Omission: no mention on this page that T1x was added after discovery.
   - Fix: "T1x was added after discovery; its discovery t is not a fresh test."
   - Class: omission. Runs toward cleaner story: yes.

10. FINDINGS, Forecasts: P 0.03 (F080), 0.95 (F079), and the 0.17 and 0.26 inputs
    - Unsourced: no derivation for 0.03. The power 0.53 in F077 is an unstated mean of 0.8 and 0.25. Alpha 0.0125 is not stated.
    - Fix: one-line derivation for each, or "assumed".
    - Class: unsourced. Runs toward cleaner story: no.

11. FINDINGS, F080 and "What a result would mean": "R292 and R538 post hoc leaned that way"
    - Conflict: gex.md line 99 says R292 tested only the day-level autocorrelation. rounds.csv R292 says "next-day hourly autocorrelation". PREREG says 60-minute. FINDINGS cites neither.
    - Fix: cite the row and the file that settles the horizon, with path:line.
    - Class: unsourced. Runs toward cleaner story: no.

12. FINDINGS: R539 "only a 25-day crash association"
    - Omission: gex_close_v1/FINDINGS.md also gives T1 NULL, T2 FAIL, and no post-publication continuation.
    - Fix: "R539: T1 NULL and T2 FAIL; the S&P 500 GEX flag is met only through 25 crash days of 2020."
    - Class: omission, wording. Runs toward cleaner story: no.

13. PREREG and FINDINGS: "sigma(d-1) the 5-minute realized volatility"
    - Wrong label: it is daily realized volatility from 5-minute returns (BTC validation median 2.1%).
    - Fix: "daily realized volatility built from 5-minute returns".
    - Class: wording. Runs toward cleaner story: no.

14. FINDINGS, Numbers: "The only |t| above 2 is ETH in 2026, with the opposite sign."
    - Omission: this is the only large cell and it points to reversal. It is not in the invalidation list. It may be an ETH gib regime shift, or a real reversal. Neither is tested.
    - Fix: one line in "What could invalidate it".
    - Class: omission. Runs toward cleaner story: yes.

15. FINDINGS, "Where the GEX ladder stands"
    - Source gap: rounds.csv still lists R538 as REGISTERED / PENDING; kappa_amplify_v1/FINDINGS.md has the verdict. The NULL count cannot be checked from the registry.
    - Fix: update the R538 registry row.
    - Class: unsourced (registry). Runs toward cleaner story: no.

## Overall verdict
The arithmetic and the frozen verdicts are right, and I found no look-ahead. Before it reaches the owner, findings 1-5 must go: the page calls a NULL "does not change", reads the size bound as a test of real dealer hedging, and gives the 2023 gap a cause its own numbers do not establish.
