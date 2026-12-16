# PREREG: okx_leads_v1, does a copy-trading lead's style predict what it earns next? (OKX, 10-26 cut)

Freeze with `lab.prereg.freeze()` before running anything. After that this file is never edited.

- **Registry id:** R561
- **Owner (single writer):** Claude (session claude/yo-9a1k5w)
- **Date registered (UTC):** 2026-12-16
- **Question rows:** WIN1 and C02 in `docs/archive/CLAIMS.md` (M063). Owner, 2026-12-16: "see hyperliquid and other
  trading platform to see what algorithmic programs they use or méthodes etc… look at they curve and take profits".
- **Label: a test on data fetched today, with a cut the lab fixed on 2026-10-26.** The leads were listed by the lab's
  collector between 10-19 and 10-26 (`experiments/copylead_data/snapshots/okx/`). Everything after the 10-26 cut is
  the outcome. Before this file was written, only these were printed:
  - one lead's endpoint field names;
  - that 10 of the first 12 leads of the 10-26 list still answer;
  - row and lead counts of the pull.
  No outcome, no feature value, no curve.

## What the lab already knows
- **C02** (`docs/archive/CLAIMS.md:17`): "Following top copy-trading leads earns money", grade C/D. Its warnings:
  "ROI rewards tiny bases", and "copying raises risk-taking (Apesteguia et al. 2020)".
- **C21** (`:36`): "Lead-trader returns are mostly leverage times market beta, not skill" (inference, untested).
- **C22** (`:37`): ROI rankings are dominated by small accounts.
- **C20** (`:35`): "persistent winners are under 1%" among day traders (other populations).
- **M063** (`registry/methods.csv:64`): BLOCKED, "one 30 d snapshot; 180 d list not collected". The OKX snapshots were
  collected and never read until now.
- **R560** (`experiments/hl_winners_v1/`): the same question on Hyperliquid, running beside this.
- **The field** (room readers 12-16; my own read where marked):
  - Peng, arXiv 2611.27988 (read by me, pp. 3-7 and 12). On Hyperliquid, 10,395 accounts with a pre-T0 peak of at
    least 25 k$ gave "2,621 genuine loss-driven idiosyncratic blow-ups" (a drawdown above 70%) in about 11 months.
    "Behavior leads equity for only 216 of 2,477 (≈9%) masters". Its tilt axis includes "adding-into-losers".
    It tests timing (does conduct drift before the crash), not the cross-section this file tests.
  - Dorfleitner et al. 2018 (QREF 70, abstract only): "simply investing in those traders with the highest
    accumulated returns leads to high losses".
  - Joseph et al., arXiv 2507.01817 (eToro, through a summary, not verified on the page): past performance "is not
    predictive of future performance".

## Mechanism (assumed; the rule's page is `okx.com/docs-v5/en`, read 2026-12-16 in the browser)
- **What a lead is paid.** A lead earns a profit share of copiers' gains and pays nothing on their losses (share
  rate assumed, not read). This is a call option on the copiers' money. A ranking by PnL ratio and win ratio pays a
  smooth, high-win-rate curve.
- **Styles that make such a curve.**
  - Fixed small take-profits.
  - Averaging down (martingale or grid).
  - Both sell a tail: many small wins and a rare large loss, or the lead quitting.
- **Prediction if the mechanism holds.** A high win rate, a low payoff and averaging down before the cut go with a
  worse outcome after it, or with the lead being gone.
- **Records** (from the docs page, `GET / Lead trader ranks` to `GET / Copy traders`):
  - `public-lead-traders` pnl and pnlRatio are those "of last 90 days";
  - `public-pnl` returns "Accumulated pnl" and "Accumulated pnl ratio" per day; its lastDays 3 is "last 90 days";
  - sub-positions: "Long positions have positive subPos; short positions have negative subPos", so for posSide net
    the side is the sign of subPos. On the pull, every one of the 76,399 sub-positions has posSide long or short
    (53,662 and 22,737), none net, and 17,356 of the shorts carry a positive subPos: the side comes from posSide;
  - `public-subpositions-history` holds "completed leading position of the last 3 months";
  - `public-copy-traders` is returned "according to pnl from high to low", at most 100.

## Data (sha256 pinned; the runner refuses on a mismatch)
| file | sha256 |
|---|---|
| experiments/copylead_data/snapshots/okx/2026-10-26.csv.gz | 294d698b9fabdbb8b00401732d6da0e959472da67d16e568fb5ff7fc7334e3e5 |
| experiments/copylead_data/okx_leads/2026-12-16/leads.csv.gz | 1ac1df5f4ee6b1005576d873b74e816623d14e30d5113712ffd6f78950f8546d |
| experiments/copylead_data/okx_leads/2026-12-16/pnl.csv.gz | e99e26d8a5aca6b08190b6337337abbfe91544abc54a308026cd47103d3370cf |
| experiments/copylead_data/okx_leads/2026-12-16/subpos.csv.gz | e1605ee124d77394d277e18f1451a89f562118ba29fa8c6313a5655cb547e15e |
| experiments/copylead_data/okx_leads/2026-12-16/copiers.csv.gz | 60f81b223e0a114bf9e21614cb74ea23ee46cedc0342d8fcfae620c1feb9b741 |
| experiments/copylead_data/okx_leads/2026-12-16/current.csv.gz | a09053ab47b349ee685a7058f74eb147b7505fb5b50b8e9a5c5e1e8ef7f339ee |
| experiments/okx_leads_v1/run.py | edb17948e5cc16ad360b274d7a7e3542f77dab6ee07740ff63bb795630515b3c |

