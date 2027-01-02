# Forward ranking rule for later lanes (2027-01-02)

This page is a forward rule. It was written after the retrospective ranking in `capital_time_haircut_20270102.md`. It does not change that ranking, and it does not score any lane already read.

## Rule, for a lane whose first figure is not yet read
1. A figure that has already had a frozen read or a correction takes the platform-failure haircut only.
2. A first paper figure takes the venue shrink, then the haircut: 0.08 on a young venue, 0.22 on an established one. The pooled 0.26 is printed beside, not instead.
3. A lane enters a shared account only if its post-haircut expectancy is above zero, and only if it does not overlap a lane already in that account.
4. Every euro-a-day figure stays labelled `not leverage 1` until a leverage-1 companion has been read.
5. An unknown transfer fee stays unknown. It is not entered as zero.
6. Rank by net euros a day after the rule above. Ties: frozen figure before first paper, then the lane name.

## What this page cannot do
It cannot repair the ranking already published. That ranking saw the figures first. The shrink medians come from [`shrink_20270102/`](shrink_20270102/README.md), merged in PR #223. The sample was chosen by hand.

Stake stays cash. Leverage 1. No orders.
