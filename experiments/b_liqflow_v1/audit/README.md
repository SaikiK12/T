# Pre-freeze counts-only audits for R650 b_liqflow_v1

These scripts ran before the PREREG froze (commit 95f62515f, 18:53 UTC on 2026-12-21). The PREREG cites them at
`/projects/sandbox/.uv/flows_b_audit*.py`, which was untracked sandbox space. They were copied here after review v1.
They count rows, events, print lags and bar coverage on dev days. None of them reads a price after an event.

| File | Ran (UTC) | sha256 of the as-run script | Log |
|---|---|---|---|
| `flows_b_audit.py` | 18:47 | cfea4763f268889f5d8b241accd25234e340e44112b53a246c4eec1e7cd19839 | `flows_b_audit.log` |
| `flows_b_audit2.py` | 18:47 | 4355608fe7b1582ca8c9966f7c9a12eda9babb3043023a79cd4071bbc98a52fc | `flows_b_audit2.log` |
| `flows_b_audit3.py` | 18:50 | 23d162306896493822f6814714f359a29ec9eaadbc837cd352f1e2967ffa39a1 | `flows_b_audit3.log` |

The logs are the original outputs, unchanged. The scripts differ from the as-run copies in two lines only, so that
they run from any clone: `sys.path` now points at the repository root found from the file's own path, and the JSON
dump of audit1 and audit2 goes to `$AUDIT_JSON` (default `/tmp/<name>.json`) instead of a sandbox path.

Rerun from the repository root, with the Tardis free data in `data/tardis_free/`:

```
.venv/bin/python experiments/b_liqflow_v1/audit/flows_b_audit2.py
```

Rerun result (2026-12-21): audit2 and audit3 give byte-identical logs. audit1 gives the same lines except the K
lines: it ran while `KS` in `scripts/run_b_liqflow.py` was still the planned (3, 10), and the frozen runner has
(0.1, 1). The K = 3 event counts of the original audit1 log (1, 127 and 80 on Binance, Bybit and OKX) reappear in
the audit2 grid. Those counts (K = 3: 208 events, 147 within 60 s of the print, on 34 calendar days; K = 10: 42
events) are why K moved to (0.1, 1) before the freeze.