- The pull is `experiments/okx_leads_v1/fetch.py`, run 2026-12-16 at about 18:10 UTC. OKX is not one of the
  sealed venues (`docs/ROOM.md:46`).
- **Cut:** C = 2026-10-26 00:00Z (1792972800000 ms).
- **Pre window:** from the first day of the 90-day pull, about 09-17, to C.
- **Post window:** from C to the last full day of the pull.

## Population
- **Primary:** the 247 leads of the 10-26 snapshot.
- **Status:** from the code `public-pnl` returned today. "gone" is 59269 ("doesn't exist") or 59243, "alive" is 0,
  and any other code is "error", counted and excluded (critic item 3). A gone
  lead has no outcome. It keeps its 10-26 snapshot fields (pnlRatio of the last 90 days, winRatio, aum, leadDays,
  copy counts).
- **Style features:** for alive leads with at least 20 closed sub-positions in the pre window. Others are counted
  and left out of the feature tests.

## Measures
- **Pre performance:** R_pre = pnlRatio(10-26 snapshot), OKX's own 90-day ratio at the cut, known for all 247.
- **Outcome, from `public-pnl`** (accumulated, one row per day):
  - ΔR = R(last day) − R(day C), with day C the row whose beginTs is C_ROW = 2026-10-25 16:00Z;
  - Δpnl = P(last day) − P(day C) in USDT;
  - win = Δpnl > 0.
  - **The day clock, checked on the pull before the freeze (counts only, no outcome read):** every one of the 22,701
    `public-pnl` rows has a beginTs at 16:00 UTC, so OKX's day is the UTC+8 day and no row has beginTs = C. The row
    of 12-16 16:00Z already existed at the pull (18:38Z), so a row holds the accumulated value up to the end of its
    day, or up to now for the current day. Day C is therefore the row starting 10-25 16:00Z, whose value runs to
    10-26 16:00Z: the closest to the 10-26 snapshot (taken 15:37Z, the same time for all 247 leads) and after C, so
    the outcome starts after every feature's information. The last day is the latest row with beginTs before
    2026-12-16 00:00Z (the row starting 12-15 16:00Z, complete at the pull).
  - If a lead has no row at C_ROW, the latest row before it is used, and the runner prints how many leads needed it.
- **Second outcome, realized:** Σ pnl of sub-positions with closeTime > C. It leaves out positions still open on the
  pull day (their unrealized pnl was not pulled), so it leans favourable. The primary outcome includes unrealized pnl.
- **Post-window drawdown,** descriptive: the largest fall of the accumulated pnlRatio after day C, from its running
  peak. An endpoint outcome hides a deep fall that recovered.
- **Style before the cut,** from sub-positions with closeTime < C:
  - win_rate: the share with pnl > 0.
  - payoff: mean pnl of winners ÷ |mean pnl of losers|. It is NaN if either group is empty.
  - hold_med: the median of (closeTime − openTime) in hours.
  - lever_med: the median of lever.
  - **tp_index** (a fixed take-profit).
    - Each sub-position has a price move m = (closeAvgPx / openAvgPx − 1) × s, with s = +1 for posSide long, −1 for
      short. For net, s is the sign of subPos.
    - Among winners, the index is the share with |m / median_winner_m − 1| ≤ 0.15. The same share is computed on
      pnlRatio, the return on margin. tp_index is the larger of the two.
    - It needs at least 10 winners.
  - **sl_index:** the same on losers, with at least 10 losers.
  - **avg_down** (averaging down).
    - The set is what an observer saw at C: the closed sub-positions with openTime < C, and the positions still open
      on the pull day with openTime < C (`current.csv`). Close times are capped at C, so a position closed after C
      counts only as open at C (critic item 1).
    - A sub-position counts when, at its open, an earlier sub-position on the same instId and the same side was open
      (opened before, closed after this open), and this open is at a worse price than that earlier open: lower for a
      long, higher for a short.
    - avg_down is the share of such opens.
  - up_day_share: the share of days with a positive pnl increment, over the pre-window days of `public-pnl`.
  - **mscore** (the martingale score, fixed now): the mean of the percentile ranks of win_rate, of 1/payoff and of
    avg_down, over the leads with all three.

## Tests and descriptions (all written before any value is seen)
- **T1 persistence:**
  - Spearman(R_pre, ΔR) over alive leads;
  - P(win | R_pre > 0) − P(win | R_pre ≤ 0);
  - the same Spearman with a second prior, the pre-window ΔR from `public-pnl` (C minus the first day).
