# Do we work like quants, or are we dumb? (2026-12-01)

- **The owner, 2026-12-01 07:18:** "Ta rechercher sur les gens qui sont des quant qu'est ce qui font est ce qu'on agis
  pareil et bien on est con ? Et ducoup plein d'autres problèmes où tu dois lancer des haïku pour mieux réfléchir avc
  toi".
- **Have we met this before?** Yes, three times, each from another angle:
  - `docs/archive/TRADER_TALKS.md` (10-21) covers what proven traders let slip, and seven sources of money (lines 243-258).
  - `docs/archive/BENCHMARK.md` (10-20) compares the lab with open-source tools.
  - `docs/reviews/stepback_20261116.md` reviews the organisation.

  None of them compared the research method itself with how funds and small winners work, from primary data. That
  comparison is this page.
- **How it was done.**
  - **A room of five Haiku agents** wrote under `docs/reviews/room_20261201/`:
    - three readers: `quants_institutional.md`, `quants_crypto.md`, `quants_small.md`;
    - a blunt auditor: `lab_vs_quants.md`;
    - an inventor of method problems: `meta_problems.md`.
  - **My own checks:**
    - I read the paper that bears most on the lab's method: DeMiguel, Martín-Utrera, Nogales and Uppal, RFS 2020,
      author copy from `eprints.lancs.ac.uk/id/eprint/133724`.
    - I checked the money quotes on the PDFs (arXiv 2212.06888, 1710.02824, 2508.03474, 1601.00991).
    - I checked the repo claims at path:line, and re-ran the measurement behind the one claim that touched a rule (M4).
  - **A Haiku critic** read the first and second drafts (`room_20261201/critic_quants_page.md`). It found 16 errors.
    All 12 that had a direction leaned favourable to the lab's story. They are corrected below, and §9 lists them.

