# Repo hygiene playbook

**Live.** How the repository is audited for bloat, temp data and deep folders, how a proposed clean-up is checked,
planned, applied, verified and reviewed, and which paths never move. Added 2026-12-21.

## Why

The owner asked (2026-12) for a full plan against the bloat and unsanitized temp data that had piled up in the
repository, and against folders nested too deep, with a workflow or a subagent for every step: audit, check, then
enhancements, then review. This page is that plan. The first audit is
[repo_hygiene_20261221.md](../reviews/repo_hygiene_20261221.md).

The tools:

- [`scripts/repo_hygiene.py`](../../scripts/repo_hygiene.py): `audit` lists findings with protection reasons, `check`
  refuses newly added temp or bulk files.
- [`.github/workflows/repo-hygiene.yml`](../../.github/workflows/repo-hygiene.yml): jobs `audit`, `check` and `review`,
  on every pull request, by hand, and every Sunday at 03:53 UTC. It never commits or pushes.
- [`.githooks/pre-commit`](../../.githooks/pre-commit): runs `repo_hygiene.py check` after the three older guards.
- Four Claude Code subagents in [`.claude/agents/`](../../.claude/agents/):
  [auditor](../../.claude/agents/repo-hygiene-auditor.md), [checker](../../.claude/agents/repo-hygiene-checker.md),
  [enhancer](../../.claude/agents/repo-hygiene-enhancer.md) and [reviewer](../../.claude/agents/repo-hygiene-reviewer.md).
  The auditor, checker and reviewer are read-only Haiku subagents, following the room practice in
  [CLAUDE.md](../../CLAUDE.md). Their claims are leads to verify. The enhancer is the only one that edits.

## What never moves and is never deleted

Clean-up never outranks evidence. These paths stay where they are, and the tools label them `keep (protected: ...)`.

| What | Why |
|---|---|
| Any file a frozen `experiments/*/PREREG.md` hashes (`scripts/frozen_inputs_check.py --list PATH`) | The PREREG pins the hash by path. Moving or editing the file breaks the lane's `verify()` and its result can no longer be reproduced (AGENTS.md rule 2). |
| Append-only journals: `registry/rounds.csv`, `registry/forecasts.csv`, `docs/LESSONS.md`, `docs/OWNER_LEDGER.md`, `docs/GATES_ADDENDA.md`, `docs/reviews/room_20261125/label_caveats.md`, and the `ROWS` in [`append_only_check.py`](../../scripts/append_only_check.py) | A journal never loses a line (rule 3). |
| `experiments/*/journal/`, `experiments/*/results/`, `docs/reviews/december_reads/` | About 30 scheduled workflows write there every hour. A move would fork the bots' history. |
| Every file inside a lane folder that has a PREREG.md, or whose name appears in its FINDINGS.md, PREREG.md, `*.sha256` or `results/*hashes*.json` | Lane evidence. This includes the empty `results/.read_started` markers and the `gates_at_registration.md` copies of GATES. |
| Generated views: the README tree, `scripts/README.md`, `lab/README.md`, `experiments/README.md`, `docs/guides/CARTE.fr.md`, `docs/PANEL.md` | Rewritten by their scripts; edit the source, then regenerate. |
| `research/mexc_funding_forecasts/` | Its protocol is hashed (`PROTOCOL.sha256`). |
| `scripts/` stays flat | Frozen lanes hash scripts by path. |
| Any tracked data, protected or not | AGENTS.md rule 5: no deleted data without the owner, named file by file. |

## The stages

Run them in order. Each stage has a command, a subagent, a CI job where one applies, and an exit condition. A stage
that does not meet its exit condition stops the pipeline.

### 1. Audit

- **Command:** `.venv/bin/python scripts/repo_hygiene.py audit --json OUT/hygiene.json --md OUT/hygiene.md`, with
  `OUT` outside the repository.
- **Subagent:** [repo-hygiene-auditor](../../.claude/agents/repo-hygiene-auditor.md) runs it and verifies a sample
  of findings on the source.
- **CI job:** `audit`. It writes the summary to the run page and keeps both files as the `hygiene-audit` artifact for
  14 days.
- **Exit condition:** the audit exits 0, every finding has an action (`keep`, `review (owner)` or `safe-fix`), and
  the auditor has checked every `review (owner)` item.

### 2. Check

- **Command:** with `BASE=$(git merge-base origin/claude/yo-9a1k5w HEAD)` (the fork point, so later commits on the
  default branch are not blamed on the change), `.venv/bin/python scripts/repo_hygiene.py check "$BASE" HEAD` and
  `.venv/bin/python scripts/frozen_inputs_check.py "$BASE" HEAD` for a change; for a proposed clean-up item,
  `frozen_inputs_check.py --list PATH`, `git grep -n -F PATH` and the `WHOLE` list in `append_only_check.py`.
- **Subagent:** [repo-hygiene-checker](../../.claude/agents/repo-hygiene-checker.md) marks each proposed change
  `allowed`, `owner-decision` or `forbidden`, with evidence.
