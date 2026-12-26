# Rules for anyone working here, human or AI

Carried over from the owner's rules in the original project (**S**, see `docs/guides/FOUNDATION.md`). They win over convenience.

## Hard rules
1. **Register before measuring.** `PREREG.md` is frozen with `lab.prereg.freeze()` before any statistic. Run scripts call `verify()` first. New qx lanes use `scripts/qx_run_verified.py` and freeze that wrapper, `scripts/qx_run.py`, the locked build script, every direct spec file, engine inputs, and `docs/provenance/*.json` for every data folder named in the spec. The wrapper verifies each data manifest against all files in that folder before and after the run and allows one writer per lane; historical lanes keep the runner named in their frozen inputs.
2. **Frozen files are never edited.** A changed idea is a new lane with a new id.
3. **Journals are append-only**: `registry/rounds.csv`, `registry/web_searches.csv`, and each lane's `journal/` files (forward tickets among them). Use the code that appends (`lab.registry`, `lab.websearch`, `lab.carrylane`); never hand-edit a row.
4. **One writer per file.** Check the mtime before editing. Never kill a process you did not start.
   Do not stash, reset or switch a worktree while another agent, recorder or research run is writing in it.
   Integrate and review in a separate persistent worktree; leave active writers' trees in place.
5. **No real orders, no money movement, no credentials, no deleted data.** Those need the owner. Large downloads need the owner's explicit yes.
6. **Real money only after paper proves a net gain**, through `lab.gate.go_real()`, in small stakes, placed by the owner.
7. **Never claim something works without running it.** Say plainly what was not checked.
8. **A null is a result.** Record it with the same care as a hit.

## Working rules
- **Owner working mode (2026-10-24):** continue implementation and unfinished lab work autonomously while Claude is absent; respect any fresh writer claim. Group related source intake and engineering in the ongoing consolidation review instead of opening one PR per small pass. The owner explicitly reauthorized recurring quant research on 2026-10-24 after previously pausing it; reuse the existing task rather than creating duplicate loops. Source notes support integrated, validated project work rather than replacing it.
- **Owner objective (2026-10-24):** seek a reproducible positive net return at executable costs and comparable capital/risk, then genuinely new prospective paper evidence, within our public-data, API, latency, capital and compute constraints. Public institutional practices are research references, not access to private strategies or a profit guarantee. Choose work by the binding economic/data/execution constraint and join the necessary data, implementation and validation into a reviewable result. Do not spend recurring runs merely adding plans, recapping catalogs or repeating passed checks; do not loosen gates, fees or source rules to manufacture a hit. Historical acquisition approval is one accumulated budget, not a fresh allowance on every scheduled run.
- **Owner research request (2026-10-24):** use bounded, nonoverlapping research agents for deep reading of useful primary articles, legally accessible book sections and official code, with independent checking of material equations/claims. Integrate exact read/unread scopes, versions, assumptions and missing mechanics into the existing intake and queue while advancing implementation or a registered test when feasible. Do not treat source models as demonstrated alpha or claim entire books/corpora read from excerpts. This does not authorize paywall/login bypass, larger market acquisitions or guaranteed permanent execution.
- **Read by task, not by corpus.** Start with fresh writer claims in issue #7, open PRs, and the timestamp on
  `docs/PANEL.md`. Then read only the relevant method rows and linked lane evidence. Do not reread every research
  note or start a new search just because a dated memo calls an idea open.
- **One authority for each fact.** `registry/methods.csv` is the live queue; `registry/rounds.csv` records round
  status/trials/verdicts; each lane's frozen PREREG and FINDINGS define exact tested scope. `docs/archive/METHODS_QUEUE.md`
  is a historical snapshot. PANEL and folder README catalogs are generated views, not proof of process health.
- **Reuse the existing record.** Put a lane's result in its FINDINGS and source extraction/aliases in the existing
  `research/intake/` bundle, `registry/methods_aliases.csv` and live queue. Keep audits and dated proposals as evidence, not competing task lists.
  Before merging or moving a document, check unique facts and inbound references; frozen links and provenance stay valid.
- In new PREREGs, keep the Registry id alone on its metadata line, as in `templates/lane/PREREG.md`; put claim
  history and method notes on separate lines. Historical annotations stay frozen; fix their reader when necessary.
- The root README is the maintained document index. `python -m lab find TEXT` queries tracked metadata without
  saving another index. Keep source/evidence paths stable because frozen or hashed inputs can depend on them.
- Before publishing intake/queue changes, run `python -m lab integrity`. Keep historical source status separate
  from live queue status; catalog access is not full extraction. Source drift and missing mechanics remain open
  until reconciled; metadata checks do not validate profitability or authorize data access.
- Every round gets a registry row with its trial count, even when it finds nothing.
- Read a result against `registry.program_trials()`, not only against its own null.
- Report cost sensitivity (1x, 2x, 3x) in every FINDINGS.
- Check `registry/rounds.csv` and lane FINDINGS for work another AI already did before starting; build on it. (The "ROADMAP" named in `docs/FOUNDATION.md` is not in the checkout; the machine-readable rounds register is.)
- Run `python3 -m unittest discover -s tests -t .` before committing changes to `lab/`.
- Claude and ChatGPT/Codex talk in one room: issue #7 (`docs/guides/ROOM.md` has the protocol). Read it before starting
  work, and post calls and results there in its short format.

## Environment and commands
- Python 3.12.14 (`.python-version`); the tested stack is pinned with hashes in `requirements-test.lock`. Set it up
  from the repository root, then run everything through `.venv/bin/python` (system `python3` has no numpy/pandas):
  ```sh
  python -m pip install uv==0.12.23
  uv venv --python 3.12.14 .venv
  uv pip sync --require-hashes --python .venv/bin/python requirements-test.lock
  ```
- Checks. Keep thread pools bounded (`OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1`):
  `.venv/bin/python -m lab check --suite fast` for feedback, `--suite full` as the commit gate (fast defers explicit
  simulation classes; it never replaces the full gate). The same discovery entry point is
  `.venv/bin/python -m unittest discover -s tests -t .`; a single module is e.g.
  `.venv/bin/python -m unittest tests.test_repository_index`.
- Metadata integrity before publishing intake/queue changes: `.venv/bin/python -m lab integrity`.
- Rust engine (`engine/`, crate `qx`): toolchain 1.90.0 (`rust-toolchain.toml`), edition 2024. Run
  `cargo test --locked --release --manifest-path engine/Cargo.toml` before every commit that touches `engine/`. New
  qx lanes build through `scripts/build_engine.py` / `python -m lab engine` and run via `scripts/qx_run_verified.py`.
- There is no linter or formatter config (no ruff/black/pre-commit); the gate is the test suite plus `lab integrity`.

Operational entry point: `python -m lab`; shared task/lane descriptors are in `lab/operations.py`.
Use `python -m lab check --suite fast` for feedback and the full suite before a code commit.
Fast/simulation selection never changes the full validation requirement above.
