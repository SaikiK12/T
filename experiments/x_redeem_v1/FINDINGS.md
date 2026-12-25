# FINDINGS: x_redeem_v1 (R942), the patient buyer of redeemable staking tokens

PREREG sha256 0e8a6d58… frozen with `lab.prereg.freeze` at 2026-12-25T00:31Z (commit dca971cc0), before any discount
statistic on real rows; `power.json` read only WAITPRICE's seen stETH trades and gas levels. Single gate-0 read:
`scripts/run_x_redeem.py gate0` at 2026-12-25T00:36:44Z (`results/.read_started`; `results/gate0.json` holds the
input and code sha256s; `results/trades_primary.csv`, `results/panel_10eth.csv`). Post hoc, labelled:
`posthoc/owner_scale.py` (`posthoc/owner_scale.json`). T3 is read once on or after 2027-06-30T01:00Z.

## Verdicts
| Test | Result | Verdict |
|---|---|---|
| T1 (decisive, gate 0 2022-05-01..2026-09-30, B1, 2x costs, 10 ETH, coverage >= 0.8) | 107 trades, 10 episodes; mean excess over cash +26.2 bp per trade (episode bootstrap 95% +12.2..+32.0); added value 0.64%/yr of a 10-ticket stake, **0.44%/yr after tax < the 0.5%/yr bar** | **NULL** |
| T3 (decisive, forward 2026-10-01..2027-06-29) | read on or after 2027-06-30T01:00Z (`scripts/x_redeem_fwd.py`, lane R942 in `scripts/kiro_forward_reads.py`) | PENDING |

Trials 51 (PREREG). Program trials before this lane 9,789,673 (`registry.program_trials`).

## T1 in detail
- The mean and its lower bound are positive almost by construction. When the realised wait equals the wait known at
  entry, the rule d >= h(W + b) + c g + a gives X >= h b + a(W + b) - c x 1 bp, about +5 bp. The smallest trade was
  +5.05 bp, no pause extended any trade, and no permanent haircut is listed. So the CI shows that the in-sample record
  had no bad outcome. It is not a measure of the risk, which sits in waits and haircuts this sample never showed.
  The criteria that decided were the size bar (0.5%/yr after tax) and the episode count.
- The verdict sits at the edge of the bar. In the B1 grid (`gate0.json` `grid_B1`), V after tax is:

  | coverage set | 1x | 2x | 3x |
  |---|---|---|---|
  | 10 ETH, decisive | 0.58 PASS | 0.44 NULL | 0.36 NULL |
  | 10 ETH, all coverage | 0.73 PASS | 0.58 PASS | 0.47 NULL |
  | 100 ETH, decisive | 0.55 PASS | 0.52 PASS | 0.49 NULL |
  | 1 ETH, decisive | 0.17 | 0.08 | 0.06 |

  Every cell is NULL or below the bar at 1 ETH, because gas over a 1 ETH ticket is ten times larger in bp.
- **Concentration:** one episode gives 70% of the total, 2024-03-07..07-13, which saw the LRT season ends, the ezETH
  crash and the first LRT withdrawals: 58 trades in ETHx, ezETH, mETH, rsETH and stETH, +1.96 of 2.81 ETH. Without it,
  V is 0.19%/yr before tax (`posthoc/owner_scale.json`). The other nine episodes are short, from 1 to 22 qualifying
  days, adding 0.006-0.27 ETH each.
- **Per token** (trades, mean bp): mETH 58 (+20.4), rsETH 15 (+38.5), stETH 15 (+17.5), ezETH 10 (+46.8), ETHx 7
  (+30.1), weETH 2 (+52.7). rETH has none: its atomic burn is the instantaneous part that bots take. cbETH, osETH and
  pufETH have no verified path.
- **Coverage:** 13,049 quoted token-days; 6,119 pass coverage >= 0.8; 7,927 are redeemable at 10 ETH; 4,019 pass both.
  The decisive set keeps 10 episodes; the all-coverage set has 9, because more qualifying days merge runs. F1038 is
  therefore false.

## T2 labels
- **Depth curve** (mean / median d on the 266 qualifying token-days): 1 ETH 50.5 / 45.1 bp, 10 ETH 49.6 / 44.2, 100 ETH
  43.0 / 37.8. Depth to 100 ETH costs about 7 bp. Gas, not depth, limits the small tickets.
- **B2, hedged:** mean funding received by the short +29.3 bp per trade against +26.2 bp of discount (X). The perp
  costs 18 bp at 2x and X2 averages +33.7 bp, so V = 0.82%/yr before tax. Funding is larger than the discount
  captured, as lesson L2 says; 8 of 107 trades paid funding.
- **W + 5 realised** (every trade waits 5 days longer): 73 trades, mean +20.2 bp, V 0.33%/yr (0.23 after tax). A queue
  slower than modelled halves the value.