- **CI job:** `check`. On a pull request it compares the PR's base with the checked-out merge commit, as
  `frozen-inputs.yml` does, so files the base branch gained or lost after the fork are not blamed on the PR.
  `repo_hygiene.py check BASE HEAD` also diffs from the merge base of BASE and HEAD, so the local command gives the
  same answer on a stale branch. On a schedule or by hand it compares `HEAD~1..HEAD`, and skips with a message when
  there is no parent.
- **What `check` refuses:** a newly added temp-named file, a file `.gitignore` ignores, a file over 10 MiB that is not
  allowed lane evidence, and a new root file or root folder that `WHAT` in `scripts/repo_tree.py` does not describe.
  A new path 7 or more components deep only warns. Without a range (the pre-commit hook) it reads the index only:
  untracked and unstaged files are not part of the commit and are ignored, and sizes are the staged blobs.
  (`precommit_guard.py` still refuses untracked files at the repo root, an older rule of its own.)
- **Exit condition:** both commands exit 0 for the change, and every proposed item has a verdict.

### 3. Plan

- **Command:** none. Write the owner-decision list as a dated page, `docs/reviews/repo_hygiene_<yyyymmdd>.md`, with
  the audit counts, the checker's verdicts and one row per `owner-decision` item.
- **Subagent:** none. The plan is written by the agent in charge and approved by the owner.
- **CI job:** none.
- **Exit condition:** the owner has approved or refused each row in writing. Unanswered rows stay as they are.

### 4. Enhance

- **Command:** `git mv OLD NEW`, link rewrites in non-frozen files, a "Moved paths" row in
  [docs/archive/README.md](../archive/README.md) for every moved doc, `.gitignore` lines for new temp patterns.
- **Subagent:** [repo-hygiene-enhancer](../../.claude/agents/repo-hygiene-enhancer.md), the only one that edits.
  It applies `allowed` rows and owner-approved rows, nothing else.
- **CI job:** none. Changes reach the default branch only through a pull request.
- **Exit condition:** every approved row is applied in one commit, and the guards in stage 5 pass before it.

### 5. Verify

- **Command:**
  ```sh
  .venv/bin/python scripts/precommit_guard.py
  .venv/bin/python scripts/append_only_check.py
  .venv/bin/python scripts/frozen_inputs_check.py
  .venv/bin/python scripts/repo_hygiene.py check
  .venv/bin/python scripts/catalog.py --check
  .venv/bin/python scripts/check_doc_links.py --max 3
  .venv/bin/python -m lab integrity
  .venv/bin/python -m lab check --suite full
  ```
- **Subagent:** the enhancer runs the first four before committing; the reviewer runs all of them again.
- **CI job:** `check` here, plus the existing `Offline lab checks`, `Frozen inputs` and `Append-only files`
  workflows on the pull request.
- **Exit condition:** no failure that the base commit does not already have.

### 6. Review

- **Command:** `BASE=$(git merge-base origin/claude/yo-9a1k5w HEAD)`, then `git diff -M "$BASE" HEAD` and every
  stage 5 command with `"$BASE"` and HEAD where it takes them.
- **Subagent:** [repo-hygiene-reviewer](../../.claude/agents/repo-hygiene-reviewer.md) returns `APPROVED` or
  `NEEDS_CHANGES` with reasons.
- **CI job:** `review`. It runs even when an earlier job fails, and writes one pass or fail line per stage with the
  audit headline to the run page.
- **Exit condition:** `APPROVED` from the reviewer and a green `review` job. Then the owner merges.

## Running the pipeline

**Locally:**

```sh
mkdir -p ../hygiene-out
.venv/bin/python scripts/repo_hygiene.py audit --json ../hygiene-out/hygiene.json --md ../hygiene-out/hygiene.md
BASE=$(git merge-base origin/claude/yo-9a1k5w HEAD)
.venv/bin/python scripts/repo_hygiene.py check "$BASE" HEAD
.venv/bin/python scripts/frozen_inputs_check.py "$BASE" HEAD
```

With Claude Code, ask for the stage by its subagent name, for example "use the repo-hygiene-auditor subagent".

**In CI:** open a pull request, or start "Repo hygiene" by hand from the Actions tab. The weekly run audits the
default branch.

## Adding an allow entry

`check` refuses an added file over `--max-mib` (10 MiB by default) unless the file is lane evidence and explicitly
allowed. Lane evidence means its `experiments/<lane>/` folder has a PREREG.md, or the lane's FINDINGS.md, PREREG.md
or hash list names the file.

- **In a pull request (and in CI):** add the path, one per line, to
  [`.github/hygiene-allow.txt`](../../.github/hygiene-allow.txt) in the same pull request, with a `#` comment saying
  why. `check` reads the list as the change has it (HEAD of the range, or the index for the hook), so the owner sees
  the exception in the diff.
- **For one local run:** `--allow PATH` (repeatable), or the environment variable `HYGIENE_ALLOW="path1 path2"` for
  the pre-commit hook.

Record why the file is needed in the lane's FINDINGS.md.

A file that `.gitignore` ignores but must be tracked gets a `!path` line in `.gitignore`, next to the other `!` keeps
such as `!engine/Cargo.lock`, with a one-line comment that names what depends on it. A new temp pattern goes in the
"OS, editor and shell leftovers" block of `.gitignore`, and only after `git ls-files -ci --exclude-standard` shows it ignores no tracked file.