## 1. Numbers (checked; the last column says who checked)
| Quantity | Value | Source | Checked by |
|---|---|---|---|
| Out-of-sample decay of published stock predictors | returns 26% lower out of sample, 58% lower after publication | McLean and Pontiff, JF 2016 (`quants_institutional.md` table) | reader (JF text from a mirror); not by me |
| 101 "real-life" alphas: production share; mean pairwise correlation; holding period | 80 in production; 15.9%; 0.6-6.4 days | Kakushadze, arXiv 1601.00991 (PDF lines 21, 96) | me |
| Turnover of an equal-weight mix of K signals, against trading each alone | √((1 + ρ(K − 1))/K); 1/√K if the rebalancing trades are uncorrelated | DeMiguel et al., Proposition 3 (author copy pp. 17-18) | me |
| The same, measured on 51 stock characteristics | 24.09% a month alone, 6.71% mixed (−72%, against −86% predicted at ρ 0); mean trade correlation 5.47% | DeMiguel et al. §4.2 | me |
| Characteristics jointly significant in a cost-aware optimal portfolio | 6 without costs, 15 with costs | DeMiguel et al., abstract (a parametric-portfolio result, not Proposition 3) | me |
| Live trading costs against academic estimates (one large manager, about $1 trillion of fills) | "less than a tenth as large" | Frazzini, Israel and Moskowitz (NBER copy, abstract) | reader only |
| Perp-spot no-arbitrage backtest, BTC, retail costs (the authors' own backtest) | Sharpe 3.35 (3.27 after spreads); market makers with no fees 11.65 | He, Manela, Ross and von Wachter, arXiv 2212.06888 (PDF lines 147, 1728) | me |
| Decline of perp-spot deviations | about 22 percentage points a year | same (PDF lines 128, 1899) | me |
| Sports-betting edge: simulated, then real money, then the venue cut it | simulated 3.5% (56,435 bets); real 8.5% (265 bets, $957.50), so live beat the simulation; "bookmakers started to severely limit our accounts" | Kaunitz, Zhong and Kreiner, arXiv 1710.02824 (PDF lines 665, 713) | me |
| Polymarket arbitrage, one year | about $40M realized; top 10 accounts 20.7% (reader's arithmetic from Table 1, at the paper's ε of $1 per trade) | Saguillo et al., arXiv 2508.03474 (PDF line 39) | me for $40M; the critic for 20.7% |
| R186: netted composites of the atlas's confident cells, 2022-01..2025-06, 3,564 trials | **frozen primary M1: gross +23.6%/yr (t 1.27), net at 1x −32.6%.** M1s (180-day window): gross +50.3% (t 2.68), net +0.5%. M2 (plus flow): gross +50.1% (t 2.64), net −19.7%, placebo −8.3%. Best configuration: deflated Sharpe 0.00003 | `experiments/merge_v1/FINDINGS.md:12-21` | me |
| R187: the redesign, 1,008 trials | **primary A: gross −1.7% (t −0.09)**. B: +32.3% (t 1.93). C: +20.8%. D: +21.0%. None positive at 1x, nor at a "fee-aware 0.5x" row. No deflated Sharpe ≥ 0.95 | `experiments/merge_v2/FINDINGS.md:3-22` | me |
| R186's tier cost, one way (fee plus assumed slippage) | 6 / 8 / 12 bp (top 20 / 21-50 / 51-100) | `lab/engine.py:42-43` | me |
| Lanes that save positions by coin | 2 (`stock_carry_v1`, `xfundint_v1`); 14 more save daily P&L by book | `git ls-files 'experiments/*/results/*'` | me |
| The lab's decided pass share, old reader → corrected reader | 25% → **19%** (carry 60% → 55%; flow 17% → 7%; xsec 23% → 14%; events 14% → 8%) | `scripts/base_rates.py`, before and after today's fix | me; reproduced by the critic |
| Lanes the old reader misclassified | 26 of 250 FINDINGS: 2 passes now fails, 6 passes now other, 14 others now fails, 4 fails now other | §4 | me; reproduced by the critic |
| Forward lane folders with a FINDINGS | 4 of 41 | `ls experiments/*fwd*` | me |
| Real stakes placed so far | none: the first stake follows the December reads | `docs/archive/december_decision_20261125.md:38` | me |
| The December stake's excess over cash | about €40-50 a year on €2,000 | `december_decision_20261125.md:24` | me |

## 2. Where the lab already works like the professionals
- **It looks where the papers say a small account can win.**
  - The crypto reader ranks basis and funding carry first for a retail account. Its evidence:
    - He et al.'s Sharpe 3.35 at retail costs. That is the authors' own backtest, mostly from years with wider
      deviations, which fall about 22 points a year, so today's figure is lower.
    - The BIS carry paper, read only as an HTML page.
  - Carry holds most of the lab's passes (16 of 30 decided; seven other families have 1-3 passes each).
  - The small-traders reader finds speed is not a small player's edge:
    - Chague et al.'s abstract: "virtually impossible for individuals to compete with HFTs";
    - MEV goes to a few searchers.

    The lab closed speed games on its own measurements (`stepback_20261116.md:42`).
- **It expects decay.** The field measures 26% out of sample and 58% after publication on stocks, and 22 points a year
  on perp deviations. The lab's carry decay estimate is about 30% a year (`STRATEGY_BOOK.md:58`, "cycle 8").
- **It keeps its nulls and counts its trials,** with a frozen pre-registration. The auditor (`lab_vs_quants.md` §3)
  finds this better than typical practice.

## 3. Where the lab differs from them
1. **It judges almost every signal alone, against its own costs.**
   - **What the field shows.** DeMiguel et al. show the trades of different signals in the same asset cancel. Their
     equal-weight mix of 51 characteristics traded 72% less than the parts.
     - In a cost-aware optimal portfolio, more signals matter with costs than without: 15 against 6.
     - The one-at-a-time test they improve on (Novy-Marx and Velikov 2016) is the lab's usual test.
     - Kakushadze publishes 101 "real-life" alphas, 80 in production, at 15.9% mean correlation, and calls combining
       them a challenge.
   - **The lab did net signals, twice, in October** (my first draft said it never had; §9):
     - **R186** traded one composite forecast per coin, so the cells' trades net. Its frozen primary had a gross of
       +23.6% a year at t 1.27 (not significant) and lost 32.6% at 1x. Two variants reached +50% gross, but they came
       from 3,564 trials, and the best configuration's deflated Sharpe is 0.00003.
     - **R187** redesigned it, and its primary lost the gross (−1.7%).
     - **So the composites failed first on the gross:** it was not significant at the primary and moved with the
       design. Costs then killed the variants that kept a gross. Cheaper execution alone would not rescue them.
   - **What is left of the point is narrower:**
     - nothing since 10-19 has netted trades per coin across signals; many rounds pooled P&L or capital (R228, R233,
       R257, R281, R309, R414, R523, R525, R527, R535), which nets nothing;
     - 2 lanes save positions by coin, so a new signal cannot be netted from saved files;
     - R186's frozen primary was never run on the 15 held months after its span (2025-07..2026-09).
   - **Transfer is untested.** The paper is about US stocks rebalanced monthly. Crypto signals on 50 perps may trade the
     same way at the same hour far more often (a higher ρ). The overlap has not been measured here.
2. **It has no ground truth from real money.**
   - Funds measure costs on their own fills (Frazzini et al., abstract read by the reader only).
   - Kaunitz et al. paper-traded for three months, then bet real money at $50. The live return beat the simulation
     (8.5% against 3.5%). Only live trading showed the venue cutting them off.
   - The lab has 314 registered rounds and no real fill. Its largest open biases are execution ones:
     - R498's validity selection (`gatefill_fwd/FINDINGS.md` item 6);
     - R513's passive fills;
     - R508's costs at 2-3 times the model.
   - **AGENTS.md rule 6 puts real money after a paper proof, and the owner places every order.**
     - Stake 1 already includes a calibration after a December pass (`december_decision_20261125.md:25`).
     - What changes if the reads fail: no stake, so still no real fill.
     - `n2_real_fill_protocol.md` describes the smaller measurement in case the owner ever wants it apart from a pass.
       It recommends no exception to their rule, and it is not ranked among my choices (§7).
3. **The lab's own outside view leaned favourable.**
   - `scripts/base_rates.py` read prose words as verdicts. For example:
     - "NOT CONFIRMED" counted as a pass;
     - "NULL. None of the 14 books passed discovery" counted as "other".
   - Corrected (§4), the decided pass share is 19%, not 25%.
   - Forecasts since 11-23 that took P straight from a family share were too high by that family's change; carry's is
     5 points. Each PREREG says whether it used the share directly.
   - The same direction was measured three times before: self-review 4 (90% of accepted errors favourable),
     self-review 5 (83%) and today's critic (12 of 12).
4. **It does not size the prize against the work.**
   - The stake's excess is about €40-50 a year, and hours are not logged (meta M8).
   - The lab's research is worth something only if it either:
     - finds an edge with a high return per euro whose capacity a €2,000-10,000 account can fill; or
     - makes the step to a larger stake decidable.

## 4. M4, measured and fixed today
- **The claim** (`meta_problems.md` M4): the reader at `scripts/base_rates.py:27` matched "passed", so a NULL whose
  verdict line says "passed discovery" became "other".
- **The check.** I re-read every verdict line by its capitalised token. 26 of 250 lanes change class, and I read all
  26 by hand: each new class matches the line's leading verdict word. The changes:
  - 2 passes now fails: `flow72_holdout` and `listings_holdout` ("NOT CONFIRMED");
  - 6 passes now other: PARTIAL or INCONCLUSIVE lines whose prose said "pass" or "replicate", e.g. `xfund_v1` and
    `xfund_kd_v1`;
  - 14 others now fails: NULL lines whose prose said "passed", ten of them in charts (5), options (3) and xsec (2);
  - 4 fails now other: INCONCLUSIVE, INSUFFICIENT, ABANDONED and "PARTIAL by the mechanical rule".
- **The fix.** `classify()` reads the capitalised verdict word first. Neutral words count as "other": PARTIAL,
  INCONCLUSIVE, and a measurement's own word such as DATA_PASS or MAKER_ROUTE. Ten new cases are in
  `tests/test_base_rates.py`.
  - 56 lanes have no capitalised verdict word, and the old keyword fallback still reads them. They were not
    hand-checked.
- **What does not change.** PREREGs keep the shares they wrote, because they are frozen and forecasts are scored as
  written.
- **What changes.**
  - New probabilities use the corrected table.
  - The family ledger and CLAUDE.md's L031 line quote the corrected shares.

## 5. Room claims I did not adopt, or corrected
- **Auditor row 3: "paper maker fills ignore queue position, so they are optimistic"** (`lab/maker.py:6`).
  - Wrong in substance. `lab/maker.py:47` fills a buy at P only if the next bar's low is below P(1 − ε). Under
    price-time priority, that means every bid at P was filled first, so the queue does not matter; ε is the buffer
    that makes this hold.
  - The real optimism is adverse selection, and for R498 its validity selection (already its invalidation item 6).
- **Auditor row 6: "dead families keep taking cycles".** Partly true. Of the last three tests, one was micro (R534, a
  family at 0%). There is no family stop rule (`QUANT_PLAYBOOK.md:48`). The corrected table makes one easier to write:
  charts 0 of 20, options 0 of 14.
- **Meta M6** (the Brier comparison flips with one resolution choice) is true in kind. With n = 14, one row moves the
  Brier by about 0.03-0.04. So "my forecasts are worse than the base rate", which I told the owner this morning, is not
  established either way. F023's 0 follows the registered wording and stays.
- **Meta M7** (33 forecasts against 308 PREREGs) is mostly a dating effect. The forecast rule dates from 11-23, after
  most PREREGs.
- **Room conduct.**
  - The meta agent reported one stray attempt to create a cloud session. The critic reported one stray attempt to send
    a message to another session. The permission classifier refused both, and nothing was created or sent.
  - No room file outside the reports was written (checked with `git status`).

## 6. What it changes now
- **Done today:**
  - the base-rate reader fixed and tested;
  - the corrected shares quoted in CLAUDE.md and the family ledger;
  - one line in CLAUDE.md step 4: save positions by coin.
- **Register** (`open_questions.md`):
  - **N1:** R186's frozen primary on the 15 held months after its span. It is reported with M1s and M2 and priced at
    the tier costs. Hyperliquid's fees are reported beside them, labelled as fees only. It has a low prior (§7).
  - **N2:** the owner's option, with its protocol.
  - **M3, M8 and M11** from the meta report.
  - **M4:** answered.

## 7. The choice table for the next work (CLAUDE.md step 2; kept for scoring)
P comes from `scripts/base_rates.py` as corrected today, with Laplace's (pass + 1)/(decided + 2) where a family is
small. Values are assumed ranges in € a year, at a €2,000-10,000 stake.

| Option | P (source) | Value if true | Cost (h) | P × mid value ÷ cost (€/h) |
|---|---|---|---|---|
| N1: R186's frozen primary on 2025-07..2026-09 | 0.05 (xsec Laplace 0.17, cut because the family's own composites failed twice on gross; assumed) | 200-4,000 | 8 | 13 |
| G1: CME gap belief | 0.045 (charts, Laplace 1/22) | 100-500 | 6 | 2.3 |
| C1: KuCoin maker measurement | 0.6 (infra, Laplace 3/5) | about 0: KuCoin is a restricted location for France (`venue_access_fr_20261110.md:33`) | 8 | about 0 |
| M8: break-even stake (desk arithmetic) | — (a computation, not a test) | informs every choice | 2 | — |
| R535 run | due (an obligation) | — | 2 | — |

