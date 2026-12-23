# Lane health, 2026-12-23: are the forward lanes still written before their reads?

## Résumé pour le propriétaire

- **Ce qui a été vérifié.** Pour chacune des 375 expériences dont le protocole est figé, l'outil
  `scripts/lane_health.py` regarde qui écrit son journal (le robot GitHub), quand il l'a écrit pour la dernière fois,
  à quel rythme il devrait l'écrire, la date de la prochaine lecture, et les 10 dernières exécutions du robot.
- **Aucun robot n'est en panne.** 22 robots écrivent des expériences. Les 19 qui ont déjà tourné ont réussi toutes
  leurs exécutions récentes (jusqu'à 10 par robot, aucun échec). Les 3 autres n'ont encore jamais tourné, ce qui est
  normal pour eux (voir plus bas).
- **Trois journaux semblent « en retard », mais aucun n'a perdu de données.**
  - R514 (coût d'entrée passive sur Kraken) : rien depuis 66 h parce que le portage R509/R512 n'a passé aucun
    ordre depuis le 20 décembre. Le robot tourne et écrit « 0 relevé ».
  - R221 (mexc_seq) : il n'écrit que quand son état change ; son robot tourne toutes les heures sans erreur.
  - R404 (coûts de carnet) : la fenêtre d'enregistrement s'est fermée comme prévu le 18 novembre. Le registre dit
    encore « en cours » : c'est une ligne à clore, pas une panne.
- **Un vrai défaut, chez nous (Kiro), corrigé ici.** Le nouvel enregistreur R882 (entrée passive sur Hyperliquid)
  comptait démarrer juste après le portage de 00:31 UTC. GitHub ne déclenche pas cette suite quand le portage a
  été lancé par un autre robot, ce qui est le cas chaque nuit. Presque chaque relevé serait arrivé trop tard (plus de
  30 minutes) et n'aurait pas compté. Le robot démarre maintenant vers minuit et attend le portage du jour. Ce sera
  vérifié sur ses premiers jours de relevés.
- **Lectures menacées avant le 1er juillet 2027.** Ce sont des expériences de l'autre session (Claude) que plus aucun
  robot n'écrit depuis le 6-10 novembre 2026 : R272 (lecture le 2 février 2027), R364 (3 février), R270 (18 mars),
  R266 (22 avril). Sans relance, ces lectures n'auront pas de données. Le détail est posté sur le fil #7. Leurs
  fichiers ne sont pas modifiés ici.
- **Ce que ça change pour vous :** rien sur l'argent (tout reste en liquide). Les lectures qui comptent pour le
  portage Kraken + Hyperliquid (R509 le 17 février 2027, R446/R447 le 9 février, R620 le 23 mars, R754 dès le
  8 janvier) ont un robot qui fonctionne.

## What was run

- `scripts/lane_health.py --fetch --runs docs/reviews/lane_health_20261223/runs.json --csv .../table.csv --md
  .../table.md --causes .../causes.json` at 2026-12-23T05:04Z on `claude/yo-9a1k5w` @ `ef31ad279` (the bots' branch,
  0 commits behind origin at the time). The view was then regenerated from the snapshot with `--now
  2026-12-23T05:04:00Z` so that the ages match the runs (`table.csv` holds all 375 lanes, `table.md` the open ones).
- Network: `gh api` only (GitHub REST): `actions/workflows/<file>/runs?per_page=10` for the 22 writer workflows, then
  `actions/runs/<id>/jobs` and `actions/jobs/<id>/logs` for the three flagged lanes (`causes.json`). No market data.
- Known-answer tests: `tests/test_lane_health.py`, 25 tests on fixtures (cron gaps 17 h / 168 h / 16.7 h, Vixie
  day-of-month OR day-of-week, writer detection on literal, variable and bare `git add` paths, FAILING needing 3
  completed failures with cancelled runs skipped, STALE vs STALE+SILENT, read dates from PREREG lines and from the look
  schedule, log cause extraction, the alarms.json merge keeping schema `radar-alarms/1`).

## How the view decides

- **Lanes:** every `experiments/<lane>/PREREG.sha256` (375). Status and verdict: `registry/rounds.csv`, the last row
  of each round whose `lane` or `path` is the folder.
- **Writer:** a workflow whose commit step stages the lane's folder (literal `experiments/<lane>`, a variable path such
  as `experiments/$l/journal`, or a bare `git add -A`) and whose text names the lane. 22 workflows write at least one
  lane; `claude-december-reads.yml` (stages `docs/reviews/december_reads` only) and the `quant-*` runtimes (stage
  `manifest.json state`) write none.
- **Cadence:** the longest gap between firings of the writer's crons over the 400 days before now (floored at 1 h),
  else a cadence word in the PREREG, raised to the lane's median gap between its last 20 bot writes when that is
  longer (one workflow writes hourly and daily lanes).
- **Flags:** DONE (decided), ORPHAN (no writer, for a lane with a journal, a bot commit or a `_fwd` name), FAILING
  (a writer's last 3 completed runs failed), STALE (last journal/results commit older than 2x the cadence), SILENT
  with STALE when no writer has a successful run within 2x the cadence, WAITING (a writer, no write yet), IDLE (open
  one-shot lane, no bot expected). `--check` exits 1 on FAILING or STALE+SILENT.
- **Next read:** the PREREG's own dated read lines (`on or after <date>`, `Read date: <date>`) when it has any, else
  start + n / per_day from `docs/reviews/pending_power_20261222/params.csv` (the earliest date the units allow; event
  lanes with fewer units a day read later).

## Result

375 lanes: DONE 218, IDLE 96, OK 39, WAITING 7, STALE 3 (one of them SILENT), ORPHAN 12, **FAILING 0**. Of the 22
writer workflows, the 19 that have run succeeded on every run in their last 10 (13 with 10 of 10;
`claude-xperp-reads.yml` 9 of 9; `claude-futroll.yml` and `claude-xvroll.yml` 5 of 5; `claude-hip3carry.yml`,
`claude-tltcarry.yml` and `kiro-radar.yml` 1 of 1). Three have no run yet: `claude-asiaclose-c.yml` (cron only on 1-4 February), `claude-d-macro-release-fwd.yml` (on GitHub since
2026-12-22T19:48Z; first cron 2026-12-23 09:23 UTC) and `kiro-hl-passive.yml` (merged 2026-12-23T04:46Z).

The orchestrator's quick look (25 of 43 journal folders updated within 26 h) is consistent with this: the other
folders belong to weekly writers (`claude-xperp-reads.yml`: dexvault_v1, llpstake_v1 and seven others, 41 h, cadence
168 h), weekend lanes (ltwknd_fwd, xyzwknd_fwd, 37 h, OK), event lanes, closed windows or orphans.

### Cause of each STALE lane (no lane is FAILING)

| lane | age / cadence | writer's last runs | evidence (log line or file) | verdict |
|---|---|---|---|---|
| `passive_kraken_fwd` (R514) | 65.9 h / 17 h | carry 10/10 success | run 51228813086 job 158236789591, R514 group: `snapshots 0`, `evaluations 0`, `R514 exit 0 after 1 s`. R509/R512 `tickets.csv` (column `day` only): ticket days 2026-12-04, 12-06, 12-19 (R512), 12-20 (R509), none after; R514 `snapshots.csv` has exactly those days, all `late=false` | no ticket, nothing to write. Its projected read (2027-01-20 at 1 unit a day) is too early: ticket days come about one day in three |
| `mexc_seq` (R221) | 3.7 h / 1 h | flow 10/10 success, last 04:40Z | its last 21 writes of `results/status.json` span 2026-12-20T08:18Z..2026-12-23T01:19Z with gaps of 0.4-20 h (median 1 h) while the hourly tick runs green; the run logs name R221 only in the `LANES` line | writes on a status change only; healthy |
| `book_costs_v1` (R404), SILENT | 847.7 h / 3 h | 10/10 success, last 2026-11-30 | run 46456460250 job 141980700813: `R404 window closed at 2026-11-18T00:00:00Z; nothing to do` | recording window closed by design; `registry/rounds.csv` still RUNNING/PENDING: the owner of R404 should register its decision or close it |

### `kiro-hl-passive.yml`: does `workflow_run` fire after the clock-dispatched carry tick? No.

- **The trigger path.** R509/R512's tickets are made by the 00:31 UTC carry run, which `claude-clock.yml` dispatches
  with `gh workflow run` under `GH_TOKEN: ${{ github.token }}` (claude-clock.yml, job env). Its runs are
  `workflow_dispatch` with triggering actor `github-actions[bot]`: 51208961848 (00:31:11Z, done 01:26:02Z),
  50935765874, 50701367657 (`runs.json`, carry list).
- **GitHub's rule.** "When you use the repository's GITHUB_TOKEN to perform tasks, events triggered by the
  GITHUB_TOKEN will not create a new workflow run", with `workflow_dispatch` and `repository_dispatch` as the only
  exceptions ([Triggering a workflow](https://docs.github.com/en/actions/writing-workflows/choosing-when-your-workflow-runs/triggering-a-workflow),
  fetched 2026-12-23T04:54Z). The dispatch itself starts the carry run; the carry run's `completed` event is then an
  event GITHUB_TOKEN caused, and it starts nothing. GitHub community discussion
  [#48748](https://github.com/orgs/community/discussions/48748) reports this exact chain (a `workflow_run`
  listener never runs after workflows dispatched by another workflow's GITHUB_TOKEN, and does run after the same
  workflow started otherwise).
- **The repository's runs.** `gh api repos/SaikiK12/T/actions/runs?event=workflow_run` returned `total_count` 0 at
  2026-12-23T04:53Z: no run in this repository has ever been started by `workflow_run`. `kiro-hl-passive.yml` had 0
  runs (it reached the default branch at 04:46Z, after that night's 00:31 and 02:31 ticks), so this is not yet
  observed on R882 itself.
- **What does fire.** The carry runs the schedule starts (actor SaikiK12) do raise `workflow_run`. In the last 10 they
  were created at 05:23, 05:56, 06:52, 10:57, 15:08 and 15:52 UTC: 4-14 h after the 01:17-01:20 tickets, so every
  snapshot from that path is `late` (more than 30 min, PREREG line 40). The `47 0-7` cron is the only other path; this
  repository's carry cron `29 0-7 * * *` (8 firings a day) produced about 2 scheduled runs a day, all after 05:00.
- **Consequence without a fix.** Almost every R882 snapshot would be `late` and excluded from the series: the lane
  could not reach its 30 on-time snapshot days, and F418 (at most 20% late) would fail by construction.
- **Fix (Kiro's file only; R882's frozen inputs do not include the workflow).** A `41 23 * * *` cron; a run that starts
  between 23:00 and 01:50 UTC (any trigger except `workflow_run`) polls the default branch every 30 s for the day's
  R509/R512 journal commit (01:20-01:28 UTC in the git log of 2026-12-04..20), fast-forwards to it and snapshots at
  once; after 01:50 it does not wait. Job timeout 170 min (wait step 140). `workflow_run`, the `47 0-7` crons and the
  dispatch stay as catch-up paths for evaluations. actionlint 1.7.7 clean. Not run live: the first test is the
  2026-12-23 23:41 cron. If GitHub starts that cron after 01:50 UTC or drops it, that day's snapshots are late as
  before. The robust fix is a dispatch from `claude-clock.yml` at about 01:30 UTC (the clock already holds
  `actions: write`), which is the other session's file: proposed on #7. F418's forecast was made on the old timing;
  this change is disclosed here for whoever resolves it.

### Kiro's other writers

- `kiro-radar.yml` (R620): one run (dispatch 51153722433, 2026-12-22), every step successful, including the R620 read
  step, whose frozen runner exits 0 before a look's date. The weekly `23 6 * * 1` cron first reaches look 90 on Monday
  2027-03-29 (PREREG lines 154-157; the owner may dispatch it from 2027-03-23). Not changed.
- `claude-d-macro-release-fwd.yml` (R754): no run yet; its first cron is 2026-12-23 09:23 UTC and its first event
  2027-01-08. The step design fails the job visibly on a file error. Not changed; check its first runs.

### Reads at risk before 2027-07-01

| read | lane | why | owner |
|---|---|---|---|
| 2027-02-02 | `announce_fwd` (R272) | ORPHAN: no workflow writes it; last write 2026-11-06T15:34Z by the local loop | Claude |
| 2027-02-03 | `settlelit_fwd` (R364) | ORPHAN: last write 2026-11-06 (local daemon) | Claude |
| 2027-03-18 | `montag_fwd` (R270) | ORPHAN: last write 2026-11-06 (local loop) | Claude |
| 2027-04-22 | `unlocks_fwd` (R266) | ORPHAN: last write 2026-11-06 (local loop) | Claude |
| 2027-02-01 | `asiaclose_c` (R469) | its writer has never run (cron only 1-4 February), so the read is the first run | Claude |
| about 2027-05 | `passive_hl_fwd` (R882) | `workflow_run` does not fire after the 00:31 tick: fixed above, unverified | Kiro |

Also ORPHAN, with no dated read in their PREREG or params: `boroslock_fwd` (R413), `lockcarry_fwd2` (R406),
`mexc_costs` (R224), `eventlag_fwd` (R369), `flow72_fwd` (R199); `settlehop_fwd` (R355) and `delist_fwd` (R268) read
on 2027-07-01 and 2027-07-21. `d_macro_release_fwd` (R753) is ORPHAN because R754 superseded it before its first event;
its registry row still says REGISTERED (Kiro's; a registry closing row needs an id decision, not taken here).

## Not checked

- Whether the new wait step works on GitHub's runners (the first test is the 2026-12-23 23:41 cron).
- The content of the journals: only process columns (`day`, `late`) were read, never a return column.
- Writers outside `.github/workflows/` (local loops, daemons): a lane they write shows as ORPHAN.
- Next-read dates for lanes whose PREREG states no dated read line and that have no `params.csv` row are blank.

## The table (open lanes; all 375 in `table.csv`)

Generated by scripts/lane_health.py at 2026-12-23T05:04Z. Runs: S success, F failure, T timed out, C cancelled, K skipped, R running or queued.

| lane | rounds | status | flags | cadence h | last journal/results commit | age h | next read | writer: last 10 runs (newest first) |
|---|---|---|---|---|---|---|---|---|
| `a_orderly_clamp_fwd` | R620 | REGISTERED | WAITING | 168 |  |  | 2027-03-23 | kiro-radar.yml: S |
| `announce_fwd` | R272 | RUNNING | ORPHAN | 1 | 2026-11-06T15:34Z | 1117.5 | 2027-02-02 | - |
| `asiaclose_c` | R469 | RUNNING | WAITING | 24 |  |  | 2027-02-01 | claude-asiaclose-c.yml:  |
| `book_costs_v1` | R404 | RUNNING | STALE SILENT | 3 | 2026-11-17T21:23Z | 847.7 |  | claude-book-costs-recorder.yml: SSSSSSSSSS |
| `boroslock_fwd` | R413 | RUNNING | ORPHAN | 1 | 2026-11-10T12:53Z | 1024.2 |  | - |
| `carry_fwd` | R220 | RUNNING | OK | 1 | 2026-12-23T04:20Z | 0.7 | 2027-01-18 | claude-flow-paper.yml: SSSSSSSSSS |
| `d_macro_release_fwd` | R753 | REGISTERED | ORPHAN | 24 |  |  | 2027-12-20 | - |
| `d_macro_release_fwd_v2` | R754 | REGISTERED | WAITING | 24 |  |  | 2027-12-20 | claude-d-macro-release-fwd.yml:  |
| `delist_fwd` | R268 | RUNNING | ORPHAN | 1 | 2026-11-06T14:34Z | 1118.5 | 2027-07-21 | - |
| `dexvault_v1` | R446 | RUNNING | OK | 168 | 2026-12-21T12:00Z | 41.1 | 2027-02-09 | claude-xperp-reads.yml: SSSSSSSSS |
| `eventlag_fwd` | R369 | REGISTERED | ORPHAN |  | 2026-11-05T16:01Z | 1141.0 |  | - |
| `flow72_fwd` | R199 | REGISTERED | ORPHAN | 1 |  |  |  | - |
| `flow72_fwd2` | R200 | REGISTERED | OK | 1 | 2026-12-23T04:20Z | 0.7 | 2026-12-29 | claude-flow-paper.yml: SSSSSSSSSS |
| `flow72_fwd3` | R214 | RUNNING | OK | 1 | 2026-12-23T04:20Z | 0.7 | 2027-01-18 | claude-flow-paper.yml: SSSSSSSSSS |
| `flow_hl_mc_v1` | R458 | RUNNING | OK | 168 | 2026-12-21T12:00Z | 41.1 | 2027-11-12 | claude-xperp-reads.yml: SSSSSSSSS |
| `flow_hl_v1` | R448 | RUNNING | OK | 1 | 2026-12-23T04:20Z | 0.7 | 2027-02-10 | claude-flow-paper.yml: SSSSSSSSSS |
| `flow_hlstock_mc_v1` | R453 | RUNNING | OK | 168 | 2026-12-21T12:00Z | 41.1 | 2027-11-12 | claude-xperp-reads.yml: SSSSSSSSS |
| `flow_hlstock_v1` | R451 | RUNNING | OK | 1 | 2026-12-23T04:20Z | 0.7 | 2027-02-10 | claude-flow-paper.yml: SSSSSSSSSS |
| `futroll_fwd` | R480 | RUNNING | WAITING | 4296 |  |  | 2027-05-15 | claude-futroll.yml: SSSSS |
| `gatefill_fwd` | R498 | RUNNING | OK | 6.1 | 2026-12-23T02:56Z | 2.1 |  | claude-gatefill.yml: SSSSSSSSSS |
| `hip3carry_fwd` | R479 | RUNNING | WAITING | 2112 |  |  | 2027-02-16 | claude-hip3carry.yml: S |
| `hlpinv_v1` | R454 | RUNNING | OK | 168 | 2026-12-21T12:00Z | 41.1 | 2027-11-15 | claude-xperp-reads.yml: SSSSSSSSS |
| `hlspot_pm_v1` | R445 | RUNNING | OK | 168 | 2026-12-21T12:00Z | 41.1 | 2027-02-09 | claude-xperp-reads.yml: SSSSSSSSS |
| `invcost_v1` | R456 | RUNNING | OK | 168 | 2026-12-21T12:00Z | 41.1 | 2027-11-15 | claude-xperp-reads.yml: SSSSSSSSS |
| `jlphedge_v1` | R449 | RUNNING | OK | 24 | 2026-12-23T00:19Z | 4.7 | 2027-02-10 | claude-flow-paper.yml: SSSSSSSSSS |
| `llpinv_v1` | R455 | RUNNING | OK | 168 | 2026-12-21T12:00Z | 41.1 | 2027-11-15 | claude-xperp-reads.yml: SSSSSSSSS |
| `llpstake_v1` | R447 | RUNNING | OK | 168 | 2026-12-21T12:00Z | 41.1 | 2027-02-09 | claude-xperp-reads.yml: SSSSSSSSS |
| `lockcarry_fwd2` | R406 | RUNNING | ORPHAN | 1 | 2026-11-10T12:53Z | 1024.2 |  | - |
| `lst_fwd_v1` | R555 | REGISTERED | OK | 744 | 2026-12-10T08:19Z | 308.7 | 2027-06-11 | claude-lst-fwd-read.yml: SSSSSSSSSS |
| `ltwknd_fwd` | R467 | RUNNING | OK | 24 | 2026-12-21T16:10Z | 36.9 | 2027-04-21 | claude-ltwknd-tick.yml: SSSSSSSSSS claude-ltwknd.yml: SSSSSSSSSS |
| `mexc_costs` | R224 | RUNNING | ORPHAN |  | 2026-11-06T14:34Z | 1118.5 |  | - |
| `mexc_fwd` | R215 | RUNNING | OK | 1 | 2026-12-23T04:20Z | 0.7 | 2027-04-20 | claude-flow-paper.yml: SSSSSSSSSS |
| `mexc_fwd_sq` | R218 | RUNNING | OK | 1 | 2026-12-23T04:20Z | 0.7 | 2027-04-20 | claude-flow-paper.yml: SSSSSSSSSS |
| `mexc_seq` | R221 | RUNNING | STALE | 1 | 2026-12-23T01:19Z | 3.7 | 2027-04-20 | claude-flow-paper.yml: SSSSSSSSSS |
| `montag_fwd` | R270 | RUNNING | ORPHAN | 1 | 2026-11-06T14:34Z | 1118.5 | 2027-03-18 | - |
| `oilwknd_fwd` | R459 | RUNNING | OK | 174.9 | 2026-12-22T12:57Z | 16.1 | 2027-03-08 | claude-oilwknd.yml: SSSSSSSSSS |
| `paperacct_fwd` | R415 | RUNNING | OK | 17 | 2026-12-23T02:32Z | 2.5 | 2027-05-06 | claude-carry-paper.yml: SSSSSSSSSS |
| `passive_hl_fwd` | R882 | RUNNING | WAITING | 15.9 |  |  |  | kiro-hl-passive.yml:  |
| `passive_kraken_fwd` | R514 | RUNNING | STALE | 17 | 2026-12-20T11:11Z | 65.9 | 2027-01-20 | claude-carry-paper.yml: SSSSSSSSSS |
| `settlehop_fwd` | R355 | RUNNING | ORPHAN | 1 | 2026-11-06T14:34Z | 1118.5 | 2027-07-01 | - |
| `settlelit_fwd` | R364 | RUNNING | ORPHAN | 1 | 2026-11-06T14:34Z | 1118.5 | 2027-02-03 | - |
| `tltcarry_fwd` | R474 | RUNNING | OK | 2112 | 2026-11-12T05:18Z | 983.8 | 2027-02-16 | claude-tltcarry.yml: S |
| `unlocks_fwd` | R266 | RUNNING | ORPHAN | 24 | 2026-11-06T14:35Z | 1118.5 | 2027-04-22 | - |
| `usopen_dex_fwd` | R457 | RUNNING | OK | 25.2 | 2026-12-22T10:07Z | 18.9 | 2027-05-14 | claude-usopen-dex.yml: SSSSSSSSSS |
| `usopen_fwd` | R371 | REGISTERED | OK | 24 | 2026-12-22T19:52Z | 9.2 | 2027-04-30 | claude-usopen.yml: SSSSSSSSSS |
| `vt_fwd` | R225 | RUNNING | OK | 24 | 2026-12-23T01:19Z | 3.7 | 2027-10-20 | claude-flow-paper.yml: SSSSSSSSSS |
| `xbook_fwd` | R285 | RUNNING | OK | 17 | 2026-12-23T02:32Z | 2.5 | 2027-04-21 | claude-carry-paper.yml: SSSSSSSSSS |
| `xfund5_fwd` | R440 | RUNNING | OK | 24 | 2026-12-23T01:25Z | 3.6 | 2027-02-09 | claude-carry-paper.yml: SSSSSSSSSS |
| `xfund_bfx_fwd` | R524 | RUNNING | OK | 17 | 2026-12-23T01:25Z | 3.6 | 2027-02-23 | claude-carry-paper.yml: SSSSSSSSSS |
| `xfund_bg_fwd` | R390 | RUNNING | OK | 24 | 2026-12-23T01:25Z | 3.6 | 2027-02-02 | claude-carry-paper.yml: SSSSSSSSSS |
| `xfund_dhl_fwd` | R520 | RUNNING | OK | 24 | 2026-12-23T01:25Z | 3.6 | 2027-02-20 | claude-carry-paper.yml: SSSSSSSSSS |
| `xfund_eea3_fwd` | R512 | RUNNING | OK | 24 | 2026-12-23T01:25Z | 3.6 | 2027-05-19 | claude-carry-paper.yml: SSSSSSSSSS |
| `xfund_eea_fwd` | R509 | RUNNING | OK | 24 | 2026-12-23T01:25Z | 3.6 | 2027-02-17 | claude-carry-paper.yml: SSSSSSSSSS |
| `xfund_fwd` | R278 | RUNNING | OK | 24 | 2026-12-23T01:25Z | 3.6 | 2027-01-20 | claude-carry-paper.yml: SSSSSSSSSS |
| `xfund_kc_fwd` | R279 | RUNNING | OK | 24 | 2026-12-23T01:25Z | 3.6 | 2027-01-20 | claude-carry-paper.yml: SSSSSSSSSS |
| `xfund_lt_fwd` | R294 | RUNNING | OK | 24 | 2026-12-23T01:25Z | 3.6 | 2027-01-21 | claude-carry-paper.yml: SSSSSSSSSS |
| `xperp_carry_v1` | R441 | RUNNING | OK | 168 | 2026-12-21T12:00Z | 41.1 | 2027-02-09 | claude-xperp-reads.yml: SSSSSSSSS |
| `xperp_hl_v1` | R443 | RUNNING | OK | 168 | 2026-12-21T12:00Z | 41.1 | 2027-02-09 | claude-xperp-reads.yml: SSSSSSSSS |
| `xvroll_fwd` | R482 | RUNNING | WAITING | 4296 |  |  | 2027-05-18 | claude-xvroll.yml: SSSSS |
| `xyzbal_fwd` | R530 | RUNNING | OK | 24.1 | 2026-12-22T14:38Z | 14.4 | 2027-05-16 | claude-xyzbal.yml: SSSSSSSSSS |
| `xyzwknd_fwd` | R463 | RUNNING | OK | 24 | 2026-12-21T15:38Z | 37.4 | 2027-04-25 | claude-xyzwknd-tick.yml: SSSSSSSSSS claude-xyzwknd.yml: SSSSSSSSSS |
