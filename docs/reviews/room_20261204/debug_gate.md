# Debug of the full gate: 3 failures and 4 errors (2026-12-04)

Command that failed: `python -m lab check --suite full`. Interpreter: `.venv/bin/python` (3.12.15). Branch
`claude/futures-reading-20261203`. The tree already held other writers' uncommitted work (registry rows, new scripts); I touched
none of it. Nothing is committed.

## Result

| Group | Tests | Before | After | Action |
|---|---|---|---|---|
| 1 | `test_carrycost_hist`, `test_carrycost_hist_v2` | 2 import errors | 2 import errors | none (report) |
| 2 | `test_m090_capture`, `test_record_m090_content` | 2 setUpClass errors | 2 setUpClass errors | none (report) |
| 3 | `test_doc_indexes.test_root_index_lists_every_doc` | 1 failure, 43 docs missing | passes | fixed in `README.md` |
| 4 | `test_forward_xfund_bfx`, `test_forward_xfund_dhl` `test_read_on_an_empty_journal` | 2 failures | 2 failures | none (report) |

`python -m unittest` on the seven affected modules: before 13 tests, failures=3, errors=4. After 13 tests, failures=2,
errors=4. `python -m lab integrity` before and after my change: 327 registry rows, 320 verified frozen, **0 errors**,
14 warnings (the same legacy-import and missing-digest warnings both times).

The report asked about 44 undocumented docs. At this HEAD the test reports 43. I did not find the 44th.

## Changes made

Only `README.md` (+59 lines, no deletions) and this file.

- Section 1 (Live: status, rules and operations): one line for `docs/OWNER_LEDGER.md`, after `ROOM.md`.
- Section 5 (Methods, sources and topic notes): a "Method dossiers" bullet with `docs/methods/README.md`,
  `docs/methods/carry.md` and `docs/methods/gex.md`.
- Section 7 (Audits and reviews), at the top of "Dated reviews, newest first": entries linking the other 39 missing
  paths (43 in all with the four above). They include `docs/reviews/room_20261202/m047_discovery/README.md`, the self-reviews 2 to 5, the
  reflections of 2026-11-24 to 2026-12-01, the audits of 2026-12-01 and the undated registers `mechanism_map.md` and
  `open_questions.md`. Each entry's wording is taken from the page's own title or opening lines, with no verdicts added.
  Several paths share one entry (the reflections are grouped by date).
- The test only looks for the text `(docs/...` in README.md, so the link format matches the existing entries. Every new link
  target exists.
- `README.md` is not in any PREREG inputs block (`lab integrity` confirms).

## Diagnosis and skipped items

### 1. `requests` missing: not fixed
- **Cause.** `scripts/run_carrycost_hist.py:41` and `scripts/run_carrycost_hist_v2.py:42` do a top-level `import requests`.
  The tests import those modules, so they fail at import. `scripts/fetch_databento.py:23` does the same.
  `scripts/run_cmeterm_v2.py` and `scripts/run_cmeterm_v3.py` import it inside functions.
- **Why I did not install it.** Neither `requirements-test.in` nor `requirements-test.lock` lists `requests` (or
  `urllib3`, `certifi`). The lock is the declared test environment, and your rule was to install only if the lock
  includes it. Neither the `.venv` nor the system Python has `requests`.
- **Owner's call.** Two options:
  - Add `requests` to `requirements-test.in` and regenerate the lock with
    `uv pip compile --generate-hashes --python-version 3.12`, then sync `.venv`. This declares that the test
    environment may import the network scripts. The `.in` file says to regenerate "deliberately".
  - Leave `requests` out of the lock and make these two tests skip when it is absent. That needs a change to the test
    modules or the scripts' import, which I did not make.
- `requirements-test.lock` is also a path trigger in the new `.github/workflows/research-tests.yml`, so a lock change affects CI.

### 2. `openssl` binary missing: not fixed
- **Cause.** `lab/m090_capture.py:55-57` calls `subprocess.run(["openssl", ...])`. `tests/m090_fixture.py:52` (`Authority()`)
  runs `openssl req/ca/ts` to build a throwaway certificate authority and timestamp reply. `which openssl` finds nothing in
  this sandbox, so `setUpClass` raises `FileNotFoundError`. The failure is a container property, like the container
  replacement the README notes for 2026-11-17. It is not a code defect.
- **Not fixed.** Installing the package would be a system-wide change you did not authorise. The tests need an OpenSSL
  CLI with `ts` support, so a stub or Python `ssl` would not work.
- **Proposed fix.** Either install OpenSSL in the container (`apt install openssl`; the `ubuntu-24.04` CI runner
  ships it), or add `@unittest.skipUnless(shutil.which("openssl"), "openssl CLI missing")` to the two test classes. These
  two test files are not in any PREREG inputs block, so the owner may allow that edit. A separate wrapper module cannot
  skip them, because `unittest discover` would still collect the originals. Owner's call: environment provisioning is
  the cleaner fix; the skip decorator hides a tested path.

### 3. Docs index: fixed (above).

### 4. Forward journals no longer empty: not fixed
- **Cause.** `test_read_on_an_empty_journal` calls `series(LANE, "A")` on the tracked journal, a path hard-wired by
  `scripts/read_xfund_bfx_fwd.py:25` (`LANE = experiments/xfund_bfx_fwd`) and its dhl counterpart. It passed only while
  the forward lane had no scored day. The scheduled GitHub ticks (commits `8cfb048a0`, `2883a8b34`, `6a27905c9`,
  2026-12-02 and 12-03) wrote the days. The reads now return 8 scored days for bfx and 11 for dhl. The journals behave as
  designed, and the tests assume a state that no longer exists.
- **Frozen.** `tests/test_forward_xfund_bfx.py` (sha256 `04f26bbf…`) and `tests/test_forward_xfund_dhl.py`
  (`5e9cf47e…`) are listed in the inputs blocks of `experiments/xfund_bfx_fwd/PREREG.md:62` and
  `experiments/xfund_dhl_fwd/PREREG.md:75`. Editing the tests or the journals is not allowed, so I made no change.
- **Proposed non-frozen fix.** A NEW test module (for example `tests/test_forward_empty_journal.py`) that runs the same
  assertions against an empty temporary lane directory. I checked that this works without adding the file:
  `series(Path(tempfile.mkdtemp()), "A")` returns 0 rows for the bfx reader and `read(...)["scored_days"] == 0` for the dhl
  reader. The new file must keep the frozen tests out of the gate: they still fail on a non-empty journal, so
  the gate stays red until the owner decides how to treat them (for example by excluding those two test ids from the
  full suite in `lab/test_manifest.py` / `research/test_manifest.json`, which are new untracked files from another writer, so I did not touch them).
- **Owner's call.** Yes. The frozen tests will fail on every future tick, so the owner must choose between
  an exclusion in the suite definition and a new lane id with a successor test.

## What I did not check
- I did not run the full suite or `python -m lab check`. I ran the seven affected modules and `lab integrity`.
- I did not confirm that no other module (outside these seven) becomes unstable from the `requests` or `openssl` gaps.