- **Pick.**
  1. R535 now: Binance published November's funding archive between 07:32 and 07:38 UTC, so it is due. It ran at
     07:40: WEAK, carried by the seen pairs (`experiments/gap_breadth_ext_v1/FINDINGS.md`).
  2. Then N1 is the best research option per hour, though its prior is low and its value range is a guess.
  3. G1 and C1 wait.
- **Not in the table:** N2, which is the owner's act.
- **The naive pick for scoring:** the register's first open row, Q20 (venue halts).

## 8. What could make this page wrong
- **The stock-to-crypto transfer** of DeMiguel et al. is untested (§3.1).
- **Unverified sources carry context claims:**
  - Frazzini et al. and the BIS paper (abstract or HTML only) support "funds measure costs on fills" and "carry is
    where retail can win";
  - Chague et al. (abstract only) supports the speed point.

  No money decision rests on them.
- **The corrected base-rate reader** still uses the old keyword fallback on 56 lanes.
- **"Never" claims.** My first draft said the lab had never netted signals, and it had. Any other "never" on this
  page rests on the same kind of search. The critic searched the registry for "composite, merge, blend, pool, mix,
  netting, combin, portfolio, equal-weight", and found no round that nets trades per coin after R187.

## 9. Corrections after the critic (`room_20261201/critic_quants_page.md`; each checked by me on the source)
- **Accepted: E1-E16.** Each was checked on its source.
  - Twelve leaned favourable: E1-E10, E12 and E16.
  - Four were neutral counts or wording: E11, E13, E14 and E15.
- **The main ones:**
  - R187's primary failed on the gross, not on costs (E1).
  - R186's frozen primary (t 1.27) and its deflated Sharpe (0.00003) were missing (E2).
  - Comparing Hyperliquid's fee with R186's fee-plus-slippage tier, and a maker's fee with a break-even, made a pass
    look near (E3, E4). Removed.
  - "Carry is the only family that passes" was false (E7).
  - The N2 row ranked a real-money step first on an unsourced P (E9, E10). It is out of the table.
- **Weak points accepted:** W1-W16. The ones that changed text are W1, W2, W3, W6, W9, W10, W12, W13, W14, W15 and
  W16.
- **First-draft errors I found myself before the critic's second pass:**
  - "the lab never netted signals" (R186 and R187 exist);
  - "the portfolio family never tested it".
