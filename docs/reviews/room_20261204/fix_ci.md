# CI fix: `requests` in the locked test environment (2026-12-06)

Branch `claude/futures-reading-20261203`. Nothing was committed or pushed. The `.venv` in the repo, the frozen tests, scripts, journals and PREREG files were not touched.

## Files changed

| File | Change |
|---|---|
| `requirements-test.in` | +2 lines: a comment and `requests==2.34.2`, placed after `playwright==1.62.0`. |
| `requirements-test.lock` | +190 lines, 0 deleted. Five new hashed packages (below). |
| `docs/reviews/room_20261204/fix_ci.md` | This report. |

`requests` is pinned in the `.in` file because every other direct dependency there is pinned. 2.34.2 is what the resolver chose for an unpinned `requests`. Recompiling with the pin gives a byte-identical lock.

## How the lock was generated

The lock header gives the command: `uv pip compile --generate-hashes --python-version 3.12 requirements-test.in -o requirements-test.lock`.
`checks.yml` installs `uv==0.12.23`, so I used that version (the sandbox has uv 0.13.5, which I did not use). I installed it with pip into a throwaway venv under `/tmp`. The network was available, so no hash was edited by hand.

Check on the method: compiling the committed (`HEAD`) `requirements-test.in` with this command reproduces the committed `requirements-test.lock` byte for byte. The only change in the new lock is therefore the `requests` addition.

## Lock diff summary

New pins, all with `--hash` lines. Each carries a `# via` comment from the resolver.

| Package | Version | Pulled in by |
|---|---|---|
| requests | 2.34.2 | `-r requirements-test.in` |
| certifi | 2026.11.20 | requests |
| charset-normalizer | 3.5.3 | requests |
| idna | 3.21 | requests |
| urllib3 | 2.8.0 | requests |

No existing pin or hash changed (`git diff --numstat`: 190 added, 0 removed). The lock now has 23 packages, up from 18.

## Proof in a fresh environment

In a fresh venv under `/tmp` (uv 0.12.23, CPython 3.12.14 as in `checks.yml`):

```
uv venv --python 3.12.14 <venv>
uv pip sync --require-hashes --python <venv>/bin/python requirements-test.lock   # 23 packages installed
python -m unittest tests.test_carrycost_hist tests.test_carrycost_hist_v2 tests.test_lab
```

Result: `Ran 30 tests`, 29 pass, 1 error. Both carrycost modules now import. Before the change they failed at import.
- `tests.test_carrycost_hist_v2`: 5 of 5 pass.
- `tests.test_lab`: 15 of 15 pass.
- `tests.test_carrycost_hist`: 4 of 5 pass. See "Still red in CI" item 2 for the error.

`tests.test_doc_indexes` also passes locally (2 of 2). It failed in the 12-04 CI run. The uncommitted `README.md` edit in the working tree fixes it, so it will stay red in CI until that edit is committed.

## Tests that fail only because of this sandbox: openssl

`tests.test_m090_capture` and `tests.test_record_m090_content` fail in `setUpClass` with `FileNotFoundError: 'openssl'`. `which openssl` finds nothing here. They failed here in the same way before the lock change.

CI is unaffected. The `checks.yml` run 47242991910 (2026-12-04) ran on `ubuntu-24.04`, image version 20261129.29.1. It ran 3545 tests and listed 5 failures and errors. Neither m090 module is among them, so their openssl setup worked on the runner. I did not find a line in the GitHub runner image readme that lists openssl, so this rests on that run and not on the readme.

## Still red in CI after this change

1. **Forward-journal tests: owner decision, not touched.** `tests.test_forward_xfund_bfx.Bfx.test_read_on_an_empty_journal` and `tests.test_forward_xfund_dhl.DeribitClient.test_read_on_an_empty_journal`. They are frozen. The 12-04 log shows them failing with 8 != 0 and 11 != 0. They stay red until the owner decides whether to change the test, the journals, or the expectation.
2. **New finding: `tests.test_carrycost_hist.EventsTest.test_sides`.** `load_events()` (`scripts/run_carrycost_hist.py:189`) reads `experiments/xfund_v1/results/trades.csv`. That file is in `.gitignore` (line 27: R275's 19 MB trade list, rebuilt by the frozen run, sha256 in `results/hashes.json`), so a CI checkout does not have it. The test raises `FileNotFoundError` locally and will raise it in CI. I did not see this earlier because the module could not import. Fixing it needs an owner decision, and a test or script edit that was out of scope here. Options:
   - skip the test when the file is absent;
   - build a small fixture;
   - restore the file in CI from a source that matches the recorded hash.
3. **`tests.test_doc_indexes.DocIndexTests.test_root_index_lists_every_doc`.** Red in CI until the uncommitted `README.md` edit is committed.

The audit's remark that the 11-16 failures may have had other causes is still open. I read only the log of the 12-04 run.

## Not run

I did not run the full gate (`lab check --suite full`), the engine build or the cargo tests. The proof above covers the two carrycost modules, `tests.test_lab`, the two openssl modules and `tests.test_doc_indexes`.
