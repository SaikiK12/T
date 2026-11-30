# December blocker check, 2026-11-30 (plan step 1b; read-only, no journal opened)

**Question.** Do the lanes the December money reads depend on still get their inputs, now that the local recorders
(`data/recorders/*`) stopped on 2026-11-06?

| Lane | Read by | Writer | Inputs | Journal last written (git log dates only) |
|---|---|---|---|---|
| R509 `xfund_eea_fwd` (Kraken + HL) | R510, R523, R527 | `.github/workflows/claude-carry-paper.yml` (cron `29 0-7 * * *`), `scripts/forward_xfund_eea.py` | public APIs via `scripts/prefetch_carry_data.py`; costs from live books walked at each tick (`scripts/forward_xfund_eea.py:6-8`) | 2026-11-30 (6 commits since 11-24) |
| R520 `xfund_dhl_fwd` (Deribit + HL) | R521, R523, R527 | same workflow, `scripts/forward_xfund_dhl.py` | same | 2026-11-30 (8 commits since 11-24) |
| R524 `xfund_bfx_fwd` (Bitfinex + Binance) | R527 | same workflow | same | 2026-11-30 (12 commits since 11-24) |

- **Workflow runs:** the last eight runs of `claude-carry-paper.yml` (11-28 to 11-30) all ended "success"
  (`gh api …/workflows/claude-carry-paper.yml/runs`).
- **Verdict: no blocker.** The December lanes do not use the local recorders. Their costs are measured live in the
  workflow, and their journals are written every day.
- **Not checked:**
  - the content of any journal (sealed until the read dates);
  - whether a day was skipped inside the window (the reads' own data checks cover that).
