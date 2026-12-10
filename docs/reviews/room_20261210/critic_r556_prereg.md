# Critic of R556's PREREG draft and runner (Haiku, 2026-12-10), with my checks

The critic read `experiments/pendle_hazard_v1/PREREG.md` (draft), `scripts/run_pendle_hazard.py` and the R550 functions
it imports. It opened no price data and ran nothing on the real lane.

| Item | Critic | My check | Answer |
|---|---|---|---|
| 1 BLOCKING | One-quote tokens are never judged (`run_stable_failure.py:128` needs `len(window) >= 2`), dropping a one-print failure | Confirmed on the code | Named as a blind zone; `unjudged_by_reason` counts no price / no quote in window / one quote / constant, each token listed |
| 2 | Main is the lower side (gaps break runs) | Confirmed | Written |
| 3 | Peak = max of 7-day medians: below the top quote; a 4+ day rise locks it | Confirmed | Both directions written in the blind zones |
| 4 | Par drops tokens first quoted outside [0.5, 2], which can be failures | Confirmed | Written (par only) |
| 5 | Quote-stop single print can be a false alarm | Confirmed | Added to false alarms |
| 6 | Live window for A uses the asset's last expiry over all SYs | Confirmed | Written: the live cut matters for E only |
| 7 | 12.6% not computed; 2.69% hardcoded; place() can say "below" | Confirmed | Constants quoted from R550 FINDINGS §3; `vs_r550_all_12.6pct` added; three words written |
| 8 | A names | Confirmed: `asset` names the market | DefiLlama symbol or address prefix, written |
| 9 | Missing blind zones | | Added (items 1, 3, 4, main/carry) |
| 10 | Tests miss live window, causality | | Two tests added (12 tests) |
| 11 | Inputs rows checked? | `check_hashes` loops every row (`scripts/run_pendle_pt.py:596-605`) | No change |
| 12 | Comment on chunk end | Confirmed | Fixed |

The critic's verified points: universe hash, 146/66 tokens, the four losing issuers in E (deUSD in A only), entry =
listing day, causal peak, 12 trials.