- **rsETH no-make-whole stress:** no rsETH ticket was open at 2026-04-18T17:35Z in either set: rsETH was not
  redeemable on the daily blocks of 04-19..05-14, and nothing was bought on 04-18. It changes nothing in sample. For
  scale: an 18% loss on one 10 ETH ticket is 1.8 ETH, 64% of the 4.4-year total.
- **SELLBACK:** 3 of 107 trades sold early; V 0.64%/yr, unchanged.
- **Nagel conditioning** (ETH 30-day realised volatility terciles): low 22 trades +25.8 bp, middle 41 +28.7, high 44
  +24.2. More chances come in high volatility, but they are not better ones.
- **K37** (Driscoll-Kraay, 30 lags; d10 = a + b log(1 + depth) + c W):
  - decisive set (3,979 token-days): depth -0.25 bp per log unit (t -0.61), W +0.45 bp per day (t 1.97);
  - all-coverage set (7,855): depth +49 (t 1.33), W +2.9 (t 1.59). This fit is dominated by thin token-days.
- **ezETH 2024-04 hold-until-close:** 3 trades: +73 bp (bought 04-14, sold 04-16), -37.5 bp (bought 04-24, redeemed
  06-20) and +240 bp (bought 04-25, redeemed 06-20). Three trades are an anecdote, not a rate.
- **wstETH holding (B1 benchmark):** +3.49%/yr in ETH over the window. An ETH holder earns that by holding; the book adds
  0.64%/yr before tax on top of the cash bar.
- **Owner scale** (post hoc; ETH 2,357 EUR on 2026-09-29, Binance close over the ECB rate 1.1355; c = 2):
  - 2k EUR, one 0.85 ETH ticket: 10 trades, about 7 EUR/yr after tax (0.34%/yr);
  - 10k EUR, 4 tickets of 1 ETH: 24 trades, about 18 EUR/yr (0.18%/yr);
  - 50k EUR, 2 tickets of 10 ETH: 74 trades, about 700 EUR/yr (1.40%/yr of the stake). This is in ETH terms (ETH
    price risk unless hedged) and before the unseen tail.
- **The failure allowance not realised:** a sums to 3.3 bp per trade (354 bp over 107 trades). In sample nothing failed.

## Data checks
- Second source: on the 1,229 stETH days, our 1 ETH discount is within 0.5 bp of WAITPRICE's independent Curve capture
  (sign-corrected) on 91.0% of days. It is at least theirs minus 0.5 bp on 98.5%, because we take the best of more pools.
- A hand check of one trade (mETH 2024-04-01, k 30.48, d 93.80, X 68.29 bp) reproduces the file to 1e-4 bp.
- 12 known-answer tests (`tests/test_redeemlane.py`) cover the threshold, discount signs, claim days with pauses,
  payout, B1/B2 excess, episodes, the bootstrap, the book's caps and the Driscoll-Kraay fit.

## Cost sensitivity
1x / 2x / 3x on gas and the 1 bp DEX slippage (entry and payoff): V after tax 0.58 / 0.44 / 0.36%/yr at 10 ETH,
decisive set (table above).

## First-principles card: did the answers hold?
1. **Source (immediacy, risk transfer):** held in part. The pay came from sellers in hurried seasons, mostly one: the
   2024 LRT season end and withdrawal launch. The rest of the time it was small.
2. **Why large players leave it:** held. rETH's instant burn shows zero trades (the bots' part), the queue tokens pay
   for the lock, and capacity is not binding at 10-100 ETH.
3. **Kill observables:** no pause extended a trade in sample, and coverage removed about half of the quoted token-days.
   The first warning is the episode count and length: nine of ten episodes were short.
4. **Capacity:** depth costs about 7 bp from 1 to 100 ETH. Gas makes tickets under about 10 ETH unattractive, so 2k-10k
   EUR earn almost nothing.
5. **Worst case:** not observed (smallest trade +5 bp, no haircut). The record is short. The stress shows that one 18%
   haircut on one ticket erases 64% of 4.4 years of gains.

## Not checked
- Realised Lido finalisation times: W is WAITPRICE's queue model, as in R885. LRT waits are the on-chain minimum
  delays plus EigenLayer's escrow, and Kelp's operator unlock step is not measured.
- Pauses shorter than a day between two 00:00 blocks.
- The v4 hooked pools and the Balancer V3 boosted pools (not quoted, so the coverage rule excludes those token-quarters).
- The forward fetch path: it refuses before 2027-06-30T01:00Z, so its first live run is the forward fetch itself.
  Only its guards are tested (`tests/test_redeem_fwd.py`, `tests/test_kiro_forward_reads.py`).

## Lesson
- L-REDEEM: a threshold rule whose entry implies a positive payoff when the realised wait equals the modelled one
  makes the per-trade CI a test of the wait model, not of the edge. Decide on size (V after tax) and episode count,
  and stress the wait (W + 5) and the haircut.
