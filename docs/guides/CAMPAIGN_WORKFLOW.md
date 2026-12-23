# Campaign workflow: parallel, bounded, empirical

How the lab runs a research campaign with many agents at once, without touching frozen evidence and without
stalling. [AGENTS.md](../../AGENTS.md) wins every conflict; [GATES.md](../GATES.md) defines what counts as a pass.

## The loop

A campaign runs in **waves**. A wave is a set of independent units launched together. The next wave is chosen from
the evidence the last one produced.

1. **Launch.** Each unit gets one worktree, one branch, one block of ids and one owner. All units run in parallel.
2. **Integrate.** Merge the finished units into the campaign branch (`kiro/campaign-N`):
   - Keep both sides of append-only files. The `.gitattributes` union files merge on their own; resolve the others by
     hand, never dropping a row.
   - Regenerate the generated views (`scripts/catalog.py`, `scripts/carte.py`, `scripts/repo_tree.py`).
   - Run the guards (`frozen_inputs_check`, `append_only_check`, `precommit_guard`, `catalog --check`,
     `carte --check`) and the fast suite, then push. The campaign PR shows the state.
3. **Decide.** Read each unit's report and handoff. Promote what survived, close what was decided, and follow up on
   bugs and open questions. Then write the next wave's units.
4. **Review.** Every verdict, and every fix to money or inference code, gets an independent critic in the next wave.
   The critic's job is to break it: lookahead, units, signs, costs, symbol identity, selection, power.

## Unit types

| Type | Output | Done when |
|---|---|---|
| Bug hunt | For each bug: a failing test that reproduces it, a fix (a new module if the file is frozen), and an impact note listing affected rounds and whether a verdict can flip | every finding has a test, or is labelled unconfirmed |
| Reproduce | An independent recomputation from raw data, beside the lab's number: CONFIRMED, PARTLY or NOT REPRODUCED | both numbers are shown, with the reason for any gap |
| Research lane | Data with provenance, then power (the minimum detectable effect), then a frozen PREREG, the run, FINDINGS and a registry row | the verdict is recorded with costs at 1x/2x/3x, against cash and the stake's bar |
| Audit | A ranked table with evidence for each row | each row cites its source |
| Recorder | A bounded capture, its provenance and a gap report | the capture is hashed and listed |
| Structure | A layout or documentation change, plus checks | the guards pass and no frozen path moved |

## Standards of evidence

- Every number comes from code that ran in the unit, or from a cited file and line. Say plainly what was not checked.
- Every money formula has a known-answer test with a hand-computed case for units and signs.
- A dataset that feeds a verdict is checked on a sample against a second source, or against the venue's own
  published values.
- **Power comes first.** Compute the minimum detectable effect for the planned sample before freezing. A lane that
  cannot decide by its read date is labelled a monitor, not a test.
- Report costs at 1x, 2x and 3x. Compare with cash (the 3-month T-bill) and with the stake's bar
  ([yields, 2026-12-03](../reviews/yields_20261203.md)).
- Cluster inference by calendar day. Also read the result against `registry.program_trials()`.
- Holdouts and reserved samples are read once, after the freeze. A null is recorded with the same care as a hit.
- Frozen files are never edited. A bug in frozen code ships as a new versioned module plus an impact note. If the
  bug could flip a verdict, the rerun gets a new lane id.

## Never stall

- Wrap every network call or long command in `timeout`. No single command runs over 15 minutes; long jobs run in
  resumable chunks, because background jobs may not survive in the sandbox.
- Check the elapsed time before each step. At 50 minutes, start no new step. By about 60 minutes, commit, push,
  write the handoff and return.
- If a source fails for 10 minutes, record it as blocked and move on.
- Commit and push the unit's branch after every milestone, so progress is visible on GitHub while the unit runs.

## Coordination

- **Board.** A shared, append-only log outside the repo, one line per event:
  `<UTC> <UNIT> START|DATA|BUG|FIND|BLOCK|DONE <text>`. Read it before acquiring data (another unit may already have
  it) and before touching shared code.
- **Data.** A shared pool outside the repo. Each unit's `data/` links the pool read-only and writes only new folders
  it creates, each with its own `docs/provenance/<folder>.json`.
- **Ids.** Each unit gets a block of round, method and forecast ids and passes them explicitly
  (`lab.registry.append(path, id=...)`).
- **Handoff.** Each unit leaves a handoff file with its state, the commands to resume, open questions, and the next
  step it would take.
- **Shared files.** Only append to the registries, caveats and addenda; never rewrite another unit's rows. A new
  document goes into the README index, which the doc-index test checks.

## Operational notes

- A model-service pause (5xx or throttling) does not notify the orchestrator, so inspect running workflows every
  30 minutes (wave 6: ALLOCATOR2, REBALANCE and TIMING stopped soon after their 00:58 UTC START and were found at
  02:47 UTC).