- **T2 style → outcome:** Spearman of ΔR with mscore, win_rate, payoff, avg_down, tp_index, hold_med and lever_med.
  Seven numbers, with Holm-adjusted p from the t approximation, n − 2 degrees of freedom.
- **T3 who is gone:**
  - P(gone) by the 10-26 winRatio (≥ 0.8 against < 0.8), by R_pre (above and below the median) and by leadDays
    (≥ 90 against < 90);
  - the difference and a two-proportion z for each. Three comparisons, uncorrected, so a single z near 2 is weak.
- **T4 copying:**
  - The mean and median ΔR of three equal-weight sets:
    1. all alive leads;
    2. the top 20 of the 10-26 list by pnl;
    3. the top 20 by R_pre.
  - Sets 2 and 3 are taken from the 247, so their gone members are counted and shown.
  - **Bounds** for each set, with gone leads at two values: ΔR = 0, and ΔR = −1 (a total loss).
  - Each set's alive mean is also given without its largest |ΔR| lead (L119).
  - Set 1 is all 247, with the same gone bounds as sets 2 and 3 (critic item 5).
  - **Listed copiers with beginCopyTime ≥ C,** per lead and pooled: n, the share with pnl > 0, the median pnl.
    Complete only when the lead lists fewer than 100 copiers; the runner flags the others.
- **Truncated leads** (more than 60 pages of history) may miss pre-window positions. T1 and T2 are also reported
  without them.
- **D (what methods the leads use),** shares among alive leads with style features and an outcome, each over the
  leads where that feature is defined:
  - tp_index ≥ 0.5: a fixed take-profit;
  - sl_index ≥ 0.5: a fixed stop;
  - avg_down ≥ 0.2: averages down;
  - win_rate ≥ 0.8 with payoff < 0.5: many small wins against large losses;
  - win_rate < 0.45 with payoff ≥ 2: trend-like;
  - hold_med < 1 h: scalper.
  - The median ΔR of each group, and the share of each group among the top 20 by R_pre.

## Reading rules
- **"Past winners keep winning"** if T1's Spearman ≥ 0.2 and its win gap ≥ 0.15. Even then the market's direction
  over the post window is shared. The runner reports the median ΔR of all alive leads as that common part, and the
  owner reads "selection works" only if set 3's median ΔR beats set 1's by at least 5 points of ratio under both
  gone bounds.
- **"The martingale signature predicts losses"** if Spearman(mscore, ΔR) ≤ −0.15 with a Holm p ≤ 0.05, or if
  P(gone | winRatio ≥ 0.8) − P(gone | < 0.8) ≥ 0.10 with z ≥ 1.96.
- Otherwise "no style tested here predicts the next 7 weeks". The D table is the answer to "what methods they use".

## Power (written before the run)
- With about 200 alive leads, the Spearman SE is about 0.071.
- A true ρ of 0.2 gives an expected t of about 2.9, and an observed ρ ≥ 0.2 about half the time. So T1 at its bar
  has power about 0.5 at ρ 0.2, and about 0.85 at ρ 0.3.
- T3 with about 40 gone leads detects a 10-point gap only if the groups are balanced. Power about 0.3: it is
  underpowered, and so labelled.

## Forecasts (into `registry/forecasts.csv` the same hour)
| id | event | p | why |
|---|---|---|---|
| F184 | T1: Spearman(R_pre, ΔR) ≥ 0.2 and win gap ≥ 0.15 | 0.20 | C20; Dorfleitner and Joseph find no persistence; the HL week read (0.35) was partly the common direction |
| F185 | Spearman(mscore, ΔR) ≤ −0.15 with Holm p ≤ 0.05 | 0.30 | the incentive argument, against a short 7-week window that may hold no tail event |
| F186 | set 3's median ΔR beats set 1's by ≥ 5 points under both gone bounds | 0.15 | needs persistence and few gone tops; Dorfleitner: top past returns lose |
| F187 | at least one of the D shares for "fixed take-profit" or "small wins against large losses" is ≥ 30% | 0.55 | the incentive argument and the lab's reading of lead lists |

## Pre-mortem (it misled because…)
1. Accumulated pnlRatio has a moving base (deposits, copiers' money), so ΔR is not a return. Δpnl gives the sign, and
   the realized second outcome checks it. The FINDINGS reports where they disagree.
2. Survivorship: the history of gone leads is lost. T4's bounds show how much it can matter.
3. Seven weeks are one regime: the median of all leads is reported as the common part.
4. "Copiers since the cut" lists only current copiers, top 100 by pnl, so those who left are gone. It is descriptive.
5. A 3-month history cap: leads with more than 60 pages of history are truncated. Their pre-window positions may be
   missing; the runner counts them.

## Blind zone
- It cannot see the lead's own capital, deposits or other accounts, the profit-share rate, or copiers' actual
  slippage.
- It cannot see tail events that did not happen in seven weeks.
- A null here does not say copying is safe. It says these signatures did not separate leads in this window.

## Runner
`experiments/okx_leads_v1/run.py` (sha256 above): verifies this file and every input hash, then writes
`results/leads.csv` (one row per lead: features and outcomes), `results/tests.txt` and `results/run.log`.
