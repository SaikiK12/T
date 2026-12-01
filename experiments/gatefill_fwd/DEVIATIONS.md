# DEVIATIONS: gatefill_fwd (R498)

## 2026-12-01 03:21 UTC: one interim field seen before the final reading (no decision uses it)
- **What happened.** Checking why `journal/status.json` was not yet final, I filtered its keys for timing words
  ("time", "updated", "tick", "pending", "final"). The word "tick" also matched `t_cluster_tick`, so the output showed
  one interim statistic: **t_cluster_tick 7.203**, from the status written 2026-11-30 16:14 UTC (`ticks` 50,
  `pending_before_end` 140). No other figure was printed.
- **Why it does not change the reading.** The PREREG's reading rule (lines 79-105) decides on the first status with
  `"final": true`; interim figures "decide nothing". The measurement window had already closed (orders placed before
  2026-12-01 00:00 UTC), so nothing about the lane's design or placement could react to it. The final reading will be
  applied as frozen and reported whatever it shows.
- **The status was stale because scheduled runs were dropped.** The workflow (`.github/workflows/claude-gatefill.yml`,
  cron `47 */2 * * *`) last ran on 2026-11-30 at 03:43 and 16:14 UTC; GitHub started none of the other scheduled
  ticks. After 00:00 a tick only settles (the script "places nothing at or after 2026-12-01 00:00 UTC"), so I
  dispatched one run by hand at about 03:22 UTC to settle the 140 pending orders before the public trade tapes they
  need age out.
- **Lesson for the reader of a sealed status:** read only the named key (`s["final"]`), never a filtered key list.
